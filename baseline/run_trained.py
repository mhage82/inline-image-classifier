"""Train CPU logistic regression on full-view pixel and artifact-related image features."""
from baseline.common import ROOT,SEED,parser,load_splits,read_csv,predict_csv,evaluate,write_json,write_csv,fingerprint,selection_key
import importlib.metadata
import json
from pathlib import Path

FEATURE_VERSION='rgb32-hist16-local4-grad256-v1'


def extract_features(path):
    import numpy as np
    from PIL import Image,ImageOps
    with Image.open(path) as original:
        original.seek(0)
        original.draft('RGB',(512,512))
        image=ImageOps.exif_transpose(original).convert('RGB')
        small=np.asarray(image.resize((32,32),Image.Resampling.BILINEAR),dtype=np.float64)/255
        large=np.asarray(image.resize((256,256),Image.Resampling.BILINEAR),dtype=np.float64)/255
    gray=large@np.array([0.299,0.587,0.114])
    values=[small.ravel()]
    for channel in (large[:,:,0],large[:,:,1],large[:,:,2],gray):
        values.append(np.histogram(channel,bins=16,range=(0,1))[0]/channel.size)
    local=[]
    for y in range(4):
        for x in range(4):
            patch=gray[y*64:(y+1)*64,x*64:(x+1)*64]
            local.extend([patch.mean(),patch.std()])
    values.append(np.array(local))
    dx=np.diff(gray,axis=1);dy=np.diff(gray,axis=0)
    laplacian=gray[:-2,1:-1]+gray[2:,1:-1]+gray[1:-1,:-2]+gray[1:-1,2:]-4*gray[1:-1,1:-1]
    saturation=large.max(axis=2)-large.min(axis=2)
    stats=[gray.mean(),gray.std(),(gray<0.05).mean(),(gray>0.95).mean(),
           saturation.mean(),saturation.std(),np.abs(dx).mean(),dx.std(),np.abs(dy).mean(),dy.std(),
           np.abs(laplacian).mean(),laplacian.std()]
    stats.extend(np.quantile(gray,[0.01,0.1,0.25,0.5,0.75,0.9,0.99]).tolist())
    values.append(np.array(stats))
    features=np.concatenate(values)
    if not np.isfinite(features).all():raise ValueError('Nonfinite features: '+str(path))
    return features


def features_for(participant,rows,cache_dir):
    import numpy as np
    cache_dir.mkdir(parents=True,exist_ok=True)
    matrix=[]
    for i,row in enumerate(rows,1):
        path=participant/row['filename'];digest=fingerprint(path)
        cache=cache_dir/(row['image_id']+'_'+digest[:16]+'_'+FEATURE_VERSION+'.npy')
        if cache.exists():features=np.load(cache,allow_pickle=False)
        else:
            features=extract_features(path);np.save(cache,features,allow_pickle=False)
        matrix.append(features)
        if i%100==0:print(f'Extracted/loaded {i}/{len(rows)} image feature vectors',flush=True)
    return np.vstack(matrix)


def run(package,output):
    import numpy as np
    import joblib
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    participant,splits=load_splits(package);output=output/'trained';output.mkdir(parents=True,exist_ok=True)
    cache=ROOT/'baseline/cache'/FEATURE_VERSION
    train_x=features_for(participant,splits['train'],cache)
    val_x=features_for(participant,splits['validation'],cache)
    train_y=np.array([int(r['artifact_present']) for r in splits['train']])
    trials=[];best=None
    for c in (0.01,0.1,1.0,10.0):
        model=make_pipeline(StandardScaler(),LogisticRegression(C=c,solver='liblinear',max_iter=2000,random_state=SEED))
        model.fit(train_x,train_y)
        probabilities=model.predict_proba(val_x)[:,1]
        for threshold in (0.25,0.3,0.35,0.4,0.45,0.5,0.55,0.6,0.65,0.7,0.75):
            predict_csv(output/'candidate_validation.csv',splits['validation'],probabilities>=threshold)
            metrics=evaluate(participant/'validation.csv',output/'candidate_validation.csv')
            trials.append({'C':c,'threshold':threshold,**metrics})
            key=selection_key(metrics,threshold,c)
            if best is None or key>best[0]:best=(key,model,c,threshold,metrics)
        print(f'Trained C={c}; tuning uses validation labels only',flush=True)
    _,model,c,threshold,val_metrics=best
    joblib.dump({'pipeline':model,'threshold':threshold,'feature_version':FEATURE_VERSION},output/'model.joblib')
    predict_csv(output/'validation_predictions.csv',splits['validation'],model.predict_proba(val_x)[:,1]>=threshold)
    # Load test features only after hyperparameters and threshold are fixed.
    test_x=features_for(participant,splits['test'],cache)
    probabilities=model.predict_proba(test_x)[:,1]
    predict_csv(output/'submission.csv',splits['test'],probabilities>=threshold)
    write_csv(output/'test_probabilities_private.csv',['image_id','artifact_probability'],[
        {'image_id':r['image_id'],'artifact_probability':float(p)} for r,p in zip(splits['test'],probabilities)])
    test_metrics=evaluate(package/'organizer_only/solution.csv',output/'submission.csv')
    report={'model':'StandardScaler + logistic regression (liblinear)','feature_version':FEATURE_VERSION,
            'features':int(train_x.shape[1]),'training_images':len(train_y),'validation_images':len(val_x),
            'selected_C':c,'selected_threshold':threshold,'seed':SEED,
            'selection_basis':'validation F1 only; prefer threshold closest to 0.5 then smaller C on ties',
            'final_fit':'training split only; validation not refit into final model',
            'validation':val_metrics,'test':test_metrics,'validation_trials':trials,
            'versions':{name:importlib.metadata.version(name) for name in ('numpy','scikit-learn','Pillow','joblib')},
            'input_csv_sha256':{s:fingerprint(participant/(s+'.csv')) for s in splits},
            'submission':'submission.csv'}
    write_json(output/'metrics.json',report)
    (output/'candidate_validation.csv').unlink(missing_ok=True)
    return {k:v for k,v in report.items() if k!='validation_trials'}


if __name__=='__main__':
    args=parser(__doc__).parse_args()
    print(json.dumps(run(args.package,args.output),indent=2))

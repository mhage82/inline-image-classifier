"""Prepare 50 zero-shot test images for manual frontier-LLM batches and score real responses."""
from baseline.common import ROOT,SEED,parser,load_splits,read_csv,write_csv,write_json,predict_csv,evaluate,fingerprint
import argparse
import json
from pathlib import Path
import random
import shutil
from datetime import datetime,timezone

DEFAULT_BATCHES=ROOT/'baseline/llm/batches/zero_shot_50'


def prepare(package,batches=DEFAULT_BATCHES,count=50,batch_size=10):
    participant,splits=load_splits(package)
    if count<50 or count>len(splits['test']) or batch_size<1:
        raise ValueError('Use at least 50 available test items and a positive batch size')
    if batches.exists():raise ValueError('Batch folder already exists; keep responses or choose a new folder')
    selected=random.Random(SEED+50).sample(sorted(splits['test'],key=lambda r:r['image_id']),count)
    batches.mkdir(parents=True)
    prompt=(ROOT/'baseline/llm/prompt.txt').read_text(encoding='utf-8-sig')
    manifest=[]
    for start in range(0,count,batch_size):
        batch=f'batch_{start//batch_size+1:02d}';folder=batches/batch;folder.mkdir()
        items=[]
        for number,row in enumerate(selected[start:start+batch_size],1):
            original=participant/row['filename'];name=f'item_{number:02d}'+original.suffix.lower()
            shutil.copy2(original,folder/name)
            entry={'batch':batch,'item':number,'image_id':row['image_id'],'image_file':name}
            manifest.append(entry);items.append(entry)
        text=prompt+'\nAttached numbered files:\n'+'\n'.join(f"{e['item']}: {e['image_file']}" for e in items)+'\n'
        (folder/'prompt.txt').write_text(text,encoding='utf-8')
        write_csv(folder/'response_template.csv',['item','artifact_present'],[{'item':e['item'],'artifact_present':''} for e in items])
        (folder/'raw_response.txt').write_text('Paste the actual model response here after the session.\n',encoding='utf-8')
    write_csv(batches/'selected_images.csv',['batch','item','image_id','image_file'],manifest)
    write_json(batches/'model_metadata.json',{'provider':'','model':'','run_date':'','method':'manual chat; one fresh session per batch; zero-shot; numbered original-resolution images',
        'exact_prompt_files':'batch_*/prompt.txt','seed':SEED+50,'selection':'random sample from test inputs only; no test labels read',
        'source_test_csv_sha256':fingerprint(participant/'test.csv')})
    (batches/'README.txt').write_text('For every batch, start a fresh chat with the same frontier vision model. Disable memory/personalization if it contains this project or labels.\nUpload the numbered images and paste that batch prompt unchanged. Give no labeled examples.\nSave the exact response in raw_response.txt; copy its CSV into response.csv (use the template header).\nRecord the actual provider, exact model name/version shown, and run_date in model_metadata.json.\nDo not inspect hidden test labels or correct the model predictions by hand. No model calls have been made by preparation.\nRun python -m baseline.llm score after all batches are complete.\n',encoding='utf-8')
    return {'status':'prepared_not_evaluated','image_count':count,'batch_count':(count+batch_size-1)//batch_size,'path':str(batches)}


def score(package,batches,output):
    rows=read_csv(batches/'selected_images.csv')
    if len(rows)<50 or len({r['image_id'] for r in rows})!=len(rows):raise ValueError('Need at least 50 distinct items')
    participant,splits=load_splits(package)
    if not {r['image_id'] for r in rows}<={r['image_id'] for r in splits['test']}:
        raise ValueError('Selected images must belong to the test set')
    metadata=json.loads((batches/'model_metadata.json').read_text())
    for field in ('provider','model','run_date'):
        if not isinstance(metadata.get(field),str) or not metadata[field].strip():raise ValueError('Record actual '+field+' before scoring')
    if metadata['source_test_csv_sha256']!=fingerprint(participant/'test.csv'):raise ValueError('Test inputs changed since batch preparation')
    expected={}
    for row in rows:expected.setdefault(row['batch'],{})[int(row['item'])]=row['image_id']
    labels={};transcripts=[]
    for batch,items in sorted(expected.items()):
        folder=batches/batch;response=folder/'response.csv'
        parsed={}
        for row in read_csv(response):
            item=int(row['item'])
            if item in parsed or row['artifact_present'] not in ('0','1'):raise ValueError('Duplicate item or nonbinary prediction: '+batch)
            parsed[item]=int(row['artifact_present'])
        if set(parsed)!=set(items):raise ValueError('Response items do not match batch: '+batch)
        for item,image_id in items.items():labels[image_id]=parsed[item]
        transcripts.append({'batch':batch,'prompt':(folder/'prompt.txt').read_text(encoding='utf-8'),
                            'response_sha256':fingerprint(response)})
    output=output/'llm';output.mkdir(parents=True,exist_ok=True)
    predict_csv(output/'predictions_50.csv',rows,[labels[r['image_id']] for r in rows])
    truth={r['image_id']:r for r in read_csv(package/'organizer_only/solution.csv')}
    write_csv(output/'solution_subset_private.csv',['image_id','artifact_present'],[{'image_id':r['image_id'],'artifact_present':truth[r['image_id']]['artifact_present']} for r in rows])
    metrics=evaluate(output/'solution_subset_private.csv',output/'predictions_50.csv')
    report={'status':'evaluated','metadata':metadata,'metrics':metrics,'sessions':transcripts,
            'not_full_kaggle_submission':len(rows)!=len(splits['test'])}
    # Compare the other baselines on exactly the same images, when available.
    comparable={}
    for name in ('dummy','trained'):
        path=output.parent/name/'submission.csv'
        if path.exists():
            predictions={r['image_id']:r['artifact_present'] for r in read_csv(path)}
            predict_csv(output/(name+'_same_subset.csv'),rows,[int(predictions[r['image_id']]) for r in rows])
            comparable[name]=evaluate(output/'solution_subset_private.csv',output/(name+'_same_subset.csv'))
    report['other_baselines_on_same_subset']=comparable
    write_json(output/'metrics.json',report)
    return report


def main():
    cli=parser(__doc__);cli.add_argument('action',choices=['prepare','score']);cli.add_argument('--batches',type=Path,default=DEFAULT_BATCHES)
    args=cli.parse_args()
    try:
        result=prepare(args.package,args.batches) if args.action=='prepare' else score(args.package,args.batches,args.output)
    except (ValueError,OSError,KeyError) as error:cli.exit(1,str(error)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()

"""Compare uniform-random and training-majority dummy models on validation F1."""
from collections import Counter
import random
import shutil
from baseline.common import parser,load_splits,predict_csv,evaluate,write_json,selection_key,SEED


def choose_dummy(validation_metrics):
    # Ties go to majority; no test information participates in selection.
    return max(('majority','random'), key=lambda name: (validation_metrics[name]['f1'], name == 'majority'))


def run(package, output):
    participant,splits=load_splits(package);output=output/'dummy';output.mkdir(parents=True,exist_ok=True)
    labels=Counter(int(r['artifact_present']) for r in splits['train'])
    majority=max((0,1),key=lambda label:(labels[label],label))
    validation={}
    for name in ('majority','random'):
        for split in ('validation','test'):
            rng=random.Random(SEED + (1 if split=='test' else 0))
            guesses=[majority if name=='majority' else rng.randrange(2) for _ in splits[split]]
            predict_csv(output/f'{name}_{split}.csv',splits[split],guesses)
        validation[name]=evaluate(participant/'validation.csv',output/f'{name}_validation.csv')
    selected=choose_dummy(validation)
    shutil.copy2(output/f'{selected}_test.csv',output/'submission.csv')
    # Test labels are opened only after selecting the dummy from validation results.
    test={name:evaluate(package/'organizer_only/solution.csv',output/f'{name}_test.csv') for name in ('majority','random')}
    report={'seed':SEED,'random_distribution':'uniform Bernoulli(0.5)','training_label_counts':dict(labels),
            'majority_label':majority,'selected_model':selected,'selection_basis':'validation F1 only',
            'validation':validation,'test':test,'submission':'submission.csv'}
    write_json(output/'metrics.json',report);return report


if __name__=='__main__':
    import json
    args=parser(__doc__).parse_args()
    print(json.dumps(run(args.package,args.output),indent=2))

"""Summarize completed baselines and collect full-test Kaggle submission files."""
from baseline.common import ROOT,read_csv,write_csv,write_json
from pathlib import Path
import json
import shutil


def run(output):
    rows=[];submissions=output/'submissions';submissions.mkdir(parents=True,exist_ok=True)
    for name in ('dummy','trained'):
        path=output/name/'metrics.json'
        if not path.exists():continue
        report=json.loads(path.read_text())
        metrics=report['test'][report['selected_model']] if name=='dummy' else report['test']
        rows.append({'baseline':name,'status':'evaluated','test_items':metrics['count'],
                     **{k:metrics[k] for k in ('f1','precision','recall','accuracy')}})
        shutil.copy2(output/name/'submission.csv',submissions/(name+'.csv'))
    path=output/'llm/metrics.json'
    if path.exists():
        report=json.loads(path.read_text());metrics=report['metrics']
        rows.append({'baseline':'llm','status':'evaluated_subset','test_items':metrics['count'],
                     **{k:metrics[k] for k in ('f1','precision','recall','accuracy')}})
    else:rows.append({'baseline':'llm','status':'awaiting_real_model_responses','test_items':'','f1':'','precision':'','recall':'','accuracy':''})
    write_csv(output/'comparison.csv',['baseline','status','test_items','f1','precision','recall','accuracy'],rows)
    print(json.dumps(rows,indent=2))
    return rows


if __name__=='__main__':
    from baseline.common import parser
    args=parser(__doc__).parse_args();run(args.output)

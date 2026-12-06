import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT / '.tools/baseline', ROOT / '.tools/kaggle-images'):
    if path.exists():
        sys.path.insert(0, str(path))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.evaluate_predictions import evaluate

PACKAGE = ROOT / 'data/kaggle/inline-image-classifier-v1'
SEED = 20261104


def parser(description):
    result = argparse.ArgumentParser(description=description)
    result.add_argument('--package', type=Path, default=PACKAGE)
    result.add_argument('--output', type=Path, default=ROOT / 'baseline/results')
    return result


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def write_csv(path, fields, rows):
    path = Path(path);path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def write_json(path, document):
    path = Path(path);path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def predict_csv(path, rows, predictions):
    predictions = list(predictions)
    if len(rows) != len(predictions) or any(v not in (0, 1) for v in predictions):
        raise ValueError('Require one hard binary prediction per image')
    write_csv(path, ['image_id', 'artifact_present'], [
        {'image_id': row['image_id'], 'artifact_present': int(value)} for row, value in zip(rows, predictions)])


def load_splits(package):
    participant = Path(package) / 'participant_files'
    splits = {name: read_csv(participant / (name + '.csv')) for name in ('train', 'validation', 'test')}
    ids = [r['image_id'] for rows in splits.values() for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate image IDs cross split boundaries')
    for name, rows in splits.items():
        if not rows:
            raise ValueError('Empty split: ' + name)
        if name == 'test' and any(set(r) != {'image_id', 'filename'} for r in rows):
            raise ValueError('Test inputs must not contain labels')
        for row in rows:
            if name != 'test' and row.get('artifact_present') not in ('0', '1'):
                raise ValueError('Invalid training/validation label')
            path = (participant / row['filename']).resolve()
            if participant.resolve() not in path.parents or not path.is_file():
                raise ValueError('Unsafe or missing image: ' + row['filename'])
    return participant, splits


def fingerprint(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def selection_key(metrics, threshold=0.5, complexity=0):
    return (metrics['f1'], -abs(threshold - 0.5), -complexity)

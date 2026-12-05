"""Evaluate hard binary predictions against organizer solution or labeled validation CSV."""
import argparse
import csv
import json
from pathlib import Path


def read_labels(path):
    result = {}
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not {'image_id', 'artifact_present'} <= set(reader.fieldnames or []):
            raise ValueError('CSV requires image_id and artifact_present')
        for row in reader:
            key = row['image_id']
            if not key or key in result or row['artifact_present'] not in ('0', '1'):
                raise ValueError('Missing/duplicate ID or prediction outside 0/1: ' + key)
            result[key] = int(row['artifact_present'])
    if not result:
        raise ValueError('CSV must contain predictions')
    return result


def evaluate(solution, predictions):
    truth, guessed = read_labels(solution), read_labels(predictions)
    if set(truth) != set(guessed):
        raise ValueError('Prediction IDs must exactly match solution IDs')
    tp = sum(truth[k] == 1 and guessed[k] == 1 for k in truth)
    tn = sum(truth[k] == 0 and guessed[k] == 0 for k in truth)
    fp = sum(truth[k] == 0 and guessed[k] == 1 for k in truth)
    fn = sum(truth[k] == 1 and guessed[k] == 0 for k in truth)
    return {'count': len(truth), 'true_positive': tp, 'true_negative': tn,
            'false_positive': fp, 'false_negative': fn,
            'precision': tp / (tp + fp) if tp + fp else 0.0,
            'recall': tp / (tp + fn) if tp + fn else 0.0,
            'f1': 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
            'accuracy': (tp + tn) / len(truth)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solution', required=True, type=Path)
    parser.add_argument('--predictions', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(evaluate(args.solution, args.predictions), indent=2))
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + '\n')

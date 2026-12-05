"""Predict the most common training label for every test ID. No images are opened."""
import csv
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / 'data/kaggle/inline-image-classifier-v1/participant_files'
OUTPUT = REPO / 'baseline/results/majority_submission.csv'


def create_predictions(train_csv, test_csv, output_csv):
    # 1. Count the training labels.
    with Path(train_csv).open(encoding='utf-8-sig', newline='') as file:
        counts = Counter(row['artifact_present'] for row in csv.DictReader(file))
    if not counts or set(counts) - {'0', '1'}:
        raise ValueError('Training labels must be 0 or 1.')
    majority = max(('0', '1'), key=lambda label: (counts[label], label))

    # 2. Read test IDs. Image filenames and image files are not needed.
    with Path(test_csv).open(encoding='utf-8-sig', newline='') as file:
        image_ids = [row['image_id'] for row in csv.DictReader(file)]
    if not image_ids or any(not key for key in image_ids) or len(image_ids) != len(set(image_ids)):
        raise ValueError('Test image IDs must be nonempty and unique.')
    output_csv = Path(output_csv)
    if output_csv.resolve() in (Path(train_csv).resolve(), Path(test_csv).resolve()):
        raise ValueError('Output must be separate from the input CSV files.')

    # 3. Write the same majority label for every test ID.
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['image_id', 'artifact_present'])
        writer.writerows((image_id, majority) for image_id in image_ids)
    print(f'Training labels: 0 = {counts["0"]}, 1 = {counts["1"]}')
    print(f'Majority label: {majority}; predictions written: {len(image_ids)}')
    print(f'Saved: {output_csv}')


if __name__ == '__main__':
    create_predictions(DATA / 'train.csv', DATA / 'test.csv', OUTPUT)

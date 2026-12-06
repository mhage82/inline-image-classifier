from pathlib import Path
import csv
import re

from evaluate_predictions import evaluate

project_root = Path(__file__).resolve().parent.parent

solution = project_root / 'organizer_only' / 'solution.csv'
submissions_dir = project_root / 'participant_evaluations'
results_dir = project_root / 'results'

prediction_files = sorted(submissions_dir.rglob('*.csv'))

if not prediction_files:
    raise ValueError(f'No prediction files found in {submissions_dir}')

results = []
errors = []

for prediction_file in prediction_files:
    try:
        scores = evaluate(solution, prediction_file)
    except (ValueError, OSError) as error:
        errors.append((prediction_file.name, str(error)))
        continue

    match = re.search(r"run[_-]*(\d+)", prediction_file.name, re.IGNORECASE)
    run_id = f"run{match.group(1)}" if match else "check for response"

    results.append({
        "participant": prediction_file.parent.name,
        "run_id": run_id,
        "submission_file": prediction_file.name,
        "images_evaluated": scores['count'],
        "f1_score": round(scores['f1'], 4),
        "precision": round(scores['precision'], 4),
        "recall": round(scores['recall'], 4),
        "accuracy": round(scores['accuracy'], 4),
    })

if errors:
    for error in errors:
        print(f"Error evaluating {error[0]}: {error[1]}")
    raise SystemExit("Fix the errors above before proceeding.")

results.sort(key=lambda row:row['f1_score'], reverse=True)

results_dir.mkdir(exist_ok=True)
report_file = results_dir / 'evaluation_report.csv'

colums = [
    'participant',
    'run_id',
    'submission_file',
    'images_evaluated',
    'f1_score',
    'precision',
    'recall',
    'accuracy'
]

with report_file.open('w', encoding='utf-8', newline='') as file_handle:
    writer = csv.DictWriter(file_handle, fieldnames=colums)
    writer.writeheader()
    writer.writerows(results)

print(f"Evaluation report written to {report_file}")

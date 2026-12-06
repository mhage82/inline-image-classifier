# Baselines

All code and artifacts live in this repository. Run commands from the repository
root. Inputs are the existing Kaggle package; no split or label is changed.

## Setup

```powershell
python -m pip install --target .tools/baseline -r baseline/requirements.txt
```

The scripts also recognize the existing `.tools/kaggle-images` image libraries.
You can instead install requirements into your activated virtual environment.
Pinned versions are recorded in requirements.txt. No GPU is required.

## Simple majority-only script

No installation or .tools folder is needed for this script:

```powershell
python baseline/run_majority.py
```

It reads only train.csv labels and test.csv image IDs, then writes
`baseline/results/majority_submission.csv`. It never opens images, reads test
answers, trains a model, or changes the dataset. Ties choose label 1.
The longer dummy comparison below is retained for random-vs-majority evaluation.

## 1. Dummy baselines

```powershell
python -m baseline.run_dummy
```

Generates a training-majority classifier and uniform Bernoulli(0.5) random
classifier with a fixed seed. Chooses between them using validation F1; ties
prefer majority. The test solution is used only for final reporting after
selection. Training majority is class 1, not a value inferred from test labels.
Outputs are in `baseline/results/dummy/`, including the selected `submission.csv`.

## 2. Trained baseline

```powershell
python -m baseline.run_trained
```

A CPU baseline using 3,187 fixed image features: full-view resized 32x32 RGB
pixels, 16-bin color/brightness histograms, 4x4 local brightness/contrast, and
global exposure/saturation/gradient/Laplacian statistics measured at 256x256.
The full image view is retained, without cropping edges. It is a simple feature
extractor, not a pretrained neural encoder. Source photos are not modified.

A StandardScaler plus liblinear logistic regression is fit only on the 823
training examples. C is selected from [0.01, 0.1, 1, 10] and the binary threshold
from 0.25 to 0.75 in steps of 0.05, using validation F1 on 118 images. Ties prefer
the threshold closest to 0.5, then smaller C. No test labels enter extraction,
fitting, scaling, hyperparameter selection, or threshold selection. The chosen
pipeline is not refit on validation data. All settings are fixed before test
scoring. Organizer test scores must not be used for further tuning.

Feature caches are keyed by original image ID, packaged file-content hash, and
feature implementation version. Cached features are not pretrained embeddings.
Artifacts in `baseline/results/trained/` include the fitted model.joblib,
validation predictions, full-test submission.csv, and metrics/trial metadata.

## 3. Frontier LLM baseline: zero-shot, at least 50 images

```powershell
python -m baseline.llm prepare
```

This prepares `baseline/llm/batches/zero_shot_50/`. Existing batch folders are
never overwritten. The current batch set is already prepared. Selection uses
50 test inputs chosen randomly with a fixed seed; no labels are read. It has
five batches of 10 individually numbered, original-resolution packaged images.
The exact task prompt is versioned in `baseline/llm/prompt.txt` and each batch.
No prompts contain labeled examples. No network/API requests are made.

For each batch:

1. Start a fresh chat with the same frontier vision model. Avoid project chats
   or memory containing labels. Check the provider's image-use terms before
   sharing course images. Do not include hidden labels.
2. Attach the ten numbered image files (or smaller batches if the interface's
   upload limit requires it) and paste the prompt unchanged. Keep the item
   numbering and record any batch-size changes in your run metadata.
3. Save the actual response in raw_response.txt. Put its exact CSV predictions
   into response.csv, using response_template.csv as a format reference. Do not
   correct predictions manually. Missing/invalid output needs a documented
   format-only retry, not hints about the answer.
4. Record the actual provider, exact model name/version shown, and run_date in
   model_metadata.json. The score command refuses blank metadata or missing,
   duplicate, incomplete, or nonbinary responses.

After all real responses are saved:

```powershell
python -m baseline.llm score
python -m baseline.report
```

Scoring uses the hidden solution only after predictions have been collected.
It reports F1, precision, recall and accuracy, and compares dummy/trained models
on the same selected images. A 50-image CSV is not a valid full-test Kaggle
submission and is not copied into the benchmark submissions folder.

**The LLM baseline is prepared but not evaluated. There is no invented score.**
No API credentials or paid model calls are configured. Using the free chat
interface requires collecting the model responses manually.

## Results and Kaggle submissions

```powershell
python -m baseline.report
```

Upload `baseline/results/submissions/dummy.csv` and `trained.csv` separately as
prediction submissions from the competition page. Mark them as Benchmark using
the host controls. These scripts do not upload or launch the competition.
`comparison.csv` and detailed metrics.json files are organizer reports.

The F1 values reported locally cover all 236 test images. Kaggle's visible
public score uses only its Public subset and can differ. Do not tune based on
private-test results. The prepared LLM evaluation covers only 50 test images;
its same-subset comparison is recorded separately after actual responses exist.

Results, model binaries, caches, batch images, prompts annotated with selected
image IDs, and LLM responses are ignored by Git. The code, generic prompt, and
this README can be committed. Keep hidden test solutions and reports private.

Run tests with `python -m unittest discover -s tests -p 'test_*.py'`.
Image-feature tests skip in an environment without baseline image/ML libraries;
the standard-library selection and LLM-scoring tests still run.

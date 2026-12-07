---
title: Image Artifact Checker
emoji: 📷
colorFrom: green
colorTo: blue
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
pinned: false
---

# Image Artifact Checker

This is a working preview for the ARI 410/510 image artifact project. It uses the
team's initial logistic-regression baseline, not the final selected model. The
model predicts whether an image contains at least one of the project's five
artifact categories. Its score is an estimate and may not be calibrated.

## Run locally

From this directory, create and activate a Python virtual environment, then run:

```bash
python -m pip install -r requirements.txt
python app.py
```

## Selecting and connecting a model

Replace the baseline inference code and weights with the selected model when the
team chooses one. Use the exact image preprocessing and classification threshold
associated with the selected run, and credit the model's author. Keep private
annotations, test labels, and unlicensed images out of the Space.

Before the final project is submitted, add three permitted example images, the
dataset and model cards, deployment instructions, and the comparison and
limitations required by the assignment. Verify predictions and error handling
locally and from the published Space.

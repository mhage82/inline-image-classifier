# Model Card: Inline Image Artifact Classifier (`Venkat Repaka - Run 2`)

## Model Overview
* **Model Name:** Inline Image Artifact Classifier (EVA02 + Quality Features + MLP)[cite: 13]
* **Original Author:** Venkat Repaka (`run2` competition submission)[cite: 13]
* **System Integration & Deployment:** Subas Subedi, Mohammad, and Joyce (University of Michigan–Flint, ARI 410/510)[cite: 8, 13, 18]
* **Live Application:** [Image Artifact Checker on Hugging Face Spaces](https://huggingface.co/spaces/mohammadhage82/inline-image-classifier)[cite: 20, 21]
* **Repository:** [GitHub (`mhage82/inline-image-classifier`)](https://github.com/mhage82/inline-image-classifier)[cite: 13]

## Intended Use
This model is intended for automated binary quality screening of camera photographs prior to downstream computer vision processing[cite: 13]. Given an input image (`.jpg`, `.jpeg`, or `.png`), it predicts whether the image is degraded by visual artifacts (`Artifact Detected`) or clear enough for further use (`No Artifact Detected`), accompanied by a numerical confidence score (`0.00`–`1.00`)[cite: 13].

## Model Architecture & Training Details
1. **Deep Visual Backbone:** A frozen pretrained **EVA02** Vision Transformer (`timm`) extracts **768** semantic visual features from the input image[cite: 13].
2. **Engineered Image-Quality Features:** An OpenCV/NumPy pipeline computes **74** pixel-level statistics across RGB, HSV, and LAB color spaces, Laplacian sharpness variance, Sobel gradient magnitudes, spatial frequency energy, and clipping ratios.
3. **Classifier Head:** The 768 EVA02 embeddings and 74 quality metrics are concatenated into an **842-dimensional** feature vector, standardized via `StandardScaler`, and passed through a trained Multi-Layer Perceptron (MLP) neural network (`run2_classifier.joblib`) with a calibrated decision threshold[cite: 13, 20].
4. **Training Data:** Trained on 823 images and validated on 118 images from the [Inline Image Artifact Classification Dataset](DATASET_CARD.md)[cite: 13].

## Evaluation Results (Held-Out Test Set, N = 236)
| Metric | Score | Notes |
| :--- | :---: | :--- |
| **Full-Test F1 (Binary)** | **0.8933** | Highest F1 across all 13 competition submissions[cite: 13] |
| **Precision** | **0.9040** | Minimizes false alarms on clean images[cite: 13] |
| **Recall** | **0.8828** | Detects 88.3% of ground-truth defective images[cite: 13] |
| **Accuracy** | **0.8856** | Overall classification accuracy across 236 images[cite: 13] |
| **Single-Image CPU Latency** | **2.212 s** | Median across 5 timed CPU runs (excluding model load)[cite: 13] |

## Limitations & Failure Modes
* **No Defect Localization or Sub-Type Output:** Returns a binary usability label and score rather than identifying which of the five defect types occurred or where it appears in the image[cite: 13].
* **Borderline Ambiguity:** Most false positives and false negatives occur on subtle edge cases (mild focus softness or minor lighting variance) where human annotators also disagreed.
* **Domain Shift:** Artistic shallow depth-of-field (intentional background bokeh), heavy filters, or non-photographic graphics (screenshots/diagrams) can mimic blur or exposure artifacts and trigger false positives.
* **Throughput:** Single-image CPU inference takes ~2.2 seconds (plus cold-start time on Hugging Face Spaces), making it suited for interactive single-image checks rather than high-frame-rate video streams[cite: 13].

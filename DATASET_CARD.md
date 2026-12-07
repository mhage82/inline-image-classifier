# Dataset Card: Inline Image Artifact Classification Dataset

## Dataset Overview
This dataset was created by Subas Subedi, Mohammad, and Joyce for **ARI 410/510 (Fall 2026)** at the University of Michigan–Flint to train and evaluate binary image-quality screening models[cite: 8, 13, 18]. The task determines whether a camera photograph is clean enough for downstream computer vision use (`0` = No Artifact Detected) or degraded by visual defects (`1` = Artifact Detected)[cite: 13, 16].

## Artifact Categories Covered
Images labeled as containing an artifact (`1`) exhibit one or more of five visual degradation types:
1. **Physical obstruction:** Objects, fingers, or structures partially blocking the camera lens or field of view[cite: 13].
2. **Exposure issues:** Severe underexposure or overexposure that washes out visual detail[cite: 13].
3. **Lens contamination:** Dirt, smudges, water droplets, or debris on the lens surface[cite: 13].
4. **Blur:** Optical defocus or camera motion blur[cite: 13].
5. **Lens fog or condensation:** Moisture haze reducing overall contrast and clarity[cite: 13].

## Data Collection & Annotation Process
* **Collection:** All three team members collected real-world camera photographs representing both clean scenes and the five defect categories[cite: 13].
* **Annotation Guidelines & Tooling:** The team collaboratively defined written annotation guidelines before labeling[cite: 18]. Mohammad built a custom web-based annotation interface to display images and collect binary artifact labels across the team[cite: 18].
* **Inter-Annotator Agreement & Ground Truth Resolution:** On an overlapping subset of **126 images** reviewed by multiple annotators, the team achieved **88 unanimous agreements** and **38 split decisions**, yielding a **Krippendorff's alpha of 0.6859**. Remaining disagreements were reviewed and resolved by consensus to establish the final ground-truth labels (`organizer_only/solution.csv`)[cite: 13].

## Dataset Splits & Structure
The dataset contains **1,177 total images** partitioned into three splits:
* **Training set (`train.csv`):** 823 labeled images[cite: 13]
* **Validation set (`validation.csv`):** 118 labeled images[cite: 13]
* **Held-out Test set (`test.csv` / `solution.csv`):** 236 images (combined public and private Kaggle competition splits)[cite: 13]

Each CSV record contains `image_id`, `filename` (relative path under `images/`), and `artifact_present` (`0` or `1`)[cite: 16].

## Competition Leaderboard (Full 236-Image Test Set)
| Rank | Participant | Run ID | Approach Summary | Full-Test F1 | Precision | Recall | Accuracy |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | Venkat Repaka | `run2` | EVA02 embeddings + 74 image-quality features + MLP | **0.8933** | **0.9040** | 0.8828 | **0.8856** |
| 2 | Venkat Repaka | `run1` | DINOv2 + SigLIP + EVA02 + 74 quality features + RBF SVM | 0.8736 | 0.8571 | 0.8906 | 0.8602 |
| 3 | Dibya Gyawali | `run3` | Fine-tuned ResNet18 (`layer4` + linear head) + augmentation | 0.8171 | 0.8140 | 0.8203 | 0.8008 |
| 4 | Jayden Farrell | `run3` | 74 quality stats (LogReg + Extra Trees) + ResNet18 texture | 0.8041 | 0.7178 | **0.9141** | 0.7585 |
| 5 | Raafat Saeed | `run3` | Competition submission (`best_submission`) | 0.7925 | 0.7664 | 0.8203 | 0.7669 |
| 6 | MD Sirajum Muneer | `run2` | Competition submission (`run2`) | 0.7897 | 0.7483 | 0.8359 | 0.7585 |
| — | Team Baseline | `baseline` | Logistic Regression on flattened image features | 0.7304 | 0.6485 | 0.8359 | 0.6653 |

## Limitations & Ethical Considerations
* Binary labels do not encode defect severity, spatial bounding boxes, or multi-label defect categories[cite: 13].
* Borderline cases (mild softness, slight glare, or minor edge obstructions) exhibit inherent human labeling subjectivity.
* Images were collected strictly for academic computer vision research; no personally identifiable or sensitive biometric data is targeted.

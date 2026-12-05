import csv
import time
from pathlib import Path

import joblib
import numpy as np
import torch
from PIL import Image, ImageOps

from embed_features import load_model, unit
from quality_features import features


folder = Path(__file__).resolve().parent

# Load the trained classifier.
saved_model = joblib.load(folder / "run2_classifier.joblib")
classifier = saved_model["classifier"]
threshold = saved_model["threshold"]

# Get the quality features in the order used during training.
with np.load(folder / "features" / "quality.npz", allow_pickle=True) as data:
    quality_names = data["names"].tolist()

# Find the first validation image.
validation_csv = folder / "data" / "validation.csv"

image_folder = Path(
    r"C:\Users\moham\workspace\21_ML\ARI510\final_project"
    r"\inline-image-classifier-v-2-submissions"
    r"\inline-image-classifier-v-2"
)

with validation_csv.open(encoding="utf-8-sig", newline="") as file:
    first_image = next(csv.DictReader(file))

image_path = image_folder / first_image["filename"]

# Load EVA02 on the CPU.
print("Loading EVA02...")
encode, preprocess = load_model("eva02_l", "cpu")
print("EVA02 loaded.")


def predict_image(path):
    # Calculate the 74 quality features.
    quality = features(path)
    quality_vector = np.array(
        [quality[name] for name in quality_names],
        dtype=np.float32,
    )

    # Calculate features from the image and its mirror.
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")

    image.thumbnail((1536, 1536))
    batch = torch.stack([
        preprocess(image),
        preprocess(ImageOps.mirror(image)),
    ])

    with torch.no_grad():
        embeddings = unit(encode(batch))

    image_features = embeddings.mean(axis=0)

    # Combine both sets of features and make a prediction.
    all_features = np.concatenate([image_features, quality_vector])
    probability = classifier.predict_proba(all_features.reshape(1, -1))[0, 1]

    return int(probability >= threshold)


# Warm up before measuring.
predict_image(image_path)

times = []

for i in range(5):
    start = time.perf_counter()
    prediction = predict_image(image_path)
    elapsed = time.perf_counter() - start
    times.append(elapsed)

    print(f"Run {i + 1}: {elapsed:.3f} seconds, prediction: {prediction}")

print(f"Median time: {np.median(times):.3f} seconds per image")
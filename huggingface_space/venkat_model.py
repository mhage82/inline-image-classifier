import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import open_clip
import torch
from PIL import Image, ImageOps

from quality_features import features


folder = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def load_models():
    saved = joblib.load(folder / "run2_classifier.joblib")

    with open(folder / "quality_names.json", encoding="utf-8") as file:
        quality_names = json.load(file)

    eva02, _, preprocess = open_clip.create_model_and_transforms(
        "EVA02-L-14-336",
        pretrained="merged2b_s6b_b61k",
    )
    eva02 = eva02.to("cpu").eval()

    return saved, quality_names, eva02, preprocess


def predict_image(image_path):
    saved, quality_names, eva02, preprocess = load_models()

    # Calculate the 74 quality features.
    quality = features(image_path)
    quality_vector = np.array(
        [quality[name] for name in quality_names],
        dtype=np.float32,
    )

    # Calculate EVA02 features from the image and its mirror.
    with Image.open(image_path) as raw:
        image = ImageOps.exif_transpose(raw).convert("RGB")

    image.thumbnail((1536, 1536))
    batch = torch.stack([
        preprocess(image),
        preprocess(ImageOps.mirror(image)),
    ])

    with torch.no_grad():
        embeddings = eva02.encode_image(batch).float().cpu().numpy()

    embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
    image_features = embeddings.mean(axis=0)

    # Combine the features and run Venkat's classifier.
    all_features = np.concatenate([image_features, quality_vector])
    score = float(saved["classifier"].predict_proba(all_features.reshape(1, -1))[0, 1])
    prediction = int(score >= saved["threshold"])

    return prediction, score
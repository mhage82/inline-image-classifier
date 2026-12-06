import time
from pathlib import Path

import joblib
import numpy as np
import torch
from PIL import Image, ImageOps
from scipy import ndimage
from torchvision.models import ResNet18_Weights, resnet18
from torchvision.transforms import Compose, Normalize, ToTensor

folder = Path(__file__).resolve().parent

# Load Jayden's trained classifiers.
saved_model = joblib.load(folder / "run3_classifiers.joblib")

quality_logistic = saved_model["quality_logistic"]
quality_forest = saved_model["quality_forest"]
texture_logistic = saved_model["texture_logistic"]
threshold = saved_model["threshold"]

# Load the pretrained ResNet18 on the CPU.
backbone = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)
backbone = backbone.to("cpu").eval()


def quality_features(image):
    out = []
    for max_side in (192, 512):
        small = ImageOps.contain(image, (max_side, max_side), Image.Resampling.LANCZOS)
        rgb = np.asarray(small, dtype=np.float32) / 255
        gray = rgb @ np.array([.299, .587, .114], dtype=np.float32)
        contrast = rgb.max(axis=2) - rgb.min(axis=2)
        edges = np.abs(ndimage.laplace(gray))
        gradients = np.hypot(ndimage.sobel(gray, axis=0), ndimage.sobel(gray, axis=1))
        maps = np.stack([gray, contrast, edges, gradients], axis=-1)

        def summarize(region):
            light, color, edge, grad = region.reshape(-1, 4).T
            return [light.mean(), light.std(), *np.quantile(light, [.05, .5, .95]),
                    (light < .06).mean(), (light > .94).mean(), color.mean(),
                    edge.mean(), edge.std(), grad.mean(), np.quantile(grad, .9)]

        out.extend(summarize(maps))
        tiles = [summarize(tile) for strip in np.array_split(maps, 3, axis=0)
                 for tile in np.array_split(strip, 3, axis=1) if tile.size]
        out.extend(np.ravel(tiles) if len(tiles) == 9 else np.ravel([summarize(maps)] * 9))
        out.extend(np.min(tiles, axis=0))
        out.extend(np.max(tiles, axis=0))
    return np.asarray(out, dtype=np.float32)

# Use the same validation image we timed for Venkat.
image_path = Path(
    r"C:\Users\moham\workspace\21_ML\ARI510\final_project"
    r"\inline-image-classifier-v-2-submissions"
    r"\inline-image-classifier-v-2\images\validation\image_0328.jpg"
)

transform = Compose([
    ToTensor(),
    Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def predict_image(path):
    with Image.open(path) as raw:
        image = ImageOps.exif_transpose(raw).convert("RGB")

    # Calculate quality features.
    quality = quality_features(image).reshape(1, -1)

    # Calculate ResNet texture features.
    resized = image.resize((320, 320), Image.Resampling.BILINEAR)
    batch = transform(resized).unsqueeze(0)

    with torch.inference_mode():
        x = backbone.maxpool(backbone.relu(backbone.bn1(backbone.conv1(batch))))

        stats = []
        for layer in (backbone.layer1, backbone.layer2, backbone.layer3):
            x = layer(x)
            stats.extend([x.mean((2, 3)), x.std((2, 3))])

        texture = torch.cat(stats, dim=1).numpy()

    # Combine the three classifier scores.
    logistic_score = quality_logistic.predict_proba(quality)[0, 1]
    forest_score = quality_forest.predict_proba(quality)[0, 1]
    texture_score = texture_logistic.predict_proba(texture)[0, 1]

    quality_score = (logistic_score + forest_score) / 2
    final_score = (quality_score + texture_score) / 2

    return int(final_score >= threshold)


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

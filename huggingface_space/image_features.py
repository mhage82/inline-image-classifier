import numpy as np
from PIL import Image, ImageOps


def extract_features(path):
    # The same image features used to train the team's logistic-regression baseline.
    with Image.open(path) as original:
        original.seek(0)
        original.draft("RGB", (512, 512))
        image = ImageOps.exif_transpose(original).convert("RGB")
        small = np.asarray(image.resize((32, 32), Image.Resampling.BILINEAR), dtype=np.float64) / 255
        large = np.asarray(image.resize((256, 256), Image.Resampling.BILINEAR), dtype=np.float64) / 255

    gray = large @ np.array([0.299, 0.587, 0.114])
    values = [small.ravel()]
    for channel in (large[:, :, 0], large[:, :, 1], large[:, :, 2], gray):
        values.append(np.histogram(channel, bins=16, range=(0, 1))[0] / channel.size)
    local = []
    for y in range(4):
        for x in range(4):
            patch = gray[y * 64:(y + 1) * 64, x * 64:(x + 1) * 64]
            local.extend([patch.mean(), patch.std()])
    values.append(np.array(local))

    dx = np.diff(gray, axis=1)
    dy = np.diff(gray, axis=0)
    laplacian = gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:] - 4 * gray[1:-1, 1:-1]
    saturation = large.max(axis=2) - large.min(axis=2)
    stats = [gray.mean(), gray.std(), (gray < 0.05).mean(), (gray > 0.95).mean(),
             saturation.mean(), saturation.std(), np.abs(dx).mean(), dx.std(),
             np.abs(dy).mean(), dy.std(), np.abs(laplacian).mean(), laplacian.std()]
    stats.extend(np.quantile(gray, [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99]).tolist())
    values.append(np.array(stats))
    features = np.concatenate(values)
    if not np.isfinite(features).all():
        raise ValueError("Image features contain invalid values")
    return features

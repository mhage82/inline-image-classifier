from pathlib import Path
import joblib
from embed_features import load_model

folder = Path(__file__).resolve().parent

saved_model = joblib.load(folder / "run1_classifier.joblib")

classifier = saved_model["classifier"]
feature_names = saved_model["features"]
threshold = saved_model["threshold"]

print("Classifier loaded.")
print("Features:", feature_names)
print("Threshold:", threshold)

print("Loading DINOv2...")

dinov2_encode, dinov2_preprocess = load_model("dinov2_l", "cpu")

print("DINOv2 loaded.")


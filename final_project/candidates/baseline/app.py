from functools import lru_cache
from pathlib import Path

import gradio as gr
import joblib
from PIL import Image, UnidentifiedImageError

from image_features import extract_features

MODEL_PATH = Path(__file__).parent / "model.joblib"


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(MODEL_PATH)


def analyze_image(image_path):
    if image_path is None:
        raise gr.Error("Please upload an image before checking it.")
    try:
        features = extract_features(image_path)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise gr.Error("Could not read this image. Please try a JPEG, PNG, or WebP image.")

    saved = load_model()
    score = float(saved["pipeline"].predict_proba(features.reshape(1, -1))[0, 1])
    label = "Artifact detected" if score >= saved["threshold"] else "No listed artifact detected"
    return label, f"{score:.1%}"


with gr.Blocks(title="Image Artifact Checker") as demo:
    gr.Markdown(
        """
        # Image Artifact Checker
        Upload a photo to check for visual artifacts such as blur, exposure problems,
        lens contamination, obstructions, or condensation.

        This preview uses the team's initial logistic-regression baseline. The final
        model is still being selected.
        """
    )
    with gr.Row():
        with gr.Column():
            image = gr.Image(label="Upload an image (JPEG, PNG, or WebP)", type="filepath",
                             image_mode=None, sources=["upload"])
            check = gr.Button("Check image", variant="primary")
        with gr.Column():
            result = gr.Textbox(label="Result", interactive=False,
                                placeholder="The prediction will appear here.")
            score = gr.Textbox(label="Artifact score", interactive=False,
                               placeholder="The model score will appear here.")
    gr.Markdown(
        "This tool checks for the artifact categories in the project dataset. "
        "It cannot guarantee that an image is free of other problems. The score is the "
        "model's estimate and may not be a calibrated probability."
    )
    check.click(analyze_image, inputs=image, outputs=[result, score])


if __name__ == "__main__":
    demo.launch()

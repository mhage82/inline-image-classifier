import gradio as gr
from PIL import Image, UnidentifiedImageError
from venkat_model import predict_image

def analyze_image(image_path):
    if image_path is None:
        raise gr.Error("Please upload an image before checking it.")

    try:
        prediction, score = predict_image(image_path)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise gr.Error("Could not read this image. Please try a JPEG, PNG, or WebP image.")

    label = "Artifact detected" if prediction == 1 else "No listed artifact detected"
    return label, f"{score:.1%}"

with gr.Blocks(title="Image Artifact Checker") as demo:
    gr.Markdown(
        """
        # Image Artifact Checker
        Upload a photo to check for visual artifacts such as blur, exposure problems,
        lens contamination, obstructions, or condensation.

        This app uses Venkat Repaka's image artifact classifier.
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

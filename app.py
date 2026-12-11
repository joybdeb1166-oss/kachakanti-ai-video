import os
import gradio as gr

def create_video(image, audio):
    if image is None or audio is None:
        return None, "Please upload both an image and audio."

    return None, "Image and audio received! AI Lip Sync engine will be connected next."

with gr.Blocks(title="My AI Video Studio") as app:
    gr.Markdown("# My AI Video Studio")
    gr.Markdown("Upload your photo and audio to create an AI Lip Sync video.")

    image = gr.Image(type="filepath", label="Upload Your Photo")
    audio = gr.Audio(type="filepath", label="Upload Your Audio")

    button = gr.Button("Create AI Video")
    video = gr.Video(label="Your AI Video")
    message = gr.Textbox(label="Status")

    button.click(
        fn=create_video,
        inputs=[image, audio],
        outputs=[video, message]
    )

app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 7860))
)

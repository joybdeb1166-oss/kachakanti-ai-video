
import os
import gradio as gr
from gradio_client import Client, handle_file

def extract_video(result):
    if isinstance(result, str):
        return result

    if isinstance(result, dict):
        if "video" in result:
            return extract_video(result["video"])
        if "path" in result:
            return result["path"]
        if "url" in result:
            return result["url"]

    if isinstance(result, (list, tuple)):
        for item in result:
            video = extract_video(item)
            if video:
                return video

    return None


def create_video(image, audio, emotion):
    if not image or not audio:
        return None, "ছবি ও অডিও দুটোই আপলোড করুন।"

    try:
        client = Client("multimodalart/MoDA-fast-talking-head")

        result = client.predict(
            handle_file(image),
handle_file(audio),
            emotion,
            1.2,
            api_name="/generate_motion"
        )

        video_path = extract_video(result)

        if video_path:
            return video_path, "ভিডিও তৈরি হয়েছে!"

        return None, "ভিডিও পাওয়া যায়নি। আবার চেষ্টা করুন।"

    except Exception as e:
        return None, "AI সার্ভারে সমস্যা হয়েছে: " + str(e)


with gr.Blocks(title="Kachakanti AI Video App") as app:
    gr.Markdown("# Kachakanti AI Video App")
    gr.Markdown("Upload your photo and audio to create an AI talking video.")

    image = gr.Image(type="filepath", label="আপনার ছবি আপলোড করুন")
    audio = gr.Audio(type="filepath", label="আপনার অডিও আপলোড করুন")

    emotion = gr.Dropdown(
        choices=[
            "None", "Neutral", "Happiness", "Sadness",
            "Surprise", "Anger", "Fear", "Disgust", "Contempt"
        ],
        value="None",
        label="Emotion"
    )

    button = gr.Button("Create AI Video")
    video = gr.Video(label="আপনার তৈরি ভিডিও")
    message = gr.Textbox(label="Status")

    button.click(
        fn=create_video,
        inputs=[image, audio, emotion],
        outputs=[video, message]
    )

app.queue(default_concurrency_limit=1)

app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 7860))
)

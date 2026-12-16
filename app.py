
import os
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlparse

import firebase_admin
from firebase_admin import auth, firestore
from fastapi import FastAPI, UploadFile, File, Header, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from starlette.background import BackgroundTask
from gradio_client import Client, handle_file


# Firebase Admin
if not firebase_admin._apps:
    firebase_admin.initialize_app()

db = firestore.client()

app = FastAPI(title="Kachakanti AI Video App")


# Firebase Web Configuration
PAGE = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kachakanti AI Video App</title>
<style>
body {
    font-family: Arial, sans-serif;
    background: #101020;
    color: white;
    text-align: center;
    padding: 20px;
}
.box {
    max-width: 500px;
    margin: auto;
    background: #202038;
    padding: 22px;
    border-radius: 14px;
}
input, select, button {
    width: 100%;
    padding: 12px;
    margin: 10px 0;
    box-sizing: border-box;
    border-radius: 7px;
}
button {
    background: #e5a52b;
    border: 0;
    font-weight: bold;
    cursor: pointer;
}
#status { color: #ffd477; }
video { width: 100%; margin-top: 15px; }
</style>
</head>
<body>
<div class="box">
<h2>🙏 Kachakanti AI Video App</h2>
<p>ছবি ও অডিও দিয়ে AI ভিডিও তৈরি করুন।</p>

<button id="login">Sign in with Google</button>
<p id="user">আপনি এখনও Login করেননি।</p>

<hr>

<label>আপনার ছবি আপলোড করুন</label>
<input id="photo" type="file" accept="image/*">
<img id="photoPreview" style="display:none;width:100%;max-width:300px;margin:10px auto;border-radius:10px;">
<label>আপনার অডিও আপলোড করুন</label>
<input id="audio" type="file" accept="audio/*">
<audio id="audioPreview" controls style="display:none;width:100%;margin:10px 0;"></audio>
<label>Emotion</label>
<select id="emotion">
<option>None</option>
<option>Neutral</option>
<option>Happiness</option>
<option>Sadness</option>
<option>Surprise</option>
<option>Anger</option>
<option>Fear</option>
<option>Disgust</option>
<option>Contempt</option>
</select>

<button id="generate">Create AI Video</button>
<p id="status"></p>
<video id="result" controls style="display:none"></video>
</div>

<script type="module">
import { initializeApp } from
"https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";

import {
 getAuth, GoogleAuthProvider, signInWithPopup,
 onAuthStateChanged
} from
"https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";

const firebaseConfig = {
 apiKey: "AIzaSyDiCYQRsePc-3hjbOUPEABPk6KfgcCEdok",
 authDomain: "kachakanti-ai-video.firebaseapp.com",
 projectId: "kachakanti-ai-video",
 storageBucket: "kachakanti-ai-video.firebasestorage.app",
 messagingSenderId: "103139052927",
 appId: "1:103139052927:web:98de60485d979bcde19e4a",
 measurementId: "G-EXGFR7N0KH"
};

const firebaseApp = initializeApp(firebaseConfig);
const authInstance = getAuth(firebaseApp);
const provider = new GoogleAuthProvider();

let currentUser = null;

const status = document.getElementById("status");
document.getElementById("photo").addEventListener("change", (event) => {
 const file = event.target.files[0];
 const preview = document.getElementById("photoPreview");
 if (file) {
   preview.src = URL.createObjectURL(file);
   preview.style.display = "block";
 } else {
   preview.style.display = "none";
 }
});

document.getElementById("audio").addEventListener("change", (event) => {
 const file = event.target.files[0];
 const preview = document.getElementById("audioPreview");
 if (file) {
   preview.src = URL.createObjectURL(file);
   preview.style.display = "block";
 } else {
   preview.style.display = "none";
 }
});
document.getElementById("login").onclick = async () => {
 try {
   await signInWithPopup(authInstance, provider);
 } catch (error) {
   status.textContent = "Login সমস্যা: " + error.message;
 }
};

onAuthStateChanged(authInstance, (user) => {
 currentUser = user;

 if (user) {
   document.getElementById("user").textContent =
     "Login হয়েছে: " + user.email;
   document.getElementById("login").textContent = "Google Login হয়েছে";
 } else {
   document.getElementById("user").textContent =
     "আপনি এখনও Login করেননি।";
 }
});

document.getElementById("generate").onclick = async () => {
 try {
   if (!currentUser) {
     status.textContent = "প্রথমে Google Login করুন।";
     return;
   }

   const photo = document.getElementById("photo").files[0];
   const audio = document.getElementById("audio").files[0];

   if (!photo || !audio) {
     status.textContent = "ছবি ও অডিও দুটোই আপলোড করুন।";
     return;
   }

   status.textContent = "ভিডিও তৈরি হচ্ছে। অপেক্ষা করুন...";
   document.getElementById("generate").disabled = true;

   const token = await currentUser.getIdToken();

   const formData = new FormData();
   formData.append("image", photo);
   formData.append("audio", audio);
   formData.append("emotion",
     document.getElementById("emotion").value);

   const response = await fetch("/generate", {
     method: "POST",
     headers: { "Authorization": "Bearer " + token },
     body: formData
   });

   if (!response.ok) {
     const error = await response.json();
     throw new Error(error.detail || "ভিডিও তৈরি হয়নি।");
   }

   const blob = await response.blob();
   const videoUrl = URL.createObjectURL(blob);

   const video = document.getElementById("result");
   video.src = videoUrl;
   video.style.display = "block";

   status.textContent = "ভিডিও তৈরি হয়েছে!";

 } catch (error) {
   status.textContent = error.message;
 } finally {
   document.getElementById("generate").disabled = false;
 }
};
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


def extract_video(result):
    if isinstance(result, str):
        return result

    if isinstance(result, dict):
        for key in ("video", "path", "url"):
            if key in result:
                found = extract_video(result[key])
                if found:
                    return found

    if isinstance(result, (list, tuple)):
        for item in result:
            found = extract_video(item)
            if found:
                return found

    return None


def reserve_daily_video(uid):
    today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    doc_ref = db.collection("daily_usage").document(uid + "_" + today)

    transaction = db.transaction()

    @firestore.transactional
    def create_record(transaction):
        snapshot = doc_ref.get(transaction=transaction)

        if not snapshot.exists:
            transaction.create(doc_ref, {
                "uid": uid,
                "date": today,
                "count": 1,
                "status": "processing"
            })
            return True

        data = snapshot.to_dict()
        count = data.get("count", 1)

        if count >= 3:
            return False

        transaction.update(doc_ref, {"count": count + 1})
        return True

    allowed = create_record(transaction)

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="আজকের ৩টি ফ্রি ভিডিও ইতিমধ্যে ব্যবহার করেছেন। আগামীকাল আবার চেষ্টা করুন।"
        )

    return doc_ref

def release_daily_video(doc_ref):
    """Release one daily video slot when generation fails."""
    transaction = db.transaction()

    @firestore.transactional
    def release(transaction):
        snapshot = doc_ref.get(transaction=transaction)

        if not snapshot.exists:
            return

        data = snapshot.to_dict() or {}
        count = data.get("count", 1)

        if count <= 1:
            transaction.delete(doc_ref)
        else:
            transaction.update(doc_ref, {"count": count - 1})

    release(transaction)

def remove_file(path):
    try:
        if path and os.path.isfile(path):
            os.remove(path)
    except Exception:
        pass


@app.post("/generate")
def generate_video(
    image: UploadFile = File(...),
    audio: UploadFile = File(...),
    emotion: str = Form("None"),
    authorization: str = Header(None)
):
    reserved_doc = None
    image_path = None
    audio_path = None

    allowed_emotions = [
        "None", "Neutral", "Happiness", "Sadness",
        "Surprise", "Anger", "Fear", "Disgust", "Contempt"
    ]

    try:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=401,
                detail="প্রথমে Google Login করুন।"
            )

        token = authorization.split(" ", 1)[1]
        decoded = auth.verify_id_token(token)
        uid = decoded["uid"]

        if emotion not in allowed_emotions:
            raise HTTPException(status_code=400, detail="Invalid emotion.")

        image_ext = Path(image.filename or "").suffix.lower()
        audio_ext = Path(audio.filename or "").suffix.lower()

        if image_ext not in [".jpg", ".jpeg", ".png", ".webp"]:
            raise HTTPException(
                status_code=400,
                detail="JPG, PNG বা WEBP ছবি দিন।"
            )

        if audio_ext not in [".wav", ".mp3", ".m4a", ".ogg"]:
            raise HTTPException(
                status_code=400,
                detail="সমর্থিত অডিও ফাইল দিন।"
            )

        if image.size is not None and image.size > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="ছবির সাইজ ১০ MB-এর কম হতে হবে।"
            )

        if audio.size is not None and audio.size > 20 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="অডিওর সাইজ ২০ MB-এর কম হতে হবে।"
            )

        reserved_doc = reserve_daily_video(uid)

        with tempfile.NamedTemporaryFile(delete=False, suffix=image_ext) as f:
            image_path = f.name
            shutil.copyfileobj(image.file, f)

        with tempfile.NamedTemporaryFile(delete=False, suffix=audio_ext) as f:
            audio_path = f.name
            shutil.copyfileobj(audio.file, f)

        # Original MoDA AI engine
        client = Client("multimodalart/MoDA-fast-talking-head")

        result = client.predict(
            handle_file(image_path),
            handle_file(audio_path),
            emotion,
            1.2,
            api_name="/generate_motion"
        )

        video_path = extract_video(result)

        if not video_path or not os.path.isfile(video_path):
            raise HTTPException(
                status_code=502,
                detail="AI সার্ভার ভিডিও দিতে পারেনি। পরে আবার চেষ্টা করুন।"
            )

        return FileResponse(
            video_path,
            media_type="video/mp4",
            filename="kachakanti-ai-video.mp4",
            background=BackgroundTask(remove_file, video_path)
        )

    except HTTPException:
        if reserved_doc is not None:
            release_daily_video(reserved_doc)
        raise

    except Exception as e:
        if reserved_doc is not None:
            release_daily_video(reserved_doc)

        raise HTTPException(
            status_code=502,
            detail="AI সার্ভারে সমস্যা হয়েছে: " + str(e)[:500]
        )

    finally:
        remove_file(image_path)
        remove_file(audio_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 7860))
    )

from flask import Flask, render_template , request, jsonifysession, redirect, url_for, send_file
from datetime import datetime
import csv
import io
import os, uuid, io, datetime

import boto3
from google.cloud import firestore
from dotenv import load_dotenv

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Dummy leaderboard data
leaderboard_data = [
    {"genre": "Pop", "count": 25},
    {"genre": "Rock", "count": 18},
    {"genre": "Jazz", "count": 12},
    {"genre": "Classical", "count": 8},
    {"genre": "Hip-Hop", "count": 5}
]

@app.route("/")
def home():
    return render_template("index.html", leaderboard=leaderboard_data)

# Add history (example data for testing)
@app.route("/add_history")
def add_history():
    new_entry = {
        "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "file_name": "song_example.mp3",
        "predicted_genre": "Pop",
        "confidence": "87%"
    }
    if "history" not in session:
        session["history"] = []
    session["history"].append(new_entry)
    session.modified = True
    return redirect(url_for("history"))

@app.route("/history")
def history():
    history_data = session.get("history", [])
    return render_template("history.html", history=history_data)

@app.route("/download_history")
def download_history():
    history_data = session.get("history", [])
    if not history_data:
        return redirect(url_for("history"))

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["Date/Time", "File Name", "Predicted Genre", "Confidence"])
    writer.writeheader()
    for row in history_data:
        writer.writerow({
            "Date/Time": row["datetime"],
            "File Name": row["file_name"],
            "Predicted Genre": row["predicted_genre"],
            "Confidence": row["confidence"]
        })
    output.seek(0)

    return send_file(io.BytesIO(output.getvalue().encode()),
                     mimetype="text/csv",
                     as_attachment=True,
                     download_name="user_history.csv")
@app.route("/leaderboard")
def leaderboard():
    genres = list(leaderboard_data.keys())
    counts = list(leaderboard_data.values())
    return render_template("leaderboard.html", genres=genres, counts=counts)
# Translations (for UI + genre descriptions)
translations = {
    "en": {
        "title": "🎵 Music Genre Classifier",
        "tagline": "Upload or record audio to discover its genre instantly!",
        "genre_desc": {
            "Pop": "A genre known for catchy melodies and widespread popularity.",
            "Rock": "A genre with strong beats, electric guitars, and energetic vibes."
        }
    },
    "hi": {
        "title": "🎵 संगीत शैली वर्गीकरण",
        "tagline": "ऑडियो अपलोड करें या रिकॉर्ड करें और तुरंत इसकी शैली जानें!",
        "genre_desc": {
            "Pop": "एक शैली जो आकर्षक धुनों और व्यापक लोकप्रियता के लिए जानी जाती है।",
            "Rock": "एक शैली जिसमें तेज़ ताल, इलेक्ट्रिक गिटार और ऊर्जावान माहौल होता है।"
        }
    },
    "es": {
        "title": "🎵 Clasificador de Géneros Musicales",
        "tagline": "¡Sube o graba audio para descubrir su género al instante!",
        "genre_desc": {
            "Pop": "Un género conocido por melodías pegadizas y gran popularidad.",
            "Rock": "Un género con ritmos fuertes, guitarras eléctricas y gran energía."
        }
    }
}

@app.route("/")
def home():
    return render_template("multi_language.html", default_lang="en", translations=translations)

@app.route("/get_translation", methods=["POST"])
def get_translation():
    lang = request.json.get("lang", "en")
    return jsonify(translations.get(lang, translations["en"]))
# ----- S3 client (boto3) -----
S3_BUCKET = os.getenv("S3_BUCKET")
s3 = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION")
)

# ----- Firestore client for metadata -----
# Set GOOGLE_APPLICATION_CREDENTIALS env var to path to service account json
db = firestore.Client()

def upload_file_to_s3(file_stream, filename, content_type):
    key = f"uploads/{uuid.uuid4().hex}_{filename}"
    s3.upload_fileobj(
        Fileobj=file_stream,
        Bucket=S3_BUCKET,
        Key=key,
        ExtraArgs={"ContentType": content_type, "ACL": "private"}  # private recommended
    )
    # Optionally create a presigned URL for client access (expires in seconds)
    url = s3.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": S3_BUCKET, "Key": key},
        ExpiresIn=3600  # 1 hour
    )
    return key, url

@app.route("/upload", methods=["POST"])
def upload():
    f = request.files.get("audio")
    if not f:
        return jsonify({"error":"no file"}), 400

    filename = f.filename
    content_type = f.mimetype

    # 1) upload to s3
    key, presigned_url = upload_file_to_s3(f.stream, filename, content_type)

    # 2) run your feature extraction + model prediction here
    # features = extract_features_from_stream(f)  # implement as needed
    # pred, confidence = model_predict(features)

    # For illustration:
    pred = "Pop"
    confidence = 0.84

    # 3) save metadata to Firestore
    doc = {
        "file_name": filename,
        "s3_key": key,
        "s3_url": presigned_url,
        "predicted_genre": pred,
        "confidence": float(confidence),
        "timestamp": datetime.datetime.utcnow()
    }
    db.collection("predictions").add(doc)

    return jsonify({"prediction": pred, "confidence": confidence, "url": presigned_url})
if __name__ == "__main__":
    app.run(debug=True)

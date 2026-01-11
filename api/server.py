from flask import Flask, render_template, request, jsonify
import base64
import cv2
import numpy as np
from face_recognition.detector import detect_faces
from face_recognition.embedding import get_embedding
from face_recognition.recognition import recognize_face
from database.db import save_person, init_db

app = Flask(
    __name__,
    template_folder="../templates",
    static_folder="../static"
)

init_db()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register")
def register_page():
    return render_template("register.html")

@app.route("/recognize")
def recognize_page():
    return render_template("recognize.html")


@app.route("/api/register_face", methods=["POST"])
def register_face():
    data = request.get_json()
    name = data.get("name")
    image_data = data.get("image")

    if not name or not image_data:
        return jsonify({"error": "Nedostaju podaci (ime ili slika)"}), 400

    frame = decode_base64_image(image_data)
    if frame is None:
        return jsonify({"error": "Neispravna slika"}), 400

    boxes = detect_faces(frame)
    if not boxes:
        return jsonify({"error": "Lice nije detektirano"}), 400

    embedding = get_embedding(frame)
    if embedding is None:
        return jsonify({"error": "Embedding nije generiran"}), 500


    existing_person = recognize_face(embedding)

    if existing_person:
        return jsonify({
            "already_exists": True,
            "message": f"Osoba '{existing_person.name}' već postoji u bazi podataka",
            "name": existing_person.name
        })

    save_person(name=name, embedding=embedding)

    print(f"[REGISTER] {name} spremljen")

    return jsonify({
        "registered": True,
        "message": f"Radnik '{name}' uspješno registriran",
        "name": name
    })


@app.route("/api/recognize_face", methods=["POST"])
def recognize_face_api():
    data = request.get_json()
    image_data = data.get("image")

    if not image_data:
        return jsonify({"error": "Slika nije poslana"}), 400

    frame = decode_base64_image(image_data)
    if frame is None:
        return jsonify({"error": "Neispravna slika"}), 400

    boxes = detect_faces(frame)
    if not boxes:
        return jsonify({"error": "Lice nije detektirano"}), 400

    embedding = get_embedding(frame)
    if embedding is None:
        return jsonify({"error": "Embedding nije generiran"}), 500

    person = recognize_face(embedding)

    if person:
        return jsonify({
            "recognized": True,
            "name": person.name
        })

    return jsonify({
        "recognized": False,
        "message": "Osoba nije prepoznata"
    })

# -------------------------------
# Helper: base64 → OpenCV image
# -------------------------------
def decode_base64_image(image_data):
    try:
        image_bytes = base64.b64decode(image_data.split(",")[1])
        np_arr = np.frombuffer(image_bytes, np.uint8)
        return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    except Exception:
        return None

if __name__ == "__main__":
    app.run(debug=True)

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import base64
import cv2
import numpy as np
from face_recognition.detector import detect_faces
from face_recognition.embedding import get_embedding
from database.db import (
    save_person,
    init_db,
    get_all_people,
    get_person_by_name,
    increment_access_count_by_name,
)

SIMILARITY_THRESHOLD = 0.75

app = Flask(
    __name__,
    template_folder="../templates",
    static_folder="../static"
)

# Flask session secret key
app.secret_key = "dev-secret-key-change-me"

init_db()

people_embeddings = []
people_names = []
people_is_admin = []

def load_embeddings_into_memory():
    global people_embeddings, people_names, people_is_admin
    try:
        people = get_all_people()
    except Exception as e:
        print("Problem s učitavanjem osoba iz baze.", e)
        people = []

    people_embeddings = [np.frombuffer(p.embedding, dtype=np.float16) for p in people]
    people_names = [p.name for p in people]
    people_is_admin = [p.is_admin for p in people]

load_embeddings_into_memory()

def decode_base64_image(image_data):
    try:
        image_bytes = base64.b64decode(image_data.split(",")[1])
        np_arr = np.frombuffer(image_bytes, np.uint8)
        return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    except Exception:
        return None

def recognize_face_in_memory(embedding):
    if not people_embeddings:
        return None

    sims = []
    for e in people_embeddings:
        if e.shape != embedding.shape:
            continue
        sim = np.dot(embedding, e) / (np.linalg.norm(embedding) * np.linalg.norm(e))
        sims.append(sim)

    if not sims:
        return None

    best_idx = int(np.argmax(sims))
    if sims[best_idx] >= SIMILARITY_THRESHOLD:
        class Person:
            name = people_names[best_idx]
            is_admin = people_is_admin[best_idx]
        return Person()
    return None

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register")
def register_page():
    return render_template("register.html")

@app.route("/recognize")
def recognize_page():
    return render_template("recognize.html")

@app.route("/admin")
def admin_page():
    if not session.get("is_admin"):
        return redirect(url_for("my_stats_page"))
    return render_template("admin.html")

@app.route("/mystats")
def my_stats_page():
    return render_template("mystats.html")

@app.route("/api/register_face", methods=["POST"])
def register_face():
    data = request.get_json()
    name = data.get("name")
    image_data = data.get("image")

    if not name or not image_data:
        return jsonify({"error": "Nedostaju podaci"}), 400

    frame = decode_base64_image(image_data)
    if frame is None:
        return jsonify({"error": "Neispravna slika"}), 400

    boxes = detect_faces(frame)
    if not boxes:
        return jsonify({"error": "Lice nije detektirano"}), 400

    embedding = get_embedding(frame)
    if embedding is None:
        return jsonify({"error": "Embedding nije generiran"}), 500

    existing_person = recognize_face_in_memory(embedding)
    if existing_person:
        return jsonify({
            "already_exists": True,
            "message": f"Osoba već postoji u bazi podataka pod imenom : '{existing_person.name}' ",
            "name": existing_person.name
        })

    save_person(name=name, embedding=embedding)
    people_embeddings.append(embedding)
    people_names.append(name)
    people_is_admin.append(False)

    return jsonify({
        "registered": True,
        "message": f"Osoba '{name}' uspješno registrirana",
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

    person = recognize_face_in_memory(embedding)
    if person:
        increment_access_count_by_name(person.name)

        # Spremi u session
        session["user_name"] = person.name
        session["is_admin"] = person.is_admin

        return jsonify({
            "recognized": True,
            "name": person.name,
            "redirect": "/admin" if person.is_admin else "/mystats"
        })

    return jsonify({"recognized": False, "error": "Lice nije prepoznato"})

@app.route("/api/people", methods=["GET"])
def get_all_people_api():
    people = get_all_people()
    return jsonify([{"id": p.id, "name": p.name} for p in people])

@app.route("/api/admin/workers", methods=["GET"])
def admin_get_workers():
    if not session.get("is_admin"):
        return jsonify({"error": "Zabranjen pristup"}), 403

    people = get_all_people()
    return jsonify([
        {"name": p.name, "access_count": p.access_count}
        for p in people
    ])

@app.route("/api/mystats", methods=["GET"])
def my_stats_api():
    if "user_name" not in session:
        return jsonify({"error": "Niste prepoznati u sustavu."}), 400

    name = session["user_name"]
    person = get_person_by_name(name)

    if not person:
        return jsonify({"error": "Osoba nije pronađena u bazi."}), 404

    return jsonify({
        "name": person.name,
        "access_count": person.access_count
    })

if __name__ == "__main__":
    app.run(debug=True)

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import base64
import cv2
import numpy as np
import pytz
from datetime import timezone
from face_recognition.detector import detect_faces
from face_recognition.embedding import get_embedding
from database.db import (
    save_person,
    init_db,
    get_all_people,
    get_person_by_name,
    increment_access_count_by_name,
    log_access,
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

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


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
        employee_id = increment_access_count_by_name(person.name)
        log_access(employee_id)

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

    local_tz = pytz.timezone("Europe/Zagreb")
    people = get_all_people()
    response = []

    for p in people:
        last_seen_local = None
        if p.last_seen:
            last_seen_local = (
                p.last_seen
                .replace(tzinfo=timezone.utc)
                .astimezone(local_tz)
                .strftime("%d.%m.%Y %H:%M:%S")
            )

        response.append({
            "id": p.id,
            "name": p.name,
            "access_count": p.access_count,
            "last_seen": last_seen_local
        })

    return jsonify(response)


@app.route("/api/admin/user/<int:user_id>/export")
def export_user_access(user_id):
    if not session.get("is_admin"):
        return jsonify({"error": "Zabranjen pristup"}), 403

    from openpyxl import Workbook
    from flask import send_file
    import io
    from database.db import Session
    from database.models import AccessLog, Employee

    db_session = Session()
    logs = db_session.query(AccessLog)\
        .filter(AccessLog.employee_id == user_id)\
        .order_by(AccessLog.accessed_at.asc())\
        .all()

    user = db_session.query(Employee).get(user_id)

    wb = Workbook()
    ws = wb.active
    ws.title = "Pristupi"
    ws.append(["Ime", "Vrijeme pristupa"])

    for log in logs:
        ws.append([user.name, log.accessed_at.strftime("%d.%m.%Y %H:%M:%S")])

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    db_session.close()

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{user.name}_pristupi.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.route("/admin/user/<int:user_id>")
def admin_user_detail(user_id):
    if not session.get("is_admin"):
        return redirect(url_for("index"))

    return render_template("admin_user.html", user_id=user_id)


@app.route("/api/admin/user/<int:user_id>/logs")
def admin_user_logs(user_id):
    if not session.get("is_admin"):
        return jsonify({"error": "Zabranjen pristup"}), 403

    from database.db import Session
    from database.models import AccessLog
    from datetime import timezone
    import pytz

    local_tz = pytz.timezone("Europe/Zagreb")
    db = Session()

    logs = db.query(AccessLog)\
        .filter(AccessLog.employee_id == user_id)\
        .order_by(AccessLog.accessed_at.desc())\
        .all()

    result = [
        log.accessed_at
        .replace(tzinfo=timezone.utc)
        .astimezone(local_tz)
        .strftime("%d.%m.%Y %H:%M:%S")
        for log in logs
    ]

    db.close()
    return jsonify(result)



@app.route("/api/mystats", methods=["GET"])
def my_stats_api():
    if "user_name" not in session:
        return jsonify({"error": "Niste prepoznati u sustavu."}), 400

    name = session["user_name"]

    from database.db import get_person_by_name
    person = get_person_by_name(name)

    if not person:
        return jsonify({"error": "Osoba nije pronađena u bazi."}), 404

    # --- KONVERZIJA UTC -> lokalno ---
    local_tz = pytz.timezone("Europe/Zagreb")

    last_seen_local = None
    if person.last_seen:
        last_seen_local = (
            person.last_seen
            .replace(tzinfo=timezone.utc)
            .astimezone(local_tz)
            .strftime("%d.%m.%Y %H:%M:%S")
        )

    return jsonify({
        "name": person.name,
        "access_count": person.access_count,
        "last_seen": last_seen_local,
    })

@app.route("/api/mystats/details", methods=["GET"])
def my_access_history():
    if "user_name" not in session:
        return jsonify({"error": "Niste prijavljeni"}), 401

    from database.db import get_person_by_name
    from database.models import AccessLog
    from database.db import Session

    person = get_person_by_name(session["user_name"])
    session_db = Session()

    logs = session_db.query(AccessLog)\
        .filter(AccessLog.employee_id == person.id)\
        .order_by(AccessLog.accessed_at.desc())\
        .all()

    session_db.close()

    return jsonify({
        "name": person.name,
        "access_count": person.access_count,
        "history": [
            log.accessed_at.isoformat()
            for log in logs
        ]
    })



if __name__ == "__main__":
    app.run(debug=True)

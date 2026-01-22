from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import pytz
from datetime import timezone
from face_recognition.embedding import get_embedding
from api.image_utils import decode_base64_image
from api.face_utils import recognize_face, load_embeddings
from openpyxl import Workbook
from flask import send_file
import io
from uuid import uuid4
from database.db import Session
from database.models import AccessLog, Employee
from database.db import (
    save_person,
    init_db,
    get_all_people,
    get_person_by_id,
    increment_access_count,
    log_access,
)

app = Flask(
    __name__,
    template_folder="../templates",
    static_folder="../static"
)

# Demo secret key
app.secret_key = "dev-secret-key-change-me"

init_db()
load_embeddings()

pending_embeddings = {}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/scan")
def scan_page():
    return render_template("scan.html")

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


@app.route("/api/scan_face", methods=["POST"])
def scan_face():
    data = request.get_json()
    image = data.get("image")
    
    if not image:
        return jsonify({"error": "Slika nije poslana"}), 400

    frame = decode_base64_image(image)
    if frame is None:
        return jsonify({"error": "Neispravna slika"}), 400

    embedding = get_embedding(frame)
    if embedding is None:
        return jsonify({"error": "Lice nije detektirano. Pokušajte ponovno frontalno."}), 400

    person = recognize_face(embedding)
    if person:
        session["user_id"] = person.id
        session["is_admin"] = person.is_admin

        increment_access_count(person.id)
        log_access(person.id)

        return jsonify({
            "recognized": True,
            "redirect": "/admin" if person.is_admin else "/mystats"
        })

    temp_id = str(uuid4())
    pending_embeddings[temp_id] = embedding
    session["pending_embedding_id"] = temp_id

    return jsonify({
        "recognized": False,
        "redirect": "/register/details"
    })

@app.route("/register/details", methods=["GET", "POST"])
def register_details():
    temp_id = session.get("pending_embedding_id")
    if not temp_id or temp_id not in pending_embeddings:
        return redirect(url_for("index"))

    if request.method == "POST":
        data = request.form
        embedding = pending_embeddings.pop(temp_id, None)
        if embedding is None:
            return redirect(url_for("index"))

        person = save_person(
            first_name=data.get("first_name", "").strip(),
            last_name=data.get("last_name", "").strip(),
            age=int(data.get("age", 0)),
            gender=data.get("gender", ""),
            race=data.get("race", ""),
            embedding=embedding
        )
        
        increment_access_count(person.id)
        log_access(person.id)

        load_embeddings()

        session.pop("pending_embedding_id", None)
        session["user_id"] = person.id
        session["is_admin"] = person.is_admin
        session["user_name"] = person.first_name

        return redirect(url_for("my_stats_page"))

    return render_template("register_details.html")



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
            "first_name": p.first_name,
            "last_name": p.last_name,
            "access_count": p.access_count,
            "last_seen": last_seen_local
        })

    return jsonify(response)


@app.route("/api/admin/user/<int:user_id>/export")
def export_user_access(user_id):
    if not session.get("is_admin"):
        return jsonify({"error": "Zabranjen pristup"}), 403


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
    full_name = f"{user.first_name} {user.last_name}"

    for log in logs:
        ws.append([
            full_name,
            log.accessed_at.strftime("%d.%m.%Y %H:%M:%S")
        ])

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    db_session.close()

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{user.first_name}_{user.last_name}_pristupi.xlsx",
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

@app.route("/api/admin/user/<int:user_id>/delete", methods=["POST"])
def admin_delete_user(user_id):
    if not session.get("is_admin"):
        return jsonify({"error": "Zabranjen pristup"}), 403


    db_session = Session()
    try:
        user = db_session.query(Employee).get(user_id)
        if not user:
            return jsonify({"error": "Korisnik ne postoji"}), 404

        db_session.query(AccessLog).filter(AccessLog.employee_id == user_id).delete()

        db_session.delete(user)
        db_session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db_session.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db_session.close()


@app.route("/api/mystats", methods=["GET"])
def my_stats_api():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"error": "Niste prijavljeni"}), 401

    person = get_person_by_id(user_id)
    if not person:
        return jsonify({"error": "Korisnik ne postoji"}), 404

    local_tz = pytz.timezone("Europe/Zagreb")
    last_seen_local = None
    if person.last_seen:
        last_seen_local = (
            person.last_seen.replace(tzinfo=timezone.utc)
            .astimezone(local_tz)
            .strftime("%d.%m.%Y %H:%M:%S")
        )

    return jsonify({
        "first_name": person.first_name,
        "last_name": person.last_name,
        "age": person.age,
        "gender": person.gender,
        "race": person.race,
        "access_count": person.access_count,
        "last_seen": last_seen_local
    })


@app.route("/api/mystats/details", methods=["GET"])
def my_access_history():
    if "user_id" not in session:
        return jsonify({"error": "Niste prijavljeni"}), 401

    local_tz = pytz.timezone("Europe/Zagreb")

    db = Session()

    logs = db.query(AccessLog)\
        .filter(AccessLog.employee_id == session["user_id"])\
        .order_by(AccessLog.accessed_at.desc())\
        .all()

    db.close()

    return jsonify({
        "history": [
            log.accessed_at.replace(tzinfo=timezone.utc)
                           .astimezone(local_tz)
                           .strftime("%d.%m.%Y %H:%M:%S")
            for log in logs
        ]
    })


@app.route("/myprofile", methods=["GET", "POST"])
def my_profile():
    if "user_id" not in session:
        return redirect(url_for("index"))

    person = get_person_by_id(session["user_id"])
    if not person:
        return redirect(url_for("index"))

    if request.method == "POST":
        data = request.form
        session_db = Session()
        try:
            person.first_name = data["first_name"]
            person.last_name = data["last_name"]
            person.age = int(data["age"])
            person.gender = data["gender"]
            person.race = data["race"]
            session_db.add(person)
            session_db.commit()
            session["user_name"] = person.first_name  
        except Exception as e:
            session_db.rollback()
            return f"Greška: {e}", 500
        finally:
            session_db.close()

        return redirect(url_for("my_stats_page"))

    return render_template("myprofile.html", person=person)


if __name__ == "__main__":
    app.run(debug=True)

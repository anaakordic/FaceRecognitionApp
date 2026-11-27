Face Recognition Attendance System

A web application that logs users in and records their attendance by scanning their face with a webcam, with no username or password. Built as a university thesis project for schools, universities and small organisations that want a simple attendance log.

![Application Demo](assets/DEMO.gif)

## Features
 
- **Face login:** the browser captures a webcam frame, and the server detects the face and matches it against registered users.
- **Self-registration:** if the face is not recognised, the user is sent to a short form (first name, last name, email) and is enrolled with the face they just scanned.
- **Attendance log:** every successful recognition increments the user's access count and writes a timestamped entry.
- **User area:** users see their own access history and can edit their profile.
- **Admin panel:** admins can list, search and sort users, view each user's log, export a user's attendance to Excel, edit profiles and delete users.
- **Role-based access:** two roles, `admin` and `user`. Admin pages are not reachable by regular users.

## How it works
 
```
Webcam frame (browser, base64)
        |
        v
MTCNN face detection  ->  InceptionResnetV1 (pretrained on VGGFace2)
        |                              |
        |                    512-dimensional embedding
        v                              |
   no face found                       v
   -> error shown          cosine similarity against stored embeddings
                                       |
                 similarity >= 0.70 ---+--- below 0.70
                         |                      |
                  log in + record         registration form
                    attendance            (new embedding is stored)
```
 
## Limitations and responsible use
 
- **Single enrolment image:** each user is represented by one embedding taken at registration, so changes in lighting, pose, glasses or appearance can cause false rejects and duplicate registrations.
- **No liveness detection:** a printed photo or a video of a registered person could be accepted.
- **Fixed threshold:** 0.70 was chosen by hand and has not been tuned on a labelled dataset.
- **Possible bias:** the underlying model's accuracy can differ across skin tones, ages and genders. This has not been measured here.
- **Small scale:** matching compares against every stored embedding in a loop, which is fine for tens to a few hundred users but not designed for large deployments.
- **Not production-hardened:** the Flask secret key is a demo value, there is no HTTPS, no rate limiting, and the database is unencrypted.
- **Not an access-control system:** it is intended for attendance logging, not for guarding anything sensitive.

## Data privacy
 
Face data is biometric data, a special category of personal data under the GDPR. In this project:
 
- Original face images are **not stored**. The captured frame is processed in memory, and the generated face embedding and user information are stored in the local SQLite database.
- Embeddings can still identify a person, so the database should be treated as sensitive. `*.db` files are excluded from version control via `.gitignore`.
- Anyone deploying this for real users needs a legal basis (typically explicit consent), a retention policy and a way to honour deletion requests. Admins can currently delete users from the admin panel.
- Do not commit real people's faces, embeddings or the database to a public repository. Use consenting volunteers or synthetic data for demos.


## Tech stack
 
| Area | Technology |
|---|---|
| Language | Python 3.10 |
| Web framework | Flask |
| Face detection / embeddings | facenet-pytorch (MTCNN, InceptionResnetV1), PyTorch |
| Image handling | OpenCV, NumPy |
| Database | SQLite via SQLAlchemy ORM |
| Export | openpyxl (Excel) |
| Frontend | HTML5, Tailwind CSS, vanilla JavaScript |
 
A GPU is **not required**. The models run on CPU, and use CUDA automatically if it is available.
 
## Database schema
 
```
roles(id, name)
employees(id, first_name, last_name, email, embedding, access_count, last_seen, role_id -> roles.id)
access_logs(id, employee_id -> employees.id, accessed_at)
```
 
One role has many employees, and one employee has many access log entries.
 
## Project structure
 
```
api/                 Flask app (server.py), face matching (face_utils.py), image decoding (image_utils.py)
database/            SQLAlchemy models (models.py) and database helpers (db.py)
face_recognition/    Face detection and embedding generation (embedding.py)
templates/           HTML pages: scan, registration, user stats, profile, admin panel
static/              Static assets
requirements.txt     Python dependencies
```
 
## Setup
 
This project requires Python 3.10.
 
```
python -m venv venv

venv\Scripts\activate

pip install -r requirements.txt

python -m api.server
```
 
Open in browser: http://127.0.0.1:5000
 
The database (`employees.db`) and the `admin` / `user` roles are created automatically on first start, so no separate initialisation step is needed. The first run also downloads the pretrained model weights, which needs an internet connection.
 
Webcam access in the browser works on `localhost`. Other machines on the network would need HTTPS.

 
Webcam access in the browser works on `localhost`. Other machines on the network would need HTTPS.
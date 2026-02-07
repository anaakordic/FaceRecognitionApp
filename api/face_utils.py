import numpy as np
from database.models import Member
from database.db import engine, Session
from sqlalchemy.orm import sessionmaker, joinedload

SIMILARITY_THRESHOLD = 0.70
people_embeddings = []
people_ids = []
people_roles = []

SessionLocal = sessionmaker(bind=engine)

def load_embeddings():
    global people_embeddings, people_ids, people_roles
    session = SessionLocal()
    people_embeddings.clear()
    people_ids.clear()
    people_roles.clear()
    try:
        people = session.query(Member).all()
        for p in people:
            emb = np.frombuffer(p.embedding, dtype=np.float32)
            if emb.ndim != 1 or emb.size == 0:
                continue
            people_embeddings.append(emb)
            people_ids.append(p.id)
            people_roles.append(p.role.name if p.role else "user")
    finally:
        session.close()

def recognize_face(embedding):
    if not people_embeddings:
        return None

    embedding = np.asarray(embedding, dtype=np.float32)
    emb_norm = np.linalg.norm(embedding)
    if emb_norm == 0:
        return None

    best_sim = -1.0
    best_idx = -1

    for i, e in enumerate(people_embeddings):
        if e.shape != embedding.shape:
            continue
        e_norm = np.linalg.norm(e)
        if e_norm == 0:
            continue
        sim = np.dot(embedding, e) / (emb_norm * e_norm)
        if sim > best_sim:
            best_sim = sim
            best_idx = i

    if best_idx != -1 and best_sim >= SIMILARITY_THRESHOLD:
        session = Session()
        try:
            person = session.query(Member)\
                            .options(joinedload(Member.role))\
                            .filter(Member.id == people_ids[best_idx])\
                            .first()
            return person
        finally:
            session.close()

    return None
import numpy as np
from database.db import get_all_people, get_person_by_id

SIMILARITY_THRESHOLD = 0.75

people_embeddings = []
people_ids = []
people_is_admin = []

def load_embeddings():
    global people_embeddings, people_ids, people_is_admin

    people = get_all_people()

    people_embeddings.clear()
    people_ids.clear()
    people_is_admin.clear()

    for p in people:
        emb = np.frombuffer(p.embedding, dtype=np.float32)

        if emb.ndim != 1 or emb.size == 0:
            continue

        people_embeddings.append(emb)
        people_ids.append(p.id)
        people_is_admin.append(p.is_admin)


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
        return get_person_by_id(people_ids[best_idx])

    return None

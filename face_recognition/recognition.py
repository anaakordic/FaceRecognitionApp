import numpy as np
from scipy.spatial.distance import cosine
from database.db import get_all_people

THRESHOLD = 0.6 

def recognize_face(embedding, threshold=THRESHOLD):
    
    people = get_all_people()
    if not people:
        return None

    best_match = None
    best_distance = float("inf")

    for person in people:
        stored_embedding = np.frombuffer(person.embedding, dtype=np.float32)
        dist = cosine(embedding, stored_embedding)
        if dist < best_distance:
            best_distance = dist
            best_match = person

    if best_distance < threshold:
        return best_match

    return None

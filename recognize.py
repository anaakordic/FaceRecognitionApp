import cv2
import numpy as np
from face_recognition.detector import detect_faces
from face_recognition.embedding import get_embedding
from database.manager import get_all_persons
from scipy.spatial.distance import cosine

THRESHOLD = 0.6  # Prag za cosine similarity

def find_closest(embedding, persons):
    min_dist = float('inf')
    name_match = None

    for _, name, emb in persons:
        dist = cosine(embedding, emb)
        if dist < min_dist:
            min_dist = dist
            name_match = name

    if min_dist < THRESHOLD:
        return name_match
    else:
        return "Nepoznata osoba"


def main():
    cap = cv2.VideoCapture(0)
    print("Pokrećem kameru za prepoznavanje...")

    persons = get_all_persons()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Ne mogu pročitati kameru!")
            break

        faces = detect_faces(frame)

        for box in faces:
            x1, y1, x2, y2 = map(int, box)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

            face_emb = get_embedding(frame)
            if face_emb is not None:
                name = find_closest(face_emb, persons)
                cv2.putText(frame, name, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        cv2.imshow("Prepoznavanje osobe - pritisni Q za izlaz", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
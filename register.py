import cv2
from face_recognition.detector import detect_faces
from face_recognition.embedding import get_embedding
from database.manager import add_person, create_tables

def main():
    create_tables()

    cap = cv2.VideoCapture(0)
    print("Pokušavam pokrenuti kameru...")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Ne mogu pročitati kameru!")
            break

        faces = detect_faces(frame)

        # iscrtavanje lica
        for box in faces:
            x1, y1, x2, y2 = map(int, box)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

        cv2.imshow("Registracija osobe - pritisni SPACE da snimiš", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord(' '):  # space = registracija
            if len(faces) != 1:
                print("Mora biti točno jedno lice u kadru!")
                continue

            # napravi embedding
            embedding = get_embedding(frame)
            if embedding is None:
                print("Nije moguće generirati embedding!")
                continue

            name = input("Unesi ime osobe: ")
            add_person(name, embedding)
            print("Osoba uspješno spremljena!")
            break

        elif key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

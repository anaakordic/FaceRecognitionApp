from camera.capture import capture_frame
from face_recognition.detector import detect_faces
from face_recognition.embedding import get_embedding

frame = capture_frame()
boxes = detect_faces(frame)
embedding = get_embedding(frame)

print("Detektirana lica:", boxes)
print("Embedding shape:", embedding.shape if embedding is not None else None)

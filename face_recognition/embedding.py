from facenet_pytorch import InceptionResnetV1, MTCNN
import torch
import cv2
import numpy as np

device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
mtcnn = MTCNN(keep_all=False, device=device)
model = InceptionResnetV1(pretrained='vggface2').eval().to(device)

def get_embedding(frame):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face = mtcnn(rgb)
    if face is None:
        return None
    embedding = model(face.unsqueeze(0).to(device)).detach().cpu().numpy()
    return embedding.flatten().astype(np.float16)  # float16 radi manje memorije

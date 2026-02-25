from flask import Flask, request, jsonify
from flask_cors import CORS
import mediapipe as mp
import cv2
import numpy as np
import os
import joblib
import torch
import torchvision.models as models
import torchvision.transforms as transforms

from ai.features import extract_features


app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "face_shape_model.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "scaler.pkl")

model = joblib.load(MODEL_PATH)
scaler = joblib.load(SCALER_PATH)


# ================= CNN =================

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

resnet = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
resnet.fc = torch.nn.Identity()
resnet = resnet.to(DEVICE)
resnet.eval()

transform = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize((224, 224)),
    transforms.ToTensor()
])


# ================= Mediapipe =================

mp_face_mesh = mp.solutions.face_mesh

face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=True,
    max_num_faces=1,
    refine_landmarks=True
)


# ================= ROUTE =================

@app.route("/analyze", methods=["POST"])
def analyze_face():

    if "file" not in request.files:
        return jsonify({"error": "Нет файла"})

    file = request.files["file"]

    file_bytes = np.frombuffer(file.read(), np.uint8)
    image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    if image is None:
        return jsonify({"error": "Ошибка чтения изображения"})

    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb)

    if not results.multi_face_landmarks:
        return jsonify({"error": "Лицо не найдено"})

    landmarks = results.multi_face_landmarks[0].landmark

    # ===== CNN признаки =====
    h, w, _ = image.shape
    xs = np.array([lm.x * w for lm in landmarks])
    ys = np.array([lm.y * h for lm in landmarks])

    pad = 0.10  # 10% от размеров лица
    x_min, x_max = xs.min(), xs.max()
    y_min, y_max = ys.min(), ys.max()

    dx = (x_max - x_min) * pad
    dy = (y_max - y_min) * pad

    x_min = int(max(0, x_min - dx))
    x_max = int(min(w, x_max + dx))
    y_min = int(max(0, y_min - dy))
    y_max = int(min(h, y_max + dy))
    

    if x_max <= x_min or y_max <= y_min:
       return jsonify({"error": "Некорректный crop лица"})

    face_crop = image[y_min:y_max, x_min:x_max]

    rgb_crop = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)
    tensor = transform(rgb_crop).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        cnn_features = resnet(tensor).cpu().numpy()[0]

    # ===== Геометрия =====
    geo_features = extract_features(image, landmarks)

    if geo_features is None:
        return jsonify({"error": "Ошибка извлечения геометрии"})

    # ===== Объединяем =====
    features = np.concatenate([cnn_features, geo_features])

    print("FEATURE LENGTH:", len(features))

    # ===== Предсказание =====
    features = scaler.transform([features])
    prediction = model.predict(features)[0]

    return jsonify({"face_shape": prediction})


if __name__ == "__main__":
    app.run(debug=True)

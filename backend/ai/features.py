import numpy as np
import cv2


# =========================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# =========================

def distance(p1, p2):
    return np.linalg.norm(p1 - p2)


def rotate_points(points, center, angle):

    rot = np.array([
        [np.cos(angle), -np.sin(angle)],
        [np.sin(angle),  np.cos(angle)]
    ])

    return (points - center) @ rot.T + center


# =========================
# ОСНОВНАЯ ФУНКЦИЯ
# =========================

def extract_features(image, landmarks):
    h, w, _ = image.shape
    lm = landmarks

    def pt(i):
        return np.array([lm[i].x * w, lm[i].y * h])

    # =========================
    # ВЫРАВНИВАНИЕ ЛИЦА (pose normalization)
    # =========================

    left_eye = pt(33)
    right_eye = pt(263)

    center = (left_eye + right_eye) / 2
    angle = np.arctan2(
        right_eye[1] - left_eye[1],
        right_eye[0] - left_eye[0]
    )

    # берем ключевые точки контура лица
    contour_ids = [
        10, 338, 297, 332, 284, 251,
        389, 356, 454, 323, 361, 288,
        397, 365, 379, 378, 400, 377,
        152, 148, 176, 149, 150, 136,
        172, 58, 132, 93, 234, 127
    ]

    contour = np.array([pt(i) for i in contour_ids])

    contour = rotate_points(contour, center, -angle)

    # =========================
    # МАСШТАБ НОРМАЛИЗАЦИЯ
    # =========================

    face_height = distance(pt(10), pt(152))
    if face_height < 1e-6:
       return None

    contour = contour / face_height

    # =========================
    # PCA формы лица
    # =========================

    mean = np.mean(contour, axis=0)
    centered = contour - mean

    cov = np.cov(centered.T)
    eigvals, eigvecs = np.linalg.eig(cov)

    eigvals = np.sort(eigvals)[::-1]

    # =========================
    # КРИВИЗНА КОНТУРА
    # =========================

    curvature = []

    for i in range(1, len(contour) - 1):

        p_prev = contour[i - 1]
        p = contour[i]
        p_next = contour[i + 1]

        v1 = p_prev - p
        v2 = p_next - p

        angle = np.arccos(
            np.clip(
                np.dot(v1, v2) /
                (np.linalg.norm(v1) * np.linalg.norm(v2)),
                -1, 1
            )
        )

        curvature.append(angle)

    curvature = np.array(curvature)

    # =========================
    # ШИРИНЫ ЛИЦА
    # =========================

    def width(i1, i2):
        return distance(pt(i1), pt(i2)) / face_height

    forehead_width = width(127, 356)
    cheek_width = width(234, 454)
    jaw_width = width(172, 397)

    # =========================
    # ВЕРТИКАЛЬНЫЕ ПРОПОРЦИИ
    # =========================

    upper = distance(pt(10), pt(6)) / face_height
    mid = distance(pt(6), pt(197)) / face_height
    lower = distance(pt(197), pt(152)) / face_height

    # =========================
    # УГОЛ ЧЕЛЮСТИ
    # =========================

    chin = pt(152)
    left_jaw = pt(172)
    right_jaw = pt(397)

    v1 = left_jaw - chin
    v2 = right_jaw - chin

    jaw_angle = np.arccos(
        np.clip(
            np.dot(v1, v2) /
            (np.linalg.norm(v1) * np.linalg.norm(v2)),
            -1, 1
        )
    )

    # =========================
    # ФИНАЛЬНЫЕ ПРИЗНАКИ
    # =========================

    features = []

    features.extend(eigvals[:2])  # PCA форма
    features.extend([
        np.mean(curvature),
        np.std(curvature)
    ])

    features.extend([
        forehead_width,
        cheek_width,
        jaw_width,
        upper,
        mid,
        lower,
        jaw_angle
    ])

    return np.array(features)

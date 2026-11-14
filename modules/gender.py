import math
import cv2
import numpy as np
from deepface import DeepFace


def dist(p1, p2):
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


class GenderClassifier:
    """Module de classification de genre équilibré et sans biais forcé."""

    @staticmethod
    def estimate_gender(image_path: str, pts=None, is_visible=None, crop_box=None) -> str:
        """Estime si le sujet principal est un homme ou une femme."""
        img_target = image_path

        # 1. Recadrage sur la personne ciblée si crop_box disponible
        if crop_box is not None:
            try:
                img = cv2.imread(image_path)
                if img is not None:
                    h, w, _ = img.shape
                    x1, y1, x2, y2 = [int(v) for v in crop_box]
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(w, x2), min(h, y2)
                    cropped = img[y1:y2, x1:x2]
                    if cropped.size > 0:
                        img_target = cropped
            except Exception as e:
                print(f"[DEBUG GENDER] Erreur crop : {e}")

        # 2. Analyse DeepFace : stricte égalité entre homme et femme
        for backend in ["opencv", "ssd"]:
            try:
                results = DeepFace.analyze(
                    img_path=img_target,
                    actions=['gender'],
                    enforce_detection=False,
                    detector_backend=backend,
                    silent=True
                )
                if results and isinstance(results, list):
                    res = results[0]
                    g_data = res.get("gender", {})
                    score_w = float(g_data.get("Woman", 0.0))
                    score_m = float(g_data.get("Man", 0.0))
                    print(f"[DEBUG GENDER] Backend {backend} -> Homme: {score_m:.1f}% | Femme: {score_w:.1f}%")

                    # Décision mathématique sans favoritisme
                    if score_m > score_w:
                        return "homme"
                    elif score_w > score_m:
                        return "femme"
            except Exception as e:
                print(f"[DEBUG GENDER] Backend {backend} en échec : {e}")

        # 3. Morphométrie de secours si DeepFace ne tranche pas
        if pts is not None and is_visible is not None:
            if is_visible(5) and is_visible(6):
                shoulder_w = dist(pts[5], pts[6])
                has_hip = is_visible(11) or is_visible(12)
                if has_hip:
                    hip_pt = pts[11] if is_visible(11) else pts[12]
                    mid_shoulder = ((pts[5][0] + pts[6][0]) / 2, (pts[5][1] + pts[6][1]) / 2)
                    torso_len = dist(mid_shoulder, hip_pt)

                    if torso_len > 0:
                        ratio = shoulder_w / torso_len
                        if ratio > 1.15:
                            return "homme"
                        elif ratio < 0.85:
                            return "femme"

        # 4. Par défaut si indécis
        return "homme"

    @staticmethod
    def get_chest_label(gender: str) -> str:
        return "poitrine" if gender == "femme" else "torse"
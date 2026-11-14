from collections import Counter
import math
from modules.gender import GenderClassifier
from ultralytics import YOLO

TRANSLATIONS = {
    "person": "personne",
    "bicycle": "vélo",
    "car": "voiture",
    "motorcycle": "moto",
    "airplane": "avion",
    "bus": "bus",
    "cat": "chat",
    "dog": "chien",
    "chair": "chaise",
    "couch": "canapé",
    "laptop": "ordinateur portable",
    "cell phone": "téléphone portable",
    "book": "livre",
    "bottle": "bouteille",
}


def dist(p1, p2):
    """Distance euclidienne entre deux points (x, y)."""
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


class Vision_Image:

    def __init__(self):
        self.det_model = YOLO("yolov8n.pt")
        self.pose_model = YOLO("yolov8n-pose.pt")

    def _analyze_torso(self, pts, is_visible, torso_len, gender: str) -> list:
        """Analyse neutre des proportions du buste."""
        traits = []

        if not (is_visible(5) and is_visible(6) and is_visible(11) and is_visible(12)):
            return traits

        shoulder_w = dist(pts[5], pts[6])
        hip_w = dist(pts[11], pts[12])

        if hip_w > 0:
            ratio_v = shoulder_w / hip_w
            if ratio_v > 1.35:
                traits.append("une carrure large" if gender != "femme" else "une silhouette élancée")
            elif ratio_v < 1.05:
                traits.append("une carrure fine et régulière")
            else:
                traits.append("des proportions équilibrées")

        if shoulder_w > 0:
            elongation = torso_len / shoulder_w
            if elongation > 1.40:
                traits.append("un buste élancé")
            elif elongation < 1.05:
                traits.append("un buste compact")

            if shoulder_w / torso_len < 0.55:
                traits.append("une posture orientée de trois-quarts ou de profil")

        return traits

    def _analyze_body_proportions(self, keypoints, image_path: str, box=None) -> str:
        pts = keypoints.xy[0].tolist()
        confs = keypoints.conf[0].tolist() if keypoints.conf is not None else [1.0] * len(pts)

        def is_visible(idx):
            return idx < len(confs) and confs[idx] > 0.35 and pts[idx] != [0.0, 0.0]

        descriptions = []

        gender = GenderClassifier.estimate_gender(image_path, pts, is_visible, crop_box=box)
        if gender == "femme":
            descriptions.append("silhouette féminine identifiée")
        else:
            descriptions.append("silhouette masculine identifiée")

        if not (is_visible(5) and is_visible(6)):
            return f"Analyse posturale : {descriptions[0]}, cadrage rapproché."

        mid_shoulder = ((pts[5][0] + pts[6][0]) / 2, (pts[5][1] + pts[6][1]) / 2)
        hip_pt = None
        if is_visible(11) and is_visible(12):
            hip_pt = ((pts[11][0] + pts[12][0]) / 2, (pts[11][1] + pts[12][1]) / 2)
        elif is_visible(11):
            hip_pt = pts[11]
        elif is_visible(12):
            hip_pt = pts[12]

        if not hip_pt:
            return f"Analyse posturale : {descriptions[0]}, cadrage en buste haut."

        torso_len = dist(mid_shoulder, hip_pt)
        if torso_len < 15:
            return "Une personne est détectée en arrière-plan."

        descriptions.extend(self._analyze_torso(pts, is_visible, torso_len, gender))

        # Bras
        bras_mesures = []
        if is_visible(5) and is_visible(7) and is_visible(9):
            bras_mesures.append(dist(pts[5], pts[7]) + dist(pts[7], pts[9]))
        if is_visible(6) and is_visible(8) and is_visible(10):
            bras_mesures.append(dist(pts[6], pts[8]) + dist(pts[8], pts[10]))
        if bras_mesures:
            avg_arm = sum(bras_mesures) / len(bras_mesures)
            ratio_arm = avg_arm / torso_len
            if ratio_arm > 1.25:
                descriptions.append("des bras étendus")
            elif ratio_arm < 0.95:
                descriptions.append("des bras repliés")

        # Jambes
        jambes_mesures = []
        if is_visible(11) and is_visible(13) and is_visible(15):
            jambes_mesures.append(dist(pts[11], pts[13]) + dist(pts[13], pts[15]))
        if is_visible(12) and is_visible(14) and is_visible(16):
            jambes_mesures.append(dist(pts[12], pts[14]) + dist(pts[14], pts[16]))
        if jambes_mesures:
            avg_leg = sum(jambes_mesures) / len(jambes_mesures)
            ratio_leg = avg_leg / torso_len
            if ratio_leg > 1.80:
                descriptions.append("une posture debout élancée")
            elif ratio_leg < 1.30:
                descriptions.append("une posture assise ou fléchie")

        return "Analyse posturale : " + ", ".join(descriptions) + "."

    def analyze_image(self, image_path: str) -> str:
        try:
            det_res = self.det_model(image_path, verbose=False)
            detected_items = []
            has_person = False

            for r in det_res:
                for c in r.boxes.cls:
                    name = self.det_model.names[int(c)]
                    if name == "person":
                        has_person = True
                    label = TRANSLATIONS.get(name, name)
                    detected_items.append(label)

            counts = Counter(detected_items)
            details = [
                f"{n} {item}s" if n > 1 else f"1 {item}"
                for item, n in counts.items()
            ]
            obj_str = (
                "Éléments identifiés : " + ", ".join(details)
                if details
                else "Aucun objet usuel identifié."
            )

            body_details = ""
            if has_person:
                pose_res = self.pose_model(image_path, verbose=False)
                best_person = None
                max_area = 0
                best_box = None

                for r in pose_res:
                    if r.boxes is not None and len(r.boxes) > 0 and r.keypoints is not None:
                        for idx, box in enumerate(r.boxes.xyxy):
                            w = box[2] - box[0]
                            h = box[3] - box[1]
                            area = float(w * h)
                            if area > max_area and idx < len(r.keypoints):
                                max_area = area
                                best_person = r.keypoints[idx]
                                best_box = box.tolist()

                if best_person is not None:
                    body_details = self._analyze_body_proportions(
                        best_person, image_path, best_box
                    )

            if body_details:
                return f"{obj_str}\n\n{body_details}"
            return obj_str

        except Exception as e:
            return f"Erreur lors de l'analyse : {e}"
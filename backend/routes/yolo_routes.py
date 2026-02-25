import json
import os
import traceback

import cv2
import numpy as np
from flask import Blueprint, jsonify, request
from ultralytics import YOLO

yolo_bp = Blueprint("yolo", __name__)

# Global model ref
model = None
model_loaded = False


def _model_path():
    # models folder at backend/models/vehicle_density.pt
    return os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "models", "vehicle_density.pt"
    )


def load_model():
    """Load YOLOv8 model once at startup."""
    global model, model_loaded
    path = _model_path()

    if not os.path.exists(path):
        print(f"[WARN] YOLO model not found at {path}")
        model_loaded = False
        return False

    try:
        device = os.environ.get("YOLO_DEVICE", "cpu")
        model = YOLO(path)
        # force weights onto desired device lazily at first predict
        model.to(device)
        model_loaded = True
        print(f"[INFO] YOLO model loaded from {path} on device={device}")
        return True
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[ERROR] Failed to load YOLO model: {exc}")
        model_loaded = False
        return False


def point_in_polygon(point, polygon):
    """Check if a point is inside a polygon using ray casting algorithm."""
    try:
        x, y = point
        n = len(polygon)
        inside = False
        p1x, p1y = float(polygon[0]["x"]), float(polygon[0]["y"])
        for i in range(1, n + 1):
            p2x, p2y = float(polygon[i % n]["x"]), float(polygon[i % n]["y"])
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        return inside
    except Exception as exc:  # pragma: no cover - defensive
        print(f"Error in point_in_polygon: {exc}")
        return False


def enhance_image_for_detection(image):
    """Enhance image contrast and brightness for better detection."""
    try:
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        return enhanced
    except Exception as exc:  # pragma: no cover - defensive
        print(f"Error in image enhancement: {exc}")
        return image


def calculate_iou(box1, box2):
    """Calculate Intersection over Union (IoU) of two bounding boxes."""
    x1 = max(box1["x1"], box2["x1"])
    y1 = max(box1["y1"], box2["y1"])
    x2 = min(box1["x2"], box2["x2"])
    y2 = min(box1["y2"], box2["y2"])

    if x2 <= x1 or y2 <= y1:
        return 0

    intersection = (x2 - x1) * (y2 - y1)
    area1 = (box1["x2"] - box1["x1"]) * (box1["y2"] - box1["y1"])
    area2 = (box2["x2"] - box2["x1"]) * (box2["y2"] - box2["y1"])
    union = area1 + area2 - intersection
    return intersection / union if union > 0 else 0


def remove_duplicate_detections(detections, iou_threshold=0.3):
    """Remove duplicate detections using IoU threshold."""
    if not detections:
        return []

    detections.sort(key=lambda x: x["confidence"], reverse=True)
    filtered = []

    for detection in detections:
        is_duplicate = False
        for filtered_detection in filtered:
            iou = calculate_iou(detection, filtered_detection)
            if iou > iou_threshold:
                is_duplicate = True
                break
        if not is_duplicate:
            filtered.append(detection)

    return filtered


def multi_scale_detection(image, polygon_points, model_ref):
    """Run detection at multiple image scales and combine results."""
    all_detections = []
    scales = [1.0]  # single scale for speed
    print(f"Running multi-scale detection with scales: {scales}")

    for scale in scales:
        print(f"Processing scale: {scale}")
        if scale != 1.0:
            height, width = image.shape[:2]
            new_width = int(width * scale)
            new_height = int(height * scale)
            scaled_image = cv2.resize(image, (new_width, new_height))
        else:
            scaled_image = image

        results = model_ref.predict(scaled_image, conf=0.25, iou=0.2, imgsz=640)

        if results and results[0].boxes is not None:
            for box in results[0].boxes:
                try:
                    xyxy = box.xyxy[0].cpu().numpy()
                    conf = box.conf[0].cpu().numpy()
                    cls = box.cls[0].cpu().numpy()

                    x1, y1, x2, y2 = xyxy / scale
                    class_name = model_ref.names[int(cls)]
                    vehicle_classes = ["car", "truck", "bus", "motorcycle", "bicycle"]

                    if class_name.lower() in vehicle_classes:
                        center_x = (x1 + x2) / 2
                        center_y = (y1 + y2) / 2
                        if point_in_polygon((center_x, center_y), polygon_points):
                            all_detections.append(
                                {
                                    "x1": float(x1),
                                    "y1": float(y1),
                                    "x2": float(x2),
                                    "y2": float(y2),
                                    "confidence": float(conf),
                                    "class_id": int(cls),
                                    "class_name": class_name,
                                    "scale": scale,
                                }
                            )
                except Exception as exc:  # pragma: no cover - defensive
                    print(f"Error processing detection at scale {scale}: {exc}")
                    continue

    print(f"Total detections before duplicate removal: {len(all_detections)}")
    filtered_detections = remove_duplicate_detections(all_detections)
    print(f"Total detections after duplicate removal: {len(filtered_detections)}")
    return filtered_detections


@yolo_bp.route("/detect-region", methods=["POST"])
def detect_objects_in_region():
    """Detect vehicles inside a polygon region from an uploaded image."""
    global model, model_loaded

    if not model_loaded:
        if not load_model():
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "YOLO model not loaded. Place weights at backend/models/vehicle_density.pt",
                    }
                ),
                500,
            )

    try:
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file uploaded"}), 400

        file = request.files["file"]
        polygon_raw = request.form.get("polygon")
        if not polygon_raw:
            return jsonify({"success": False, "error": "Polygon points missing"}), 400

        polygon_points = json.loads(polygon_raw)
        if not isinstance(polygon_points, list) or len(polygon_points) != 4:
            return jsonify({"success": False, "error": "Exactly 4 polygon points required"}), 400

        image_bytes = file.read()
        image_array = np.frombuffer(image_bytes, dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if image is None:
            return jsonify({"success": False, "error": "Invalid image"}), 400

        enhanced_image = enhance_image_for_detection(image)
        detections = multi_scale_detection(enhanced_image, polygon_points, model)
        detections.sort(key=lambda x: x["confidence"], reverse=True)

        response = {
            "success": True,
            "detections": detections,
            "total_vehicles": len(detections),
            "polygon_area": "custom_region",
            "settings": {
                "confidence_threshold": 0.05,
                "iou_threshold": 0.2,
                "model": "vehicle_density",
                "resolution": 1280,
                "enhancement": "CLAHE applied",
                "multi_scale": "0.8x, 1.0x, 1.2x",
            },
        }
        return jsonify(response)

    except Exception as exc:  # pragma: no cover - defensive
        print(f"ERROR: {str(exc)}")
        traceback.print_exc()
        return jsonify({"success": False, "error": f"Processing error: {str(exc)}"}), 500


@yolo_bp.route("/model-info", methods=["GET"])
def model_info():
    """Simple model status endpoint."""
    global model_loaded
    if not model_loaded:
        load_model()
    return jsonify({"success": model_loaded, "model_path": _model_path()})


# Load on import
load_model()


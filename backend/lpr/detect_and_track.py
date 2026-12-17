"""
Vehicle + license-plate detection and OCR on a video.
Outputs:
  - test.csv with detections and recognized plate text

Usage (from backend/):
  python lpr/detect_and_track.py --video sample.mp4
"""
import argparse
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO
import easyocr

try:
    from sort import Sort  # provided by sort-tracker
except ImportError as exc:
    raise ImportError("Missing dependency 'sort-tracker'. Install with: pip install sort-tracker") from exc


def parse_args():
    parser = argparse.ArgumentParser(description="Detect vehicles and plates, export test.csv")
    parser.add_argument("--video", type=str, required=True, help="Path to input video")
    parser.add_argument(
        "--vehicle-model",
        type=str,
        default=str(Path(__file__).resolve().parents[1] / "models" / "yolov8n.pt"),
        help="Path to YOLO vehicle model",
    )
    parser.add_argument(
        "--plate-model",
        type=str,
        default=str(Path(__file__).resolve().parents[1] / "models" / "license_plate_detector.pt"),
        help="Path to YOLO license plate model",
    )
    parser.add_argument("--frame-skip", type=int, default=2, help="Process every Nth frame (2=good balance for fast vehicles)")
    parser.add_argument("--min-plate-confidence", type=float, default=0.25, help="Min conf to OCR plate (lowered for better detection)")
    parser.add_argument("--detection-size", type=int, default=960, help="Image size for detection (960=balanced speed/accuracy)")
    parser.add_argument("--output-csv", type=str, default="test.csv", help="Output CSV path")
    parser.add_argument("--progress-file", type=str, default="", help="Optional JSON file to report progress to")
    return parser.parse_args()


# OCR helpers: Indian (KA01AB1234, BH series) and UK plate formats, see plate_format.py.
# normalize_plate() also strips punctuation, so stray commas (e.g. "F4,4CQ") can no
# longer break the hand-written CSV below.
from plate_format import normalize_plate
from progress import write_progress


def read_license_plate(reader, license_plate_crop):
    detections = reader.readtext(license_plate_crop)
    # Single lines first, as before
    for _, text, score in detections:
        plate, _region = normalize_plate(text)
        if plate:
            return plate, score
    # Two-line plates (common on Indian bikes/autos): join lines top-to-bottom
    if len(detections) > 1:
        ordered = sorted(detections, key=lambda d: (min(p[1] for p in d[0]), min(p[0] for p in d[0])))
        plate, _region = normalize_plate("".join(text for _, text, _ in ordered))
        if plate:
            return plate, float(np.mean([score for _, _, score in ordered]))
    return None, None


def get_car(license_plate, vehicle_track_ids):
    x1, y1, x2, y2, score, class_id = license_plate
    for j in range(len(vehicle_track_ids)):
        xcar1, ycar1, xcar2, ycar2, car_id = vehicle_track_ids[j]
        if x1 > xcar1 and y1 > ycar1 and x2 < xcar2 and y2 < ycar2:
            return vehicle_track_ids[j]
    return -1, -1, -1, -1, -1


def write_csv(results, output_path: str):
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(
            "frame_nmr,car_id,car_bbox,license_plate_bbox,license_plate_bbox_score,license_number,license_number_score\n"
        )
        for frame_nmr in results.keys():
            for car_id in results[frame_nmr].keys():
                if (
                    "car" in results[frame_nmr][car_id]
                    and "license_plate" in results[frame_nmr][car_id]
                    and "text" in results[frame_nmr][car_id]["license_plate"]
                ):
                    f.write(
                        "{},{},[{} {} {} {}],[{} {} {} {}],{},{},{}\n".format(
                            frame_nmr,
                            car_id,
                            *results[frame_nmr][car_id]["car"]["bbox"],
                            *results[frame_nmr][car_id]["license_plate"]["bbox"],
                            results[frame_nmr][car_id]["license_plate"]["bbox_score"],
                            results[frame_nmr][car_id]["license_plate"]["text"],
                            results[frame_nmr][car_id]["license_plate"]["text_score"],
                        )
                    )


def main():
    args = parse_args()
    video_path = Path(args.video)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Models
    print(f"[INFO] Loading vehicle model: {args.vehicle_model}")
    coco_model = YOLO(args.vehicle_model)
    print(f"[INFO] ✓ Vehicle model loaded")
    
    print(f"[INFO] Loading license plate model: {args.plate_model}")
    license_plate_detector = YOLO(args.plate_model)
    print(f"[INFO] ✓ License plate model loaded")

    print(f"[INFO] Initializing EasyOCR reader...")
    reader = easyocr.Reader(["en"], gpu=torch.cuda.is_available())
    print(f"[INFO] ✓ EasyOCR ready")

    vehicles = [2, 3, 5, 7]  # car, motorcycle, bus, truck
    results = {}
    try:
        from sort.sort import Sort  # external dependency; must be installed/available
    except ImportError as exc:
        raise ImportError("Missing dependency 'sort'. Please add the SORT tracker to backend/lpr/sort or pip install a compatible package.") from exc
    # Improved tracking for fast-moving vehicles: higher max_age, lower IOU threshold
    mot_tracker = Sort(max_age=10, iou_threshold=0.2)  # More lenient matching for fast cars

    cap = cv2.VideoCapture(str(video_path))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"Video: {video_path} | {width}x{height} | {total_frames} frames | {fps} fps")

    start_time = time.time()
    frame_nmr = -1
    processed_count = 0
    plates_detected = 0

    while True:
        frame_nmr += 1
        ret, frame = cap.read()
        if not ret:
            break

        if frame_nmr % args.frame_skip != 0:
            continue

        processed_count += 1
        if processed_count % 10 == 0:
            write_progress(
                args.progress_file, "detect",
                (frame_nmr / total_frames) * 100 if total_frames else 0,
                plates=plates_detected,
            )
        if processed_count % 20 == 0:
            elapsed = time.time() - start_time
            progress = (frame_nmr / total_frames) * 100 if total_frames else 0
            fps_processing = processed_count / elapsed if elapsed > 0 else 0
            remaining_frames = (total_frames - frame_nmr) / args.frame_skip if total_frames else 0
            eta_seconds = remaining_frames / fps_processing if fps_processing > 0 else 0
            print(
                f"Frame {frame_nmr}/{total_frames} ({progress:4.1f}%) | "
                f"Processed {processed_count} | {fps_processing:4.1f} fps | "
                f"Plates {plates_detected} | ETA {eta_seconds:5.1f}s"
            )

        results[frame_nmr] = {}

        # Vehicle detection with higher resolution for better accuracy
        detections = coco_model(frame, imgsz=args.detection_size, verbose=False)[0]
        detections_ = []
        for detection in detections.boxes.data.tolist():
            x1, y1, x2, y2, score, class_id = detection
            if int(class_id) in vehicles:
                detections_.append([x1, y1, x2, y2, score])

        if len(detections_) > 0:
            track_ids = mot_tracker.update(np.asarray(detections_))
        else:
            track_ids = np.empty((0, 5))

        # License plate detection with higher resolution for better accuracy
        license_plates = license_plate_detector(frame, imgsz=args.detection_size, verbose=False)[0]
        plates_in_frame = len(license_plates.boxes.data.tolist()) if license_plates.boxes is not None else 0
        
        if processed_count == 1 or processed_count % 50 == 0:
            print(f"[DEBUG] Frame {frame_nmr}: {plates_in_frame} license plates detected, {len(track_ids)} vehicles tracked")
        
        for license_plate in license_plates.boxes.data.tolist():
            x1, y1, x2, y2, score, class_id = license_plate
            if score < args.min_plate_confidence:
                if processed_count == 1 or processed_count % 50 == 0:
                    print(f"[DEBUG] Plate rejected: confidence {score:.3f} < {args.min_plate_confidence}")
                continue

            xcar1, ycar1, xcar2, ycar2, car_id = get_car(license_plate, track_ids)
            if car_id == -1:
                if processed_count == 1 or processed_count % 50 == 0:
                    print(f"[DEBUG] Plate at ({x1:.0f},{y1:.0f}) not assigned to any vehicle")
                continue

            license_plate_crop = frame[int(y1):int(y2), int(x1):int(x2), :]
            if license_plate_crop.shape[0] < 20 or license_plate_crop.shape[1] < 40:
                continue

            # Upscale license plate crop for better OCR (minimum 200px height)
            h, w = license_plate_crop.shape[:2]
            scale_factor = max(200.0 / h, 1.0)  # At least 200px height
            new_h = int(h * scale_factor)
            new_w = int(w * scale_factor)
            license_plate_crop = cv2.resize(license_plate_crop, (new_w, new_h), interpolation=cv2.INTER_CUBIC)

            license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
            # Apply CLAHE for better contrast
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            license_plate_crop_gray = clahe.apply(license_plate_crop_gray)
            _, license_plate_crop_thresh = cv2.threshold(
                license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV
            )

            license_plate_text, license_plate_text_score = read_license_plate(
                reader, license_plate_crop_thresh
            )

            if license_plate_text is not None:
                plates_detected += 1
                if processed_count == 1 or plates_detected <= 5:
                    print(f"[DEBUG] ✓ Plate detected: '{license_plate_text}' (conf: {license_plate_text_score:.2f}) for car {car_id} at frame {frame_nmr}")
                results[frame_nmr][car_id] = {
                    "car": {"bbox": [xcar1, ycar1, xcar2, ycar2]},
                    "license_plate": {
                        "bbox": [x1, y1, x2, y2],
                        "text": license_plate_text,
                        "bbox_score": score,
                        "text_score": license_plate_text_score,
                    },
                }
            else:
                if processed_count == 1 or processed_count % 50 == 0:
                    print(f"[DEBUG] OCR failed for plate at frame {frame_nmr}, car {car_id} (crop size: {license_plate_crop.shape})")

    cap.release()
    total_time = time.time() - start_time
    print(
        f"Done. Time: {total_time:.1f}s | Frames processed: {processed_count}/{total_frames} | "
        f"Speed: {processed_count/total_time:.2f} fps | Plates detected: {plates_detected}"
    )
    write_csv(results, args.output_csv)
    print(f"Wrote {args.output_csv}")


if __name__ == "__main__":
    main()


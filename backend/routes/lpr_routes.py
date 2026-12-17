import os
import re
import sys
import json
import time
import uuid
import subprocess
import threading
import traceback

import cv2
from flask import Blueprint, request, jsonify, send_file

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LPR_DIR = os.path.join(BACKEND_DIR, "lpr")
if LPR_DIR not in sys.path:
    sys.path.insert(0, LPR_DIR)
from plate_crops import save_plate_crop  # noqa: E402
from plate_format import format_display, normalize_plate  # noqa: E402
from progress import write_progress  # noqa: E402

lpr_bp = Blueprint("lpr", __name__)

JOBS_DIR = os.path.join(BACKEND_DIR, "lpr_jobs")
DEFAULT_VEHICLE_MODEL = os.path.join(BACKEND_DIR, "models", "yolov8n.pt")
DEFAULT_PLATE_MODEL = os.path.join(BACKEND_DIR, "models", "license_plate_detector.pt")
STATUS_FILE = "status.json"
PROGRESS_FILE = "progress.json"
JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")

# Share of the overall progress bar each pipeline stage covers (from measured timings:
# detection ~45%, drawing boxes ~25%, H.264 encoding ~25%).
STAGES = {
    "queued": (0, 0, "Starting"),
    "detect": (0, 45, "Detecting vehicles and reading plates"),
    "interpolate": (45, 47, "Filling gaps between detections"),
    "render": (47, 73, "Drawing boxes on the video"),
    "encode": (73, 100, "Converting video for the browser"),
}


def ensure_dirs(path: str):
    os.makedirs(path, exist_ok=True)


def job_dir_for(job_id: str):
    """Return the job folder for a valid job id, else None (blocks path tricks like '../')."""
    if not JOB_ID_RE.match(job_id or ""):
        return None
    return os.path.join(JOBS_DIR, job_id)


def write_status(job_dir: str, status: str, error: str | None = None, **extra):
    payload = {"status": status, **extra}
    if error:
        payload["error"] = error
    with open(os.path.join(job_dir, STATUS_FILE), "w", encoding="utf-8") as f:
        json.dump(payload, f)


def read_status(job_dir: str):
    status_path = os.path.join(job_dir, STATUS_FILE)
    if not os.path.exists(status_path):
        return {"status": "unknown"}
    with open(status_path, "r", encoding="utf-8") as f:
        return json.load(f)


def mark_interrupted_jobs():
    """
    Jobs run in a thread of this server process, so a restart (Ctrl+C, or the debug
    reloader after a code change) kills them. Mark any job still 'processing' at
    startup as failed so the page shows an error instead of waiting forever.
    """
    if not os.path.isdir(JOBS_DIR):
        return
    for name in os.listdir(JOBS_DIR):
        job_dir = job_dir_for(name)
        if not job_dir:
            continue
        try:
            if read_status(job_dir).get("status") == "processing":
                write_status(job_dir, "error", "Processing was interrupted because the backend restarted. "
                                               "Please upload the video again.")
        except (OSError, ValueError):
            continue


mark_interrupted_jobs()


def run_cmd(cmd: list, workdir: str):
    result = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
    return result


def process_job(job_dir: str, input_path: str, csv_path: str, csv_interp_path: str, output_path: str):
    progress_path = os.path.join(job_dir, PROGRESS_FILE)
    try:
        print(f"[LPR] Starting job {os.path.basename(job_dir)}")
        python_bin = sys.executable
        workdir = BACKEND_DIR

        # Step 1: detect & track
        print(f"[LPR] Step 1: Running detection & tracking...")
        write_progress(progress_path, "detect", 0)
        run_cmd(
            [
                python_bin,
                "lpr/detect_and_track.py",
                "--video",
                input_path,
                "--vehicle-model",
                DEFAULT_VEHICLE_MODEL,
                "--plate-model",
                DEFAULT_PLATE_MODEL,
                "--frame-skip",
                "2",  # Process every 2nd frame - balance between speed and accuracy
                "--min-plate-confidence",
                "0.25",  # Lowered for better detection
                "--detection-size",
                "960",  # Balanced resolution for speed and accuracy
                "--output-csv",
                csv_path,
                "--progress-file",
                progress_path,
            ],
            workdir,
        )

        # Step 2: interpolate
        print(f"[LPR] Step 2: Interpolating missing data...")
        write_progress(progress_path, "interpolate", 0)
        run_cmd(
            [
                python_bin,
                "lpr/add_missing_data.py",
                "--input",
                csv_path,
                "--output",
                csv_interp_path,
            ],
            workdir,
        )

        # Step 3: visualize
        print(f"[LPR] Step 3: Generating visualization...")
        write_progress(progress_path, "render", 0)
        # Don't capture output for visualize step so we can see ffmpeg logs
        result = subprocess.run(
            [
                python_bin,
                "lpr/visualize.py",
                "--video",
                input_path,
                "--csv",
                csv_interp_path,
                "--output",
                output_path,
                "--progress-file",
                progress_path,
            ],
            cwd=workdir,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Visualize step failed with code {result.returncode}")

        print(f"[LPR] Job {os.path.basename(job_dir)} completed successfully!")
        write_status(job_dir, "done")
    except Exception as exc:  # pragma: no cover - runtime safeguard
        error_msg = str(exc)
        print(f"[LPR] ERROR in job {os.path.basename(job_dir)}: {error_msg}")
        # Write the status first: this runs in a background thread with no app
        # context, so current_app.logger would raise and leave the job "processing".
        write_status(job_dir, "error", error_msg)
        traceback.print_exc()


def _last_ffmpeg_frame(path: str) -> int:
    """ffmpeg -progress appends blocks of key=value lines; return the latest frame=N."""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 4096))
            tail = f.read().decode("utf-8", "ignore")
        frames = re.findall(r"^frame=(\d+)", tail, re.MULTILINE)
        return int(frames[-1]) if frames else 0
    except OSError:
        return 0


def read_progress(job_dir: str, started: float | None):
    """Turn the scripts' progress.json into overall percent, stage label and time left."""
    try:
        with open(os.path.join(job_dir, PROGRESS_FILE), "r", encoding="utf-8") as f:
            prog = json.load(f)
    except (OSError, ValueError):
        prog = {"stage": "queued", "percent": 0}

    stage = prog.get("stage", "queued")
    stage_pct = float(prog.get("percent", 0))
    if stage == "encode" and prog.get("ffmpeg_progress") and prog.get("total_frames"):
        stage_pct = 100.0 * _last_ffmpeg_frame(prog["ffmpeg_progress"]) / max(1, int(prog["total_frames"]))
    stage_pct = max(0.0, min(stage_pct, 100.0))

    start, end, label = STAGES.get(stage, STAGES["queued"])
    overall = start + (end - start) * stage_pct / 100.0

    elapsed = time.time() - started if started else None
    eta = None
    if elapsed and overall >= 3:
        eta = elapsed * (100 - overall) / overall

    return {
        "stage": stage,
        "stage_label": label,
        "stage_percent": round(stage_pct, 1),
        "percent": round(overall, 1),
        "elapsed_seconds": round(elapsed) if elapsed else None,
        "eta_seconds": round(eta) if eta is not None else None,
        "plates_so_far": prog.get("plates"),
    }


@lpr_bp.route("/upload", methods=["POST"])
def upload_and_process():
    """
    Accept a video file, queue the LPR pipeline, return a job id and status URL.
    """
    if "video" not in request.files:
        return jsonify({"success": False, "error": "No video file provided"}), 400

    video_file = request.files["video"]
    if video_file.filename == "":
        return jsonify({"success": False, "error": "Empty filename"}), 400

    # Validate models
    if not os.path.exists(DEFAULT_VEHICLE_MODEL):
        return jsonify({"success": False, "error": "Vehicle model missing at models/yolov8n.pt"}), 500
    if not os.path.exists(DEFAULT_PLATE_MODEL):
        return jsonify({"success": False, "error": "License plate model missing at models/license_plate_detector.pt"}), 500

    job_id = uuid.uuid4().hex
    job_dir = job_dir_for(job_id)
    ensure_dirs(job_dir)

    # Paths
    input_path = os.path.join(job_dir, "input.mp4")
    csv_path = os.path.join(job_dir, "test.csv")
    csv_interp_path = os.path.join(job_dir, "test_interpolated.csv")
    output_path = os.path.join(job_dir, "result.mp4")

    # Save upload
    video_file.save(input_path)

    # initial status
    write_status(job_dir, "processing", started=time.time())

    # Run pipeline in a background thread
    t = threading.Thread(
        target=process_job, args=(job_dir, input_path, csv_path, csv_interp_path, output_path), daemon=True
    )
    t.start()

    return jsonify(
        {
            "success": True,
            "job_id": job_id,
            "status_url": f"/api/lpr/status/{job_id}",
            "video_url": f"/api/lpr/result/{job_id}",
        }
    )


@lpr_bp.route("/status/<job_id>", methods=["GET"])
def get_status(job_id):
    job_dir = job_dir_for(job_id)
    if not job_dir or not os.path.isdir(job_dir):
        return jsonify({"success": False, "status": "unknown", "error": "Job not found"}), 404
    status = read_status(job_dir)
    payload = {
        "success": True,
        "status": status.get("status", "unknown"),
        "error": status.get("error"),
        "video_url": f"/api/lpr/result/{job_id}",
    }
    if payload["status"] == "processing":
        payload["progress"] = read_progress(job_dir, status.get("started"))
    return jsonify(payload)


@lpr_bp.route("/result/<job_id>", methods=["GET"])
def get_result(job_id):
    job_dir = job_dir_for(job_id)
    output_path = os.path.join(job_dir, "result.mp4") if job_dir else ""
    if not job_dir or not os.path.exists(output_path):
        return jsonify({"success": False, "error": "Result not found"}), 404

    # Use send_file with proper headers for video streaming
    response = send_file(
        output_path,
        mimetype="video/mp4",
        as_attachment=False,
        conditional=True  # Enables range request support
    )

    # Ensure CORS headers are set
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Range')
    response.headers.add('Accept-Ranges', 'bytes')

    return response


# ---------------------------------------------------------------------------
# Detected plates table
# ---------------------------------------------------------------------------

def _parse_bbox(text: str):
    return [float(v) for v in text.strip().strip("[]").split()]


def _read_detections(csv_path: str):
    """
    Read the raw test.csv written by detect_and_track.py. Older jobs may contain
    plate text with commas (extra columns), so the plate text is everything
    between the 5th column and the last one.
    """
    rows = []
    with open(csv_path, "r", encoding="utf-8") as f:
        next(f, None)  # header
        for line in f:
            parts = line.rstrip("\n").split(",")
            if len(parts) < 7:
                continue
            try:
                rows.append({
                    "frame": int(float(parts[0])),
                    "car_id": int(float(parts[1])),
                    "plate_bbox": _parse_bbox(parts[3]),
                    "bbox_score": float(parts[4]),
                    "text": ",".join(parts[5:-1]),
                    "text_score": float(parts[-1]),
                })
            except ValueError:
                continue
    return rows


def _ensure_plate_crops(job_dir: str, best_by_car: dict):
    """
    Save a cropped image of each car's best plate reading (only the missing ones).
    New jobs already get these from visualize.py; this covers older jobs.
    """
    crops_dir = os.path.join(job_dir, "plates")
    missing = {cid: r for cid, r in best_by_car.items()
               if not os.path.exists(os.path.join(crops_dir, f"car_{cid}.jpg"))}
    if not missing:
        return
    cap = cv2.VideoCapture(os.path.join(job_dir, "input.mp4"))
    try:
        for cid, r in sorted(missing.items(), key=lambda kv: kv[1]["frame"]):
            cap.set(cv2.CAP_PROP_POS_FRAMES, r["frame"])
            ok, frame = cap.read()
            if ok:
                save_plate_crop(frame, r["plate_bbox"], os.path.join(crops_dir, f"car_{cid}.jpg"))
    finally:
        cap.release()


@lpr_bp.route("/plates/<job_id>", methods=["GET"])
def get_plates(job_id):
    """One row per tracked vehicle: its best plate reading, when it was seen, and a crop image."""
    job_dir = job_dir_for(job_id)
    csv_path = os.path.join(job_dir, "test.csv") if job_dir else ""
    if not job_dir or not os.path.exists(csv_path):
        return jsonify({"success": False, "error": "No detections for this job yet"}), 404

    rows = _read_detections(csv_path)
    cap = cv2.VideoCapture(os.path.join(job_dir, "input.mp4"))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    cap.release()

    by_car = {}
    for r in rows:
        by_car.setdefault(r["car_id"], []).append(r)

    best_by_car = {cid: max(readings, key=lambda r: r["text_score"]) for cid, readings in by_car.items()}
    _ensure_plate_crops(job_dir, best_by_car)

    plates = []
    for cid, readings in by_car.items():
        best = best_by_car[cid]
        plate, region = normalize_plate(best["text"])
        if not plate:
            plate, region = best["text"], ""
        frames = [r["frame"] for r in readings]
        plates.append({
            "car_id": cid,
            "plate": plate,
            "display": format_display(plate, region),
            "region": region,
            "ocr_confidence": round(best["text_score"], 3),
            "detection_confidence": round(best["bbox_score"], 3),
            "readings": len(readings),
            "first_seen": round(min(frames) / fps, 2),
            "last_seen": round(max(frames) / fps, 2),
            "image_url": f"/api/lpr/plate-image/{job_id}/{cid}",
        })
    plates.sort(key=lambda p: p["first_seen"])

    return jsonify({
        "success": True,
        "job_id": job_id,
        "fps": round(fps, 2),
        "duration_seconds": round(frame_count / fps, 2) if fps else None,
        "count": len(plates),
        "plates": plates,
    })


@lpr_bp.route("/plate-image/<job_id>/<int:car_id>", methods=["GET"])
def get_plate_image(job_id, car_id):
    job_dir = job_dir_for(job_id)
    path = os.path.join(job_dir, "plates", f"car_{car_id}.jpg") if job_dir else ""
    if not job_dir or not os.path.exists(path):
        return jsonify({"success": False, "error": "Image not found"}), 404
    return send_file(path, mimetype="image/jpeg", max_age=3600)

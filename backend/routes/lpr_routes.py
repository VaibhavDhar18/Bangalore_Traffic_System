import os
import uuid
import subprocess
import sys
import json
import threading
from flask import Blueprint, request, jsonify, send_file, current_app

lpr_bp = Blueprint("lpr", __name__)

JOBS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "lpr_jobs"))
DEFAULT_VEHICLE_MODEL = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "yolov8n.pt"))
DEFAULT_PLATE_MODEL = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "models", "license_plate_detector.pt"))
STATUS_FILE = "status.json"


def ensure_dirs(path: str):
    os.makedirs(path, exist_ok=True)


def write_status(job_dir: str, status: str, error: str | None = None):
    payload = {"status": status}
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


def run_cmd(cmd: list, workdir: str):
    result = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
    return result


def process_job(job_dir: str, input_path: str, csv_path: str, csv_interp_path: str, output_path: str):
    try:
        print(f"[LPR] Starting job {os.path.basename(job_dir)}")
        python_bin = sys.executable
        workdir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

        # Step 1: detect & track
        print(f"[LPR] Step 1: Running detection & tracking...")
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
            ],
            workdir,
        )

        # Step 2: interpolate
        print(f"[LPR] Step 2: Interpolating missing data...")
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
        current_app.logger.exception("LPR pipeline failed")
        write_status(job_dir, "error", error_msg)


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
    job_dir = os.path.abspath(os.path.join(JOBS_DIR, job_id))
    ensure_dirs(job_dir)

    # Paths
    input_path = os.path.join(job_dir, "input.mp4")
    csv_path = os.path.join(job_dir, "test.csv")
    csv_interp_path = os.path.join(job_dir, "test_interpolated.csv")
    output_path = os.path.join(job_dir, "result.mp4")

    # Save upload
    video_file.save(input_path)

    # initial status
    write_status(job_dir, "processing")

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
    job_dir = os.path.abspath(os.path.join(JOBS_DIR, job_id))
    status = read_status(job_dir)
    return jsonify({"success": True, "status": status.get("status", "unknown"), "error": status.get("error")})


@lpr_bp.route("/result/<job_id>", methods=["GET"])
def get_result(job_id):
    from flask import Response
    import mimetypes
    
    job_dir = os.path.abspath(os.path.join(JOBS_DIR, job_id))
    output_path = os.path.join(job_dir, "result.mp4")
    if not os.path.exists(output_path):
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

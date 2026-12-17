# 🚦 Bangalore Traffic Analysis

A web app that monitors live traffic on 10 major Bangalore roads, predicts how much congestion
public transport could relieve, and reads vehicle license plates from video with deep learning.

**Stack:** React 19 + Vite + Tailwind + Recharts (frontend) · Flask (backend) · TomTom Traffic API ·
BPR volume-delay model · YOLOv8 (Ultralytics) · EasyOCR · SORT tracking · PyTorch (CUDA optional) · SQLite

---

## Features

| Page | What it does |
|---|---|
| **Dashboard** | Live speed and congestion for 10 roads (TomTom), traffic incidents on a map, current vs free-flow speed chart, and **congestion by hour of day** built from readings the backend saves every 15 minutes. |
| **Prediction** | Estimates the % drop in peak-hour congestion on a road when N private vehicles are replaced by buses, using the **BPR volume-delay function** (see below). The page shows the formula, each road's assumptions, the buses needed, and charts of reduction vs vehicles and across roads. |
| **YOLO Detect** | Upload an image, draw a region, and count the vehicles detected inside it (custom YOLOv8 vehicle-density model). |
| **Plate Video** | Upload a video: vehicles are detected and tracked, plates are found and read, and you get an annotated video plus a **searchable table of plates** (with plate images, time seen, CSV download; click a row to jump to that moment). A **progress bar** shows the current stage and time left, and the job survives a page refresh. |

**License plate formats:** Indian (`KA 01 AB 1234`, `DL 3C AB 1234`, BH series `22 BH 1234 AB`) with
OCR look-alike correction (O↔0, B↔8, S↔5, ...) and two-line plates, plus UK format (`AB12 CDE`).

---

## Project structure

```
backend/
  app.py                    Flask app, registers routes, starts the history collector
  routes/
    traffic_routes.py       /api/traffic/*  live flow (parallel + 60 s cache), incidents, stats, history
    prediction_routes.py    /api/predict, /api/model-info, /api/model-metrics (formula details)
    yolo_routes.py          /api/yolo/detect-region
    lpr_routes.py           /api/lpr/*  upload, status + progress, result video, plates table
  lpr/
    detect_and_track.py     Step 1: YOLO vehicles + plates, SORT tracking, EasyOCR  -> test.csv
    add_missing_data.py     Step 2: interpolate boxes between detections            -> test_interpolated.csv
    visualize.py            Step 3: draw boxes, re-encode to H.264 with ffmpeg      -> result.mp4
    plate_format.py         Indian / UK plate validation and OCR correction
    sort/                   bundled SORT tracker
  utils/congestion_formula.py  BPR congestion model and all its assumptions
  utils/traffic_history.py  SQLite store for 15-minute traffic readings
  tests/                    unit tests (python -m unittest discover -s tests)
  models/                   model weights (not in git, see below)
frontend/
  src/pages/                Home, Dashboard, Prediction, YOLO Detect, Plate Video, About
  src/components/           TrafficMap, CongestionChart, HistoryChart, ModelInsights, PlatesTable
```

More detail: [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md) and [QUICK_REFERENCE.md](QUICK_REFERENCE.md).

---

## Setup

### Requirements

- Python 3.12, Node.js 20+
- A [TomTom developer](https://developer.tomtom.com/) API key (free tier)
- Optional: an NVIDIA GPU for much faster plate-video processing

### 1. Model files

Model weights are not stored in git. Put these three files in `backend/models/`:

| File | Used by |
|---|---|
| `vehicle_density.pt` | YOLO Detect |
| `yolov8n.pt` | Plate Video (vehicle detection) |
| `license_plate_detector.pt` | Plate Video (plate detection) |

### 2. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
cd backend
python -m pip install -r requirements.txt
```

**GPU (optional, recommended for Plate Video):** replace the CPU build of PyTorch with the CUDA one
(about 2.5 GB download; check your driver supports CUDA 13 with `nvidia-smi`):

```powershell
python -m pip install --no-cache-dir "torch==2.14.1+cu130" "torchvision==0.29.1+cu130" --index-url https://download.pytorch.org/whl/cu130 --extra-index-url https://pypi.org/simple
```

Create `backend/.env`:

```
TOMTOM_API_KEY=your_key_here
PORT=5000
```

Run it:

```powershell
python app.py
```

The API is at http://localhost:5000 (`/health` should return `{"status": "healthy"}`).

### 3. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### Tests

```powershell
cd backend
python -m unittest discover -s tests -v
```

---

## Notes and limitations

- **Plate Video speed:** a 1-minute 4K video takes about 20 minutes on an RTX 3050 laptop GPU (detection
  ~8 min on GPU, drawing and H.264 encoding ~10 min on CPU). Use 1080p clips for quick demos.
- **Don't restart the backend while a video is processing.** `app.py` runs in debug mode, so saving a
  backend `.py` file restarts it; an interrupted job is marked as failed and must be uploaded again.
- **Traffic history** only grows while the backend is running (one reading per road every 15 minutes,
  about 960 TomTom requests per day, within the free tier).
- **Prediction is rule-based, not trained.** It replaced an earlier Random Forest (`congestion_model.pkl`,
  no longer used) whose training data was lost and which had learned to ignore the number of vehicles.
  The estimate uses the BPR function `t = t0 × (1 + 0.15 × (V/C)^4)`:
  peak volume V and capacity C come from each road's lanes (1,500 cars/lane/hour) and congestion level;
  replacing N cars (1.5 people each) adds buses (60 seats, road space of 3 cars); the result is the drop
  in congestion delay. Lane counts and other numbers are planning assumptions, all in
  `backend/utils/congestion_formula.py`.
- **Windows + CUDA PyTorch:** `app.py` imports `torch` before anything that loads scikit-learn; keep it
  that way (see the comment there).

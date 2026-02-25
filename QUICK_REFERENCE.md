# Quick Reference Guide - Bangalore Traffic System

## 🎯 System Overview
**Full-stack traffic analysis platform** with:
- Real-time traffic data (TomTom API)
- Computer Vision (YOLO vehicle detection)
- License Plate Recognition (LPR pipeline)
- ML-based congestion prediction

---

## 📍 API Endpoints

### Traffic Data (`/api/traffic`)
```
GET  /api/traffic/flow       → Real-time traffic flow for 10 major roads
GET  /api/traffic/incidents  → Traffic incidents/accidents
GET  /api/traffic/stats      → Aggregated statistics
```

### Predictions (`/api`)
```
POST /api/predict            → Predict congestion reduction
GET  /api/model-info         → Model status
```

### Vehicle Detection (`/api/yolo`)
```
POST /api/yolo/detect-region → Detect vehicles in polygon region
GET  /api/yolo/model-info    → YOLO model status
```

### License Plate Recognition (`/api/lpr`)
```
POST /api/lpr/upload         → Upload video (returns job_id)
GET  /api/lpr/status/<id>    → Check processing status
GET  /api/lpr/result/<id>    → Download processed video
```

---

## 🔄 Request Flow Examples

### 1. Traffic Flow Request
```
Frontend → GET /api/traffic/flow
         → Backend calls TomTom API (10 roads)
         → Calculate congestion levels
         → Return JSON with speed/congestion data
```

### 2. Vehicle Detection
```
Frontend → POST /api/yolo/detect-region (image + polygon)
         → Backend loads YOLO model (pre-loaded)
         → Run inference: model.predict(image)
         → Filter detections inside polygon
         → Return bounding boxes + classes
```

### 3. License Plate Recognition
```
Frontend → POST /api/lpr/upload (video file)
         → Backend saves video, generates job_id
         → Start background thread
         → [Background] 3-step pipeline:
            1. detect_and_track.py (YOLO + OCR)
            2. add_missing_data.py (interpolation)
            3. visualize.py (overlay on video)
         → Frontend polls status endpoint
         → Download result when done
```

---

## 🤖 Models & Execution

### Models Location
```
backend/models/
├── congestion_model.pkl          # scikit-learn (ML prediction)
├── vehicle_density.pt             # YOLOv8 (vehicle detection)
├── yolov8n.pt                     # YOLOv8 COCO (LPR pipeline)
└── license_plate_detector.pt      # YOLOv8 custom (LPR pipeline)
```

### Model Loading Strategy
- **Eager Loading**: YOLO & ML models loaded at **startup** (fast inference)
- **Lazy Loading**: EasyOCR initialized per LPR job (memory efficient)

### Model Execution
- **YOLO**: `model.predict(image, conf=0.25, iou=0.2)`
- **ML**: `model.predict(feature_vector)` (14 features)
- **LPR**: Subprocess execution of Python scripts

---

## 🏗️ Architecture Layers

```
┌─────────────────────────────────────────┐
│         React Frontend (Port 5173)      │
│  - Pages: Dashboard, Prediction, etc.   │
│  - API Client: api.js (axios)           │
└──────────────┬──────────────────────────┘
               │ HTTP Requests
┌──────────────▼──────────────────────────┐
│      Flask Backend (Port 5000)          │
│  ┌──────────────────────────────────┐  │
│  │  Blueprint Routes                │  │
│  │  - traffic_routes.py             │  │
│  │  - prediction_routes.py          │  │
│  │  - yolo_routes.py                │  │
│  │  - lpr_routes.py                 │  │
│  └──────────────────────────────────┘  │
│  ┌──────────────────────────────────┐  │
│  │  Models (Pre-loaded)             │  │
│  │  - YOLO (PyTorch)                │  │
│  │  - scikit-learn                  │  │
│  └──────────────────────────────────┘  │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│      External Services                  │
│  - TomTom Traffic API                   │
└─────────────────────────────────────────┘
```

---

## 📂 Key Files

### Backend
- `backend/app.py` - Flask entry point, blueprint registration
- `backend/routes/*.py` - API endpoint definitions
- `backend/lpr/detect_and_track.py` - Vehicle + plate detection
- `backend/lpr/visualize.py` - Video visualization

### Frontend
- `frontend/src/App.jsx` - Main app with routing
- `frontend/src/api.js` - All API calls (axios)
- `frontend/src/config.js` - API base URL configuration

---

## 🔧 Technology Stack

**Backend:**
- Flask 3.0.0 (Web framework)
- Ultralytics YOLO 8.3.44 (Computer Vision)
- scikit-learn 1.3.2 (ML predictions)
- EasyOCR 1.7.1 (OCR)
- OpenCV 4.9.0.80 (Image processing)

**Frontend:**
- React (Vite)
- Axios (HTTP client)
- Tailwind CSS (Styling)

**External:**
- TomTom Traffic API (Real-time data)

---

## ⚡ Performance

- **Traffic API**: 2-5s (external dependency)
- **YOLO Detection**: 1-3s per image
- **ML Prediction**: <100ms
- **LPR Pipeline**: 30-60s per minute of video

---

## 🚀 Key Features

1. **Real-time Traffic Data**: Live updates from TomTom API
2. **Vehicle Detection**: YOLO-based detection in custom regions
3. **License Plate Recognition**: Full pipeline with tracking & OCR
4. **Congestion Prediction**: ML-based predictions with road-specific features
5. **Asynchronous Processing**: Background jobs for video processing
6. **Interactive Dashboard**: Real-time visualizations

---

## 📝 Important Notes

- **CORS**: Enabled for all `/api/*` routes
- **Job Management**: UUID-based job IDs, status tracking via JSON files
- **Model Storage**: ~1-2GB total (models + EasyOCR)
- **Ports**: Backend (5000), Frontend (5173)
- **Environment**: Python 3.8+ with virtual environment

---

## 🔐 Configuration

**Backend Environment Variables:**
- `PORT` - Server port (default: 5000)
- `TOMTOM_API_KEY` - TomTom API key
- `YOLO_DEVICE` - CPU/GPU (default: cpu)

**Frontend Configuration:**
- `API_BASE_URL` in `config.js` (default: `http://localhost:5000/api`)






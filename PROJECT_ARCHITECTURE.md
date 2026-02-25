# Bangalore Traffic System - Architecture Overview

## Executive Summary

This is a **full-stack traffic analysis system** for Bangalore that combines:
- **Real-time traffic data** from TomTom API
- **Computer Vision** (YOLO models) for vehicle detection
- **License Plate Recognition** (LPR) pipeline
- **Machine Learning** for congestion prediction
- **React frontend** with interactive visualizations

---

## 1. System Architecture

### High-Level Architecture
```
┌─────────────────┐         ┌──────────────────┐         ┌──────────────┐
│   React Frontend │ ◄─────► │  Flask Backend    │ ◄─────► │  TomTom API  │
│   (Port 5173)   │  HTTP   │   (Port 5000)     │  HTTP   │  (External)  │
└─────────────────┘         └──────────────────┘         └──────────────┘
                                      │
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                 │                 │
            ┌───────▼──────┐  ┌───────▼──────┐  ┌───────▼──────┐
            │ YOLO Models  │  │  ML Models   │  │  LPR Pipeline│
            │ (PyTorch)    │  │  (scikit)    │  │  (YOLO+OCR)  │
            └──────────────┘  └──────────────┘  └──────────────┘
```

---

## 2. Backend Architecture (Flask)

### Entry Point: `backend/app.py`
- **Flask application** initialized with CORS enabled
- **Port**: 5000 (configurable via `PORT` env variable)
- **Blueprint-based routing** for modular API organization

### API Structure (Blueprints)

#### 2.1 Traffic Routes (`/api/traffic`)
**File**: `backend/routes/traffic_routes.py`

**Endpoints**:
- `GET /api/traffic/flow` - Real-time traffic flow data
- `GET /api/traffic/incidents` - Traffic incidents/accidents
- `GET /api/traffic/stats` - Aggregated statistics

**Integration**: 
- Calls **TomTom Traffic API** (`https://api.tomtom.com`)
- Fetches data for 10 major Bangalore roads
- Processes speed ratios to determine congestion levels

**Data Flow**:
```
Frontend Request → Flask Route → TomTom API → Process Data → JSON Response
```

---

#### 2.2 Prediction Routes (`/api`)
**File**: `backend/routes/prediction_routes.py`

**Endpoints**:
- `POST /api/predict` - Predict congestion reduction
- `GET /api/model-info` - Get model information

**Model Execution**:
- **Model**: `backend/models/congestion_model.pkl` (scikit-learn)
- **Loading**: Model loaded at **startup** (module import time)
- **Inference**: Real-time predictions using feature engineering

**Feature Engineering**:
- Road-specific profiles (10 major roads with 12 features each)
- Vehicle count normalization
- Domain-aware feature scaling
- Features include: base_congestion, peak_hour, transit_access, road_capacity, etc.

**Prediction Flow**:
```
POST /api/predict
  ↓
Extract: road name, vehicle count
  ↓
Build feature vector (14 features)
  ↓
Model.predict() → congestion reduction percentage
  ↓
Return JSON with interpretation
```

---

#### 2.3 YOLO Detection Routes (`/api/yolo`)
**File**: `backend/routes/yolo_routes.py`

**Endpoints**:
- `POST /api/yolo/detect-region` - Detect vehicles in polygon region
- `GET /api/yolo/model-info` - Model status

**Model Execution**:
- **Model**: `backend/models/vehicle_density.pt` (YOLOv8)
- **Loading**: Loaded at **startup** (module import)
- **Device**: CPU/GPU (configurable via `YOLO_DEVICE` env var)
- **Framework**: Ultralytics YOLO (PyTorch-based)

**Detection Pipeline**:
```
POST /api/yolo/detect-region
  ↓
Receive: Image file + Polygon coordinates (4 points)
  ↓
Image preprocessing (CLAHE enhancement)
  ↓
YOLO model.predict(image, conf=0.25, iou=0.2)
  ↓
Filter detections inside polygon (point-in-polygon algorithm)
  ↓
Remove duplicates (IoU threshold: 0.3)
  ↓
Return: Bounding boxes, classes, confidence scores
```

**Vehicle Classes Detected**: car, truck, bus, motorcycle, bicycle

---

#### 2.4 License Plate Recognition Routes (`/api/lpr`)
**File**: `backend/routes/lpr_routes.py`

**Endpoints**:
- `POST /api/lpr/upload` - Upload video for processing
- `GET /api/lpr/status/<job_id>` - Check processing status
- `GET /api/lpr/result/<job_id>` - Download processed video

**Architecture**: **Asynchronous Job Processing**

**Models Used**:
1. **Vehicle Detection**: `backend/models/yolov8n.pt` (YOLOv8)
2. **License Plate Detection**: `backend/models/license_plate_detector.pt` (YOLOv8)
3. **OCR**: EasyOCR (for text recognition)

**LPR Pipeline** (3-step process):

```
Step 1: Detection & Tracking
  ↓
  File: backend/lpr/detect_and_track.py
  - YOLO vehicle detection
  - SORT tracker for vehicle tracking
  - YOLO license plate detection
  - EasyOCR for plate text recognition
  - Output: test.csv (frame, car_id, bbox, plate_text)

Step 2: Data Interpolation
  ↓
  File: backend/lpr/add_missing_data.py
  - Fill missing detections between frames
  - Interpolate bounding boxes and plate data
  - Output: test_interpolated.csv

Step 3: Visualization
  ↓
  File: backend/lpr/visualize.py
  - Overlay detections on video frames
  - Draw bounding boxes and plate text
  - Output: result.mp4
```

**Job Management**:
- Each upload gets a **unique job_id** (UUID)
- Jobs stored in: `backend/lpr_jobs/<job_id>/`
- **Background threading**: Processing runs in daemon thread
- Status tracking via `status.json` file
- States: `processing` → `done` / `error`

**Processing Flow**:
```
POST /api/lpr/upload
  ↓
Save video → Generate job_id → Create job directory
  ↓
Start background thread
  ↓
Return: job_id, status_url, video_url
  ↓
[Background] Run 3-step pipeline
  ↓
Update status.json
```

---

## 3. Model Execution Details

### 3.1 Model Storage
All models stored in: `backend/models/`
- `congestion_model.pkl` - scikit-learn model
- `vehicle_density.pt` - YOLOv8 vehicle detection
- `yolov8n.pt` - YOLOv8 COCO (for LPR pipeline)
- `license_plate_detector.pt` - Custom YOLOv8 for plates

### 3.2 Model Loading Strategy

**Eager Loading** (at startup):
- YOLO models: Loaded when route module imported
- Prediction model: Loaded when route module imported
- **Benefit**: Fast inference, no cold-start delay

**Lazy Loading** (on-demand):
- EasyOCR reader: Initialized per LPR job
- **Benefit**: Memory efficient (OCR is heavy)

### 3.3 Inference Execution

**YOLO Inference**:
```python
# In yolo_routes.py
model = YOLO("models/vehicle_density.pt")
results = model.predict(image, conf=0.25, iou=0.2, imgsz=640)
```

**ML Prediction**:
```python
# In prediction_routes.py
model = joblib.load("models/congestion_model.pkl")
prediction = model.predict(feature_vector)
```

**LPR Pipeline**:
```python
# Subprocess execution (in lpr_routes.py)
subprocess.run([
    "python", "lpr/detect_and_track.py",
    "--video", input_path,
    "--vehicle-model", vehicle_model_path,
    "--plate-model", plate_model_path
])
```

---

## 4. Frontend Architecture (React)

### Structure
```
frontend/src/
├── App.jsx              # Main app with routing
├── api.js               # API client (axios)
├── config.js            # Configuration (API URL, keys)
├── pages/               # Page components
│   ├── HomePage.jsx
│   ├── DashboardPage.jsx
│   ├── PredictionPage.jsx
│   ├── YoloDetectionPage.jsx
│   ├── PlateVideoPage.jsx
│   └── AboutPage.jsx
└── components/          # Reusable components
    ├── TrafficMap.jsx
    └── CongestionChart.jsx
```

### API Integration (`frontend/src/api.js`)

**Base Configuration**:
- Base URL: `http://localhost:5000/api`
- Timeout: 30 seconds (120s for video uploads)
- Axios instance with CORS support

**API Functions**:
```javascript
// Traffic data
getTrafficFlow()        → GET /api/traffic/flow
getTrafficIncidents()   → GET /api/traffic/incidents
getTrafficStats()       → GET /api/traffic/stats

// Predictions
predictCongestion(road, vehicles) → POST /api/predict

// YOLO Detection
detectVehiclesInRegion(file, polygon) → POST /api/yolo/detect-region

// LPR Processing
uploadLprVideo(file)    → POST /api/lpr/upload
getLprStatus(jobId)     → GET /api/lpr/status/{job_id}
```

---

## 5. Data Flow Examples

### Example 1: Real-time Traffic Flow
```
1. User opens Dashboard
   ↓
2. Frontend: getTrafficFlow() called
   ↓
3. HTTP GET → http://localhost:5000/api/traffic/flow
   ↓
4. Backend: traffic_routes.py → get_traffic_flow()
   ↓
5. For each road:
   - HTTP GET → TomTom API
   - Calculate speed ratio
   - Determine congestion level
   ↓
6. Return JSON: { roads: [...], congestion: [...] }
   ↓
7. Frontend: Render on map with color coding
```

### Example 2: Vehicle Detection
```
1. User uploads image + draws polygon
   ↓
2. Frontend: detectVehiclesInRegion(file, polygon)
   ↓
3. HTTP POST → /api/yolo/detect-region
   Body: FormData (file + polygon JSON)
   ↓
4. Backend: yolo_routes.py → detect_objects_in_region()
   ↓
5. Load image → Enhance (CLAHE) → YOLO.predict()
   ↓
6. Filter detections inside polygon
   ↓
7. Return JSON: { detections: [...], total_vehicles: N }
   ↓
8. Frontend: Draw bounding boxes on image
```

### Example 3: License Plate Recognition
```
1. User uploads video
   ↓
2. Frontend: uploadLprVideo(file)
   ↓
3. HTTP POST → /api/lpr/upload
   ↓
4. Backend: lpr_routes.py → upload_and_process()
   - Save video
   - Generate job_id
   - Start background thread
   ↓
5. Return: { job_id, status_url, video_url }
   ↓
6. [Background Thread]
   - Step 1: detect_and_track.py
     * YOLO vehicle detection
     * SORT tracking
     * YOLO plate detection
     * EasyOCR recognition
     * Output: test.csv
   - Step 2: add_missing_data.py
     * Interpolate missing frames
     * Output: test_interpolated.csv
   - Step 3: visualize.py
     * Overlay detections
     * Output: result.mp4
   ↓
7. Frontend: Poll getLprStatus(job_id)
   ↓
8. When status = "done": Download result.mp4
```

---

## 6. Technology Stack

### Backend
- **Framework**: Flask 3.0.0
- **CORS**: flask-cors 4.0.0
- **Computer Vision**: 
  - Ultralytics YOLO 8.3.44 (PyTorch)
  - OpenCV 4.9.0.80
  - EasyOCR 1.7.1
- **ML**: scikit-learn 1.3.2, joblib 1.3.2
- **Data**: NumPy 1.26.2, Pandas 2.1.4
- **Tracking**: SORT (sort-tracker)
- **HTTP Client**: requests 2.31.0

### Frontend
- **Framework**: React (Vite)
- **HTTP Client**: Axios
- **Styling**: Tailwind CSS
- **Icons**: Lucide React
- **Maps**: (Likely Leaflet or similar)

### External Services
- **TomTom Traffic API**: Real-time traffic data

---

## 7. Key Design Patterns

### 7.1 Blueprint Pattern
- Modular route organization
- Each feature domain has its own blueprint
- Easy to maintain and extend

### 7.2 Background Job Processing
- LPR uses threading for async processing
- Status tracking via file system
- Non-blocking API responses

### 7.3 Model Singleton Pattern
- Models loaded once at startup
- Global references in route modules
- Efficient memory usage

### 7.4 Feature Engineering
- Domain-aware feature construction
- Road-specific profiles
- Normalization and scaling

---

## 8. API Endpoints Summary

| Endpoint | Method | Purpose | Response Time |
|----------|--------|---------|---------------|
| `/api/traffic/flow` | GET | Traffic flow data | ~2-5s (TomTom API) |
| `/api/traffic/incidents` | GET | Traffic incidents | ~2-5s (TomTom API) |
| `/api/traffic/stats` | GET | Aggregated stats | ~2-5s |
| `/api/predict` | POST | Congestion prediction | <100ms |
| `/api/model-info` | GET | Model status | <10ms |
| `/api/yolo/detect-region` | POST | Vehicle detection | ~1-3s |
| `/api/yolo/model-info` | GET | YOLO model status | <10ms |
| `/api/lpr/upload` | POST | Upload video | <1s (async) |
| `/api/lpr/status/<id>` | GET | Job status | <10ms |
| `/api/lpr/result/<id>` | GET | Download video | Streaming |

---

## 9. File Structure

```
bangalore-traffic-system/
├── backend/
│   ├── app.py                    # Flask entry point
│   ├── routes/                   # API route blueprints
│   │   ├── traffic_routes.py     # TomTom integration
│   │   ├── prediction_routes.py # ML predictions
│   │   ├── yolo_routes.py        # Vehicle detection
│   │   └── lpr_routes.py         # License plate pipeline
│   ├── lpr/                      # LPR processing scripts
│   │   ├── detect_and_track.py   # Step 1: Detection
│   │   ├── add_missing_data.py   # Step 2: Interpolation
│   │   ├── visualize.py          # Step 3: Visualization
│   │   └── sort/                 # SORT tracker
│   ├── models/                   # ML models storage
│   │   ├── congestion_model.pkl
│   │   ├── vehicle_density.pt
│   │   ├── yolov8n.pt
│   │   └── license_plate_detector.pt
│   ├── lpr_jobs/                 # LPR job storage
│   │   └── <job_id>/
│   │       ├── input.mp4
│   │       ├── result.mp4
│   │       ├── test.csv
│   │       ├── test_interpolated.csv
│   │       └── status.json
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx               # Main app
    │   ├── api.js                # API client
    │   ├── config.js             # Configuration
    │   ├── pages/                # Page components
    │   └── components/           # Reusable components
    └── package.json
```

---

## 10. Deployment Considerations

### Backend
- **Port**: 5000 (configurable)
- **Environment Variables**:
  - `PORT` - Server port
  - `TOMTOM_API_KEY` - TomTom API key
  - `YOLO_DEVICE` - CPU/GPU (default: cpu)
- **Dependencies**: Python 3.8+ with venv

### Frontend
- **Port**: 5173 (Vite default)
- **API URL**: Configured in `config.js`
- **Build**: `npm run build` for production

### Model Requirements
- YOLO models: ~50-200MB each
- EasyOCR: ~500MB (first-time download)
- Total storage: ~1-2GB for models

---

## 11. Performance Characteristics

- **Traffic API**: ~2-5s (external dependency)
- **YOLO Detection**: ~1-3s per image
- **ML Prediction**: <100ms
- **LPR Pipeline**: ~30-60s per minute of video (depends on hardware)

---

## 12. Security Considerations

- CORS enabled for all `/api/*` routes
- File upload validation (video/image types)
- Job ID isolation (UUID-based)
- No authentication currently (development mode)

---

This architecture supports a scalable, modular traffic analysis system with real-time data integration, computer vision capabilities, and machine learning predictions.






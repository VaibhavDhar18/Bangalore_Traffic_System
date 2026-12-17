# Import torch before anything that pulls in scikit-learn: sklearn bundles an old
# msvcp140.dll, and if it loads first the CUDA build of torch fails (WinError 1114, c10.dll).
import torch  # noqa: F401
from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv

# Load .env before importing routes: traffic_routes reads TOMTOM_API_KEY at import time
load_dotenv()

from routes.traffic_routes import traffic_bp, fetch_flow_data  # noqa: E402
from routes.prediction_routes import prediction_bp  # noqa: E402
from routes.yolo_routes import yolo_bp  # noqa: E402
from routes.lpr_routes import lpr_bp  # noqa: E402
from utils.traffic_history import start_collector  # noqa: E402

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Register blueprints
app.register_blueprint(traffic_bp, url_prefix='/api/traffic')
app.register_blueprint(prediction_bp, url_prefix='/api')
app.register_blueprint(yolo_bp, url_prefix='/api/yolo')
app.register_blueprint(lpr_bp, url_prefix='/api/lpr')

@app.route('/')
def home():
    return jsonify({
        'message': 'Bangalore Traffic Analysis API',
        'status': 'running',
        'endpoints': {
            'traffic_flow': '/api/traffic/flow',
            'traffic_incidents': '/api/traffic/incidents',
            'traffic_history': '/api/traffic/history',
            'predict': '/api/predict',
            'model_metrics': '/api/model-metrics',
            'lpr_upload': '/api/lpr/upload'
        }
    })

@app.route('/health')
def health():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = True
    # In debug mode Flask runs a file-watcher process plus the real server
    # (WERKZEUG_RUN_MAIN=true); collect history only in the real server.
    if not debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        start_collector(fetch_flow_data)
    app.run(host='0.0.0.0', port=port, debug=debug)
from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from dotenv import load_dotenv
from routes.traffic_routes import traffic_bp
from routes.prediction_routes import prediction_bp
from routes.yolo_routes import yolo_bp
from routes.lpr_routes import lpr_bp

load_dotenv()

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
            'predict': '/api/predict'
        }
    })

@app.route('/health')
def health():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
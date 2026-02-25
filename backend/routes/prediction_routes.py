from flask import Blueprint, request, jsonify
import joblib
import numpy as np
import os

prediction_bp = Blueprint('prediction', __name__)

# Global references
model = None
model_loaded = False

# ---------------------------------------------
# Domain-aware feature engineering
# ---------------------------------------------
ROAD_FEATURES = {
    'outer ring road': {
        'base_congestion': 0.95, 'peak_hour': 0.92, 'transit_access': 0.58,
        'road_capacity': 0.62, 'bus_frequency': 0.66, 'metro_access': 0.55,
        'incident_risk': 0.87, 'tech_hub_density': 0.95, 'population_density': 0.88,
        'road_length': 0.93, 'lanes': 0.82, 'infrastructure_score': 0.72, 'growth_pressure': 0.94
    },
    'hosur road': {
        'base_congestion': 0.88, 'peak_hour': 0.9, 'transit_access': 0.54,
        'road_capacity': 0.6, 'bus_frequency': 0.63, 'metro_access': 0.52,
        'incident_risk': 0.8, 'tech_hub_density': 0.78, 'population_density': 0.86,
        'road_length': 0.81, 'lanes': 0.78, 'infrastructure_score': 0.68, 'growth_pressure': 0.88
    },
    'old madras road': {
        'base_congestion': 0.82, 'peak_hour': 0.84, 'transit_access': 0.6,
        'road_capacity': 0.66, 'bus_frequency': 0.64, 'metro_access': 0.58,
        'incident_risk': 0.74, 'tech_hub_density': 0.7, 'population_density': 0.8,
        'road_length': 0.79, 'lanes': 0.74, 'infrastructure_score': 0.65, 'growth_pressure': 0.82
    },
    'bellary road': {
        'base_congestion': 0.78, 'peak_hour': 0.76, 'transit_access': 0.63,
        'road_capacity': 0.72, 'bus_frequency': 0.6, 'metro_access': 0.62,
        'incident_risk': 0.68, 'tech_hub_density': 0.65, 'population_density': 0.72,
        'road_length': 0.74, 'lanes': 0.76, 'infrastructure_score': 0.7, 'growth_pressure': 0.78
    },
    'tumkur road': {
        'base_congestion': 0.8, 'peak_hour': 0.82, 'transit_access': 0.5,
        'road_capacity': 0.68, 'bus_frequency': 0.55, 'metro_access': 0.48,
        'incident_risk': 0.7, 'tech_hub_density': 0.58, 'population_density': 0.69,
        'road_length': 0.77, 'lanes': 0.73, 'infrastructure_score': 0.6, 'growth_pressure': 0.76
    },
    'mysore road': {
        'base_congestion': 0.86, 'peak_hour': 0.83, 'transit_access': 0.48,
        'road_capacity': 0.58, 'bus_frequency': 0.62, 'metro_access': 0.46,
        'incident_risk': 0.72, 'tech_hub_density': 0.55, 'population_density': 0.75,
        'road_length': 0.8, 'lanes': 0.7, 'infrastructure_score': 0.58, 'growth_pressure': 0.79
    },
    'bannerghatta road': {
        'base_congestion': 0.87, 'peak_hour': 0.88, 'transit_access': 0.52,
        'road_capacity': 0.57, 'bus_frequency': 0.64, 'metro_access': 0.5,
        'incident_risk': 0.77, 'tech_hub_density': 0.82, 'population_density': 0.83,
        'road_length': 0.73, 'lanes': 0.65, 'infrastructure_score': 0.62, 'growth_pressure': 0.86
    },
    'whitefield road': {
        'base_congestion': 0.89, 'peak_hour': 0.9, 'transit_access': 0.6,
        'road_capacity': 0.59, 'bus_frequency': 0.67, 'metro_access': 0.6,
        'incident_risk': 0.79, 'tech_hub_density': 0.9, 'population_density': 0.82,
        'road_length': 0.78, 'lanes': 0.69, 'infrastructure_score': 0.66, 'growth_pressure': 0.9
    },
    'sarjapur road': {
        'base_congestion': 0.9, 'peak_hour': 0.91, 'transit_access': 0.56,
        'road_capacity': 0.55, 'bus_frequency': 0.63, 'metro_access': 0.48,
        'incident_risk': 0.83, 'tech_hub_density': 0.88, 'population_density': 0.85,
        'road_length': 0.76, 'lanes': 0.63, 'infrastructure_score': 0.6, 'growth_pressure': 0.92
    },
    'marathahalli bridge': {
        'base_congestion': 0.91, 'peak_hour': 0.9, 'transit_access': 0.62,
        'road_capacity': 0.6, 'bus_frequency': 0.7, 'metro_access': 0.54,
        'incident_risk': 0.85, 'tech_hub_density': 0.92, 'population_density': 0.87,
        'road_length': 0.7, 'lanes': 0.66, 'infrastructure_score': 0.68, 'growth_pressure': 0.91
    }
}

DEFAULT_PROFILE = {key: 0.7 for key in next(iter(ROAD_FEATURES.values())).keys()}
FEATURE_KEYS = list(DEFAULT_PROFILE.keys())

VEHICLE_MEAN = 200
VEHICLE_STD = 90


def _get_profile(road_name: str):
    return ROAD_FEATURES.get(road_name.strip().lower(), DEFAULT_PROFILE)


def _scale_metric(value, key):
    baseline = DEFAULT_PROFILE[key]
    spread = 0.2
    return float(np.clip((value - baseline) / spread, -3.0, 3.0))


def build_feature_vector(road: str, vehicles: int, feature_count: int):
    profile = _get_profile(road)

    vehicles_norm = np.clip((vehicles - VEHICLE_MEAN) / VEHICLE_STD, -3.0, 3.0)
    congestion_boost = np.clip(profile['base_congestion'] - 0.7, -0.5, 0.5)
    interaction = np.clip(vehicles_norm * (1 + congestion_boost), -3.0, 3.0)

    feature_values = [float(vehicles_norm), float(interaction)]

    for key in FEATURE_KEYS:
        feature_values.append(_scale_metric(profile[key], key))

    features = np.array(feature_values, dtype=float)

    if feature_count < len(features):
        features = features[:feature_count]
    elif feature_count > len(features):
        features = np.concatenate([features, np.zeros(feature_count - len(features))])

    return features.reshape(1, -1)


def load_model():
    """Load the ML model at startup"""
    global model, model_loaded
    
    try:
        model_path = os.path.join('models', 'congestion_model.pkl')
        
        if os.path.exists(model_path):
            model = joblib.load(model_path)
            model_loaded = True
            print(f"[INFO] Model loaded successfully from {model_path}")
            return True
        else:
            print(f"[WARN] Model file not found at {model_path}")
            print("[INFO] Creating a dummy model for demonstration...")
            
            from sklearn.linear_model import LinearRegression
            model = LinearRegression()
            X_dummy = np.array([[50], [100], [150], [200], [250], [300]])
            y_dummy = np.array([0.5, 1.2, 2.0, 2.8, 3.5, 4.2])
            model.fit(X_dummy, y_dummy)
            os.makedirs('models', exist_ok=True)
            joblib.dump(model, model_path)
            
            model_loaded = True
            print(f"[INFO] Dummy model created and saved to {model_path}")
            return True
            
    except Exception as e:
        print(f"[ERROR] Error loading model: {str(e)}")
        model_loaded = False
        return False


# Load model when module is imported
load_model()


@prediction_bp.route('/predict', methods=['POST'])
def predict_congestion():
    """Predict congestion reduction based on vehicles replaced."""
    global model, model_loaded
    
    if not model_loaded:
        return jsonify({
            'success': False,
            'error': 'Model not loaded. Please place your model file in backend/models/congestion_model.pkl'
        }), 500
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        road = data.get('road', '')
        vehicles = data.get('vehicles', 0)
        
        if not road:
            return jsonify({
                'success': False,
                'error': 'Road name is required'
            }), 400
        
        if vehicles <= 0:
            return jsonify({
                'success': False,
                'error': 'Number of vehicles must be greater than 0'
            }), 400
        
        feature_count = getattr(model, 'n_features_in_', 1)
        X_input = build_feature_vector(road, vehicles, feature_count)
        
        prediction = model.predict(X_input)[0]
        predicted_reduction = max(0, min(prediction, 100))
        
        return jsonify({
            'success': True,
            'road': road,
            'vehicles_replaced': vehicles,
            'predicted_reduction': round(predicted_reduction, 2),
            'unit': 'percentage',
            'interpretation': get_interpretation(predicted_reduction)
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Prediction error: {str(e)}'
        }), 500


def get_interpretation(reduction):
    """Provide human-readable interpretation"""
    if reduction < 1:
        return "Minimal impact on congestion"
    elif reduction < 3:
        return "Slight improvement in traffic flow"
    elif reduction < 5:
        return "Moderate reduction in congestion"
    elif reduction < 10:
        return "Significant improvement expected"
    else:
        return "Major congestion relief predicted"


@prediction_bp.route('/model-info', methods=['GET'])
def model_info():
    """Get information about the loaded model"""
    global model, model_loaded
    
    if not model_loaded:
        return jsonify({
            'success': False,
            'loaded': False,
            'message': 'Model not loaded'
        })
    
    return jsonify({
        'success': True,
        'loaded': True,
        'model_type': str(type(model).__name__),
        'info': 'Model predicts congestion reduction percentage based on vehicles replaced by public transport'
    })


"""
Congestion reduction estimates.

Uses a transparent rule-based model (the BPR volume-delay function, see
utils/congestion_formula.py) instead of the earlier Random Forest, which had
learned to almost ignore the number of vehicles replaced.
"""
from flask import Blueprint, request, jsonify

from utils import congestion_formula as formula

prediction_bp = Blueprint('prediction', __name__)

METHOD = 'BPR volume-delay formula'
SENSITIVITY_VEHICLES = [25, 50, 100, 150, 200, 300, 400, 500, 600, 800, 1000]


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


@prediction_bp.route('/predict', methods=['POST'])
def predict_congestion():
    """Estimate peak-hour congestion reduction when private vehicles switch to buses."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400

    road = str(data.get('road', '')).strip()
    try:
        vehicles = int(data.get('vehicles', 0))
    except (TypeError, ValueError):
        return jsonify({'success': False, 'error': 'Number of vehicles must be a whole number'}), 400

    if not road:
        return jsonify({'success': False, 'error': 'Road name is required'}), 400
    if vehicles <= 0:
        return jsonify({'success': False, 'error': 'Number of vehicles must be greater than 0'}), 400

    try:
        result = formula.estimate(road, vehicles)
    except Exception as e:
        return jsonify({'success': False, 'error': f'Prediction error: {str(e)}'}), 500

    return jsonify({
        'success': True,
        'method': METHOD,
        'road': result['road'],
        'vehicles_replaced': vehicles,
        'predicted_reduction': result['congestion_reduction'],
        'travel_time_reduction': result['travel_time_reduction'],
        'buses_added': result['buses_added'],
        'pcu_removed': result['pcu_removed'],
        'vc_before': result['vc_before'],
        'vc_after': result['vc_after'],
        'road_assumptions': result['road_assumptions'],
        'unit': 'percentage',
        'interpretation': get_interpretation(result['congestion_reduction']),
    })


@prediction_bp.route('/model-metrics', methods=['GET'])
def model_metrics():
    """How the estimate works: formula, assumptions, and the curve for one road."""
    road = (request.args.get('road') or 'Outer Ring Road').strip()
    name, road_assumptions = formula.road_params(road)

    curve = [formula.estimate(name, v) for v in SENSITIVITY_VEHICLES]
    sensitivity = [{'vehicles': r['vehicles'], 'reduction': r['congestion_reduction']} for r in curve]
    values = [s['reduction'] for s in sensitivity]

    roads = []
    for road_name in formula.ROADS:
        _, p = formula.road_params(road_name)
        roads.append({'road': road_name, **p,
                      'reduction_200': formula.estimate(road_name, 200)['congestion_reduction']})

    return jsonify({
        'success': True,
        'method': METHOD,
        'formula': 'travel time = free-flow time x (1 + alpha x (V/C)^beta)',
        'parameters': formula.parameters(),
        'road': name,
        'road_assumptions': road_assumptions,
        'roads': roads,
        'sensitivity': sensitivity,
        'sensitivity_range': [min(values), max(values)],
    })


@prediction_bp.route('/model-info', methods=['GET'])
def model_info():
    """Get information about the prediction method"""
    return jsonify({
        'success': True,
        'loaded': True,
        'model_type': METHOD,
        'info': 'Estimates peak-hour congestion delay reduction when private vehicles are replaced by '
                'public transport, using the BPR volume-delay function with per-road capacity assumptions',
    })

from flask import Blueprint, jsonify, request
import requests
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from utils import traffic_history

traffic_bp = Blueprint('traffic', __name__)

TOMTOM_API_KEY = os.getenv('TOMTOM_API_KEY', '')
TOMTOM_BASE_URL = 'https://api.tomtom.com'

# Bangalore coordinates
BANGALORE_CENTER = {
    'lat': 12.9716,
    'lon': 77.5946
}

# Major Bangalore roads for simulation
BANGALORE_ROADS = [
    {'name': 'Outer Ring Road', 'lat': 12.9352, 'lon': 77.6245},
    {'name': 'Hosur Road', 'lat': 12.9116, 'lon': 77.6389},
    {'name': 'Old Madras Road', 'lat': 12.9897, 'lon': 77.6573},
    {'name': 'Bellary Road', 'lat': 13.0358, 'lon': 77.5975},
    {'name': 'Tumkur Road', 'lat': 13.0284, 'lon': 77.5418},
    {'name': 'Mysore Road', 'lat': 12.9591, 'lon': 77.5428},
    {'name': 'Bannerghatta Road', 'lat': 12.8892, 'lon': 77.5957},
    {'name': 'Whitefield Road', 'lat': 12.9698, 'lon': 77.7499},
    {'name': 'Sarjapur Road', 'lat': 12.9121, 'lon': 77.6891},
    {'name': 'Marathahalli Bridge', 'lat': 12.9591, 'lon': 77.6974}
]

FLOW_URL = f"{TOMTOM_BASE_URL}/traffic/services/4/flowSegmentData/absolute/10/json"
CACHE_SECONDS = 60

_flow_cache = {'time': 0.0, 'data': None}
_flow_lock = threading.Lock()


def _fetch_road(road):
    """One TomTom flow request for one road; returns a row or None."""
    params = {'key': TOMTOM_API_KEY, 'point': f"{road['lat']},{road['lon']}", 'unit': 'KMPH'}
    try:
        response = requests.get(FLOW_URL, params=params, timeout=10)
    except requests.exceptions.RequestException:
        return None
    if response.status_code != 200:
        return None
    segment = response.json().get('flowSegmentData')
    if not segment:
        return None

    current_speed = segment.get('currentSpeed', 0)
    free_flow_speed = segment.get('freeFlowSpeed', 50)
    confidence = segment.get('confidence', 0.5)

    # Calculate congestion level
    speed_ratio = current_speed / free_flow_speed if free_flow_speed > 0 else 1

    if speed_ratio > 0.7:
        congestion, color = 'low', '#4ade80'      # green
    elif speed_ratio > 0.4:
        congestion, color = 'medium', '#fbbf24'   # yellow
    else:
        congestion, color = 'high', '#ef4444'     # red

    return {
        'road': road['name'],
        'coordinates': {'lat': road['lat'], 'lon': road['lon']},
        'currentSpeed': round(current_speed, 1),
        'freeFlowSpeed': round(free_flow_speed, 1),
        'speedRatio': round(speed_ratio, 2),
        'congestionLevel': congestion,
        'color': color,
        'confidence': round(confidence, 2)
    }


def fetch_flow_data(max_age=CACHE_SECONDS):
    """
    Flow data for all monitored roads. The 10 TomTom requests run in parallel,
    and results are cached so the dashboard's flow + stats calls (and the
    history collector) share one fetch.
    """
    with _flow_lock:
        if _flow_cache['data'] is not None and time.time() - _flow_cache['time'] < max_age:
            return _flow_cache['data']
        with ThreadPoolExecutor(max_workers=len(BANGALORE_ROADS)) as pool:
            rows = [r for r in pool.map(_fetch_road, BANGALORE_ROADS) if r]
        # Most congested first (lowest share of free-flow speed)
        rows.sort(key=lambda x: x['speedRatio'])
        if rows:  # don't cache a total failure
            _flow_cache.update(time=time.time(), data=rows)
        return rows


@traffic_bp.route('/flow', methods=['GET'])
def get_traffic_flow():
    """Get real-time traffic flow data for Bangalore"""
    try:
        flow_data = fetch_flow_data()
        return jsonify({
            'success': True,
            'timestamp': request.args.get('timestamp', ''),
            'center': BANGALORE_CENTER,
            'totalRoads': len(flow_data),
            'data': flow_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@traffic_bp.route('/history', methods=['GET'])
def get_traffic_history():
    """Stored readings averaged by hour of day (optionally for one road)."""
    try:
        days = max(1, min(int(request.args.get('days', 7)), 90))
        road = request.args.get('road', '').strip() or None
        return jsonify({'success': True, **traffic_history.hourly_profile(days=days, road=road)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# TomTom magnitudeOfDelay: 0 unknown, 1 minor, 2 moderate, 3 major, 4 undefined (used for closures)
SEVERITY_LABELS = {0: 'Unknown', 1: 'Minor', 2: 'Moderate', 3: 'Major', 4: 'Closure'}


@traffic_bp.route('/incidents', methods=['GET'])
def get_traffic_incidents():
    """Get real-time traffic incidents for Bangalore"""
    try:
        # Bangalore bounding box
        bbox = "77.4600,12.8340,77.7850,13.1400"
        
        url = f"{TOMTOM_BASE_URL}/traffic/services/5/incidentDetails"
        
        params = {
            'key': TOMTOM_API_KEY,
            'bbox': bbox,
            'fields': '{incidents{type,geometry{type,coordinates},properties{id,iconCategory,magnitudeOfDelay,'
                      'events{description,code,iconCategory},startTime,endTime,from,to,length,delay,roadNumbers}}}',
            'language': 'en-GB',
            'categoryFilter': '0,1,2,3,4,5,6,7,8,9,10,11,14',
            'timeValidityFilter': 'present'
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            incidents = []
            if 'incidents' in data:
                for incident in data['incidents']:
                    props = incident.get('properties', {})
                    geometry = incident.get('geometry', {})
                    
                    # Get coordinates
                    coords = geometry.get('coordinates', [])
                    if len(coords) > 0:
                        if geometry.get('type') == 'Point':
                            incident_coords = {'lat': coords[1], 'lon': coords[0]}
                        else:
                            # For LineString, take first point
                            incident_coords = {'lat': coords[0][1], 'lon': coords[0][0]}
                    else:
                        continue
                    
                    # Get event description
                    events = props.get('events', [])
                    description = events[0].get('description', 'Traffic incident') if events else 'Traffic incident'
                    
                    # Map icon category to type
                    icon_category = props.get('iconCategory', 0)
                    incident_types = {
                        0: 'Unknown',
                        1: 'Accident',
                        2: 'Fog',
                        3: 'Dangerous Conditions',
                        4: 'Rain',
                        5: 'Ice',
                        6: 'Jam',
                        7: 'Lane Closed',
                        8: 'Road Closed',
                        9: 'Road Works',
                        10: 'Wind',
                        11: 'Flooding',
                        14: 'Broken Down Vehicle'
                    }
                    
                    incident_type = incident_types.get(icon_category, 'Other')
                    
                    magnitude = props.get('magnitudeOfDelay', 0) or 0
                    incidents.append({
                        'id': props.get('id') or incident.get('id', ''),
                        'type': incident_type,
                        'description': description,
                        'coordinates': incident_coords,
                        'magnitudeOfDelay': magnitude,
                        'severity': SEVERITY_LABELS.get(magnitude, 'Unknown'),
                        'iconCategory': icon_category,
                        'startTime': props.get('startTime') or '',
                        'endTime': props.get('endTime') or '',
                        'from': props.get('from') or '',
                        'to': props.get('to') or '',
                        'roadNumbers': props.get('roadNumbers') or [],
                        'lengthMeters': round(props.get('length') or 0),
                        'delaySeconds': round(props.get('delay') or 0),
                    })

            # Biggest live impact first: longest delay (jams), then severity, then length.
            # Most incidents are long-running road closures with no delay value, so they come after.
            incidents.sort(key=lambda i: (i['delaySeconds'], i['magnitudeOfDelay'], i['lengthMeters']),
                           reverse=True)
            by_type = {}
            for i in incidents:
                by_type[i['type']] = by_type.get(i['type'], 0) + 1

            return jsonify({
                'success': True,
                'timestamp': request.args.get('timestamp', ''),
                'totalIncidents': len(incidents),
                'byType': dict(sorted(by_type.items(), key=lambda kv: -kv[1])),
                'data': incidents
            })
        else:
            return jsonify({
                'success': False,
                'error': f'TomTom API error: {response.status_code}'
            }), response.status_code
    
    except requests.exceptions.Timeout:
        return jsonify({
            'success': False,
            'error': 'TomTom API timeout'
        }), 504
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@traffic_bp.route('/stats', methods=['GET'])
def get_traffic_stats():
    """Get aggregated traffic statistics"""
    try:
        roads = fetch_flow_data()

        high_congestion = len([r for r in roads if r['congestionLevel'] == 'high'])
        medium_congestion = len([r for r in roads if r['congestionLevel'] == 'medium'])
        low_congestion = len([r for r in roads if r['congestionLevel'] == 'low'])

        avg_speed = sum(r['currentSpeed'] for r in roads) / len(roads) if roads else 0

        return jsonify({
            'success': True,
            'stats': {
                'totalRoads': len(roads),
                'highCongestion': high_congestion,
                'mediumCongestion': medium_congestion,
                'lowCongestion': low_congestion,
                'averageSpeed': round(avg_speed, 1),
                'topCongestedRoads': roads[:5]
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
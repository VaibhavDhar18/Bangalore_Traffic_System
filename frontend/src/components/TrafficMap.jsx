import { useEffect, useRef } from 'react';
import tt from '@tomtom-international/web-sdk-maps';
import '@tomtom-international/web-sdk-maps/dist/maps.css';
import { TOMTOM_API_KEY, BANGALORE_CENTER } from '../config';
import { formatDelay, formatLength, incidentLocation, timeAgo } from '../utils/format';

// Street names come from TomTom; escape them before putting them in popup HTML
function escapeHtml(text) {
  return String(text ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

// The map positions a marker by setting `transform` on its element, so the hover
// enlargement must go on an inner element; scaling the outer one would overwrite
// the position and make the marker jump to the map's top-left corner.
function markerElement(inner, hoverScale) {
  const el = document.createElement('div');
  el.style.cursor = 'pointer';
  inner.style.transition = 'transform 0.2s';
  el.appendChild(inner);
  el.addEventListener('mouseenter', () => {
    inner.style.transform = `scale(${hoverScale})`;
  });
  el.addEventListener('mouseleave', () => {
    inner.style.transform = '';
  });
  return el;
}

function TrafficMap({ flowData, incidents }) {
  const mapElement = useRef(null);
  const mapInstance = useRef(null);
  const markersRef = useRef([]);

  useEffect(() => {
    // Initialize map only once
    if (!mapInstance.current && mapElement.current) {
      try {
        // Create map with proper styling
        mapInstance.current = tt.map({
          key: TOMTOM_API_KEY,
          container: mapElement.current,
          center: [BANGALORE_CENTER.lng, BANGALORE_CENTER.lat],
          zoom: 12,
          style: {
            map: 'basic_main',
            poi: 'poi_main'
          },
          // Force tile loading
          renderWorldCopies: false,
          doubleClickZoom: true,
          dragRotate: false,
          pitchWithRotate: false,
        });

        // Add navigation controls
        const nav = new tt.NavigationControl();
        mapInstance.current.addControl(nav, 'top-right');

        // Wait for map to fully load before adding layers
        mapInstance.current.on('load', () => {
          console.log('Map loaded successfully');
          
          // Add traffic flow layer
          try {
            mapInstance.current.showTrafficFlow();
            console.log('Traffic flow layer added');
          } catch (e) {
            console.error('Error adding traffic flow:', e);
          }

          // Add traffic incidents layer
          try {
            mapInstance.current.showTrafficIncidents();
            console.log('Traffic incidents layer added');
          } catch (e) {
            console.error('Error adding traffic incidents:', e);
          }
        });

        // Error handling
        mapInstance.current.on('error', (e) => {
          console.error('Map error:', e);
        });

      } catch (error) {
        console.error('Error initializing map:', error);
      }
    }

    // Clear existing markers
    markersRef.current.forEach(marker => marker.remove());
    markersRef.current = [];

    // Add markers for flow data
    if (mapInstance.current && flowData && flowData.length > 0) {
      flowData.forEach((road) => {
        try {
          const dot = document.createElement('div');
          dot.className = 'custom-marker';
          dot.style.width = '16px';
          dot.style.height = '16px';
          dot.style.borderRadius = '50%';
          dot.style.backgroundColor = road.color;
          dot.style.border = '3px solid white';
          dot.style.boxShadow = '0 2px 6px rgba(0,0,0,0.4)';
          const el = markerElement(dot, 1.3);

          const popup = new tt.Popup({ 
            offset: 25,
            closeButton: true,
            closeOnClick: false
          }).setHTML(`
            <div style="padding: 10px; min-width: 220px; font-family: Arial, sans-serif;">
              <div style="font-weight: bold; color: #1f2937; font-size: 15px; margin-bottom: 8px; border-bottom: 2px solid ${road.color}; padding-bottom: 5px;">
                ${road.road}
              </div>
              <div style="margin-top: 8px; color: #4b5563; font-size: 13px; line-height: 1.6;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                  <span><strong>Current Speed:</strong></span>
                  <span style="color: ${road.color}; font-weight: bold;">${road.currentSpeed} km/h</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                  <span><strong>Free Flow:</strong></span>
                  <span>${road.freeFlowSpeed} km/h</span>
                </div>
                <div style="display: flex; justify-content: space-between;">
                  <span><strong>Status:</strong></span>
                  <span style="color: ${road.color}; font-weight: bold; text-transform: uppercase;">${road.congestionLevel}</span>
                </div>
              </div>
            </div>
          `);

          const marker = new tt.Marker({ element: el })
            .setLngLat([road.coordinates.lon, road.coordinates.lat])
            .setPopup(popup)
            .addTo(mapInstance.current);

          markersRef.current.push(marker);
        } catch (error) {
          console.error('Error adding flow marker:', error);
        }
      });
    }

    // Add markers for incidents (limit to 15 for clarity)
    if (mapInstance.current && incidents && incidents.length > 0) {
      incidents.slice(0, 15).forEach((incident) => {
        try {
          const icon = document.createElement('div');
          icon.textContent = '⚠️';
          icon.style.fontSize = '22px';
          icon.style.lineHeight = '1';
          icon.style.filter = 'drop-shadow(0 2px 4px rgba(0,0,0,0.3))';
          const el = markerElement(icon, 1.2);

          const popup = new tt.Popup({ 
            offset: 25,
            closeButton: true,
            closeOnClick: false
          }).setHTML(`
            <div style="padding: 10px; min-width: 200px; max-width: 260px; font-family: Arial, sans-serif;">
              <div style="font-weight: bold; color: #f59e0b; font-size: 15px; margin-bottom: 8px; border-bottom: 2px solid #f59e0b; padding-bottom: 5px;">
                ⚠️ ${escapeHtml(incident.type)}
              </div>
              <div style="margin-top: 8px; color: #4b5563; font-size: 12px; line-height: 1.5;">
                ${incident.description !== incident.type ? `<div>${escapeHtml(incident.description)}</div>` : ''}
                ${incidentLocation(incident) ? `<div style="color:#1f2937;font-weight:600;">${escapeHtml(incidentLocation(incident))}</div>` : ''}
                ${[
                  formatDelay(incident.delaySeconds) && `<span style="color:#dc2626;font-weight:bold;">${formatDelay(incident.delaySeconds)} delay</span>`,
                  formatLength(incident.lengthMeters),
                  incident.startTime && `since ${timeAgo(incident.startTime)}`,
                ].filter(Boolean).join(' · ')}
              </div>
            </div>
          `);

          const marker = new tt.Marker({ element: el })
            .setLngLat([incident.coordinates.lon, incident.coordinates.lat])
            .setPopup(popup)
            .addTo(mapInstance.current);

          markersRef.current.push(marker);
        } catch (error) {
          console.error('Error adding incident marker:', error);
        }
      });
    }

    return () => {
      markersRef.current.forEach(marker => marker.remove());
      markersRef.current = [];
    };
  }, [flowData, incidents]);

  useEffect(() => {
    return () => {
      if (mapInstance.current) {
        mapInstance.current.remove();
        mapInstance.current = null;
      }
    };
  }, []);

  return (
    <div className="relative">
      {/* API Key Warning */}
      {(!TOMTOM_API_KEY || TOMTOM_API_KEY === 'YOUR_TOMTOM_API_KEY_HERE') && (
        <div className="mb-4 bg-red-50 border-2 border-red-200 rounded-lg p-4">
          <p className="text-red-800 text-sm font-semibold">
            🚨 <strong>CRITICAL:</strong> TomTom API Key is missing or invalid!
          </p>
          <p className="text-red-700 text-xs mt-2">
            The map cannot load without a valid API key. Please:
          </p>
          <ol className="text-red-700 text-xs mt-2 ml-4 list-decimal">
            <li>Get your API key from <a href="https://developer.tomtom.com" target="_blank" rel="noopener noreferrer" className="underline">TomTom Developer Portal</a></li>
            <li>Add it to <code className="bg-red-100 px-1 rounded">frontend/src/config.js</code></li>
            <li>Restart the frontend server</li>
          </ol>
        </div>
      )}

      {/* Map Container */}
      <div
        ref={mapElement}
        className="w-full h-96 md:h-[500px] rounded-lg shadow-lg border-2 border-gray-200"
        style={{ minHeight: '500px' }}
      />

      {/* Legend */}
      <div className="mt-6 bg-white rounded-lg shadow-md p-4 border border-gray-200">
        <h4 className="text-sm font-bold text-gray-700 mb-3">Map Legend</h4>
        <div className="flex flex-wrap gap-4 justify-center">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 bg-green-500 rounded-full border-2 border-white shadow-md"></div>
            <span className="text-sm text-gray-700 font-medium">Low Congestion</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 bg-yellow-500 rounded-full border-2 border-white shadow-md"></div>
            <span className="text-sm text-gray-700 font-medium">Medium Congestion</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 bg-red-500 rounded-full border-2 border-white shadow-md"></div>
            <span className="text-sm text-gray-700 font-medium">High Congestion</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="text-xl">⚠️</div>
            <span className="text-sm text-gray-700 font-medium">Traffic Incidents</span>
          </div>
        </div>
      </div>

      {/* Map Info */}
      <div className="mt-4 text-center text-xs text-gray-500">
        <p>Map shows real-time traffic flow and incidents for Bangalore. Click markers for details.</p>
      </div>
    </div>
  );
}

export default TrafficMap;
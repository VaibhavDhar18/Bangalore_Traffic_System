import { useState, useEffect } from 'react';
import { RefreshCw, AlertCircle, TrendingUp, Clock } from 'lucide-react';
import { getTrafficFlow, getTrafficIncidents, getTrafficStats } from '../api';
import TrafficMap from '../components/TrafficMap';
import CongestionChart from '../components/CongestionChart';

function DashboardPage() {
  const [flowData, setFlowData] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [lastUpdate, setLastUpdate] = useState(new Date());
  const [error, setError] = useState(null);

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [flowRes, incidentsRes, statsRes] = await Promise.all([
        getTrafficFlow(),
        getTrafficIncidents(),
        getTrafficStats(),
      ]);

      if (flowRes.success) {
        setFlowData(flowRes.data || []);
      }

      if (incidentsRes.success) {
        setIncidents(incidentsRes.data || []);
      }

      if (statsRes.success) {
        setStats(statsRes.stats);
      }

      setLastUpdate(new Date());
    } catch (err) {
      setError('Failed to fetch traffic data. Please check your backend connection.');
      console.error('Dashboard error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    
    // Auto-refresh every 2 minutes
    const interval = setInterval(fetchData, 120000);
    
    return () => clearInterval(interval);
  }, []);

  const formatTime = (date) => {
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900 mb-2">
              Traffic Dashboard
            </h1>
            <p className="text-gray-600">
              Real-time traffic monitoring for Bangalore
            </p>
          </div>
          <div className="mt-4 md:mt-0 flex items-center gap-4">
            <div className="flex items-center gap-2 text-sm text-gray-600">
              <Clock size={16} />
              <span>Last updated: {formatTime(lastUpdate)}</span>
            </div>
            <button
              onClick={fetchData}
              disabled={loading}
              className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white px-4 py-2 rounded-lg flex items-center gap-2 transition-colors"
            >
              <RefreshCw size={18} className={loading ? 'animate-spin' : ''} />
              Refresh
            </button>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6 flex items-center gap-2">
            <AlertCircle size={20} />
            <span>{error}</span>
          </div>
        )}

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="bg-white p-6 rounded-xl shadow-md">
              <div className="text-3xl font-bold text-gray-900 mb-2">
                {stats.totalRoads}
              </div>
              <div className="text-gray-600">Total Roads Monitored</div>
            </div>
            <div className="bg-red-50 p-6 rounded-xl shadow-md border border-red-100">
              <div className="text-3xl font-bold text-red-600 mb-2">
                {stats.highCongestion}
              </div>
              <div className="text-gray-700">High Congestion</div>
            </div>
            <div className="bg-yellow-50 p-6 rounded-xl shadow-md border border-yellow-100">
              <div className="text-3xl font-bold text-yellow-600 mb-2">
                {stats.mediumCongestion}
              </div>
              <div className="text-gray-700">Medium Congestion</div>
            </div>
            <div className="bg-green-50 p-6 rounded-xl shadow-md border border-green-100">
              <div className="text-3xl font-bold text-green-600 mb-2">
                {stats.averageSpeed} km/h
              </div>
              <div className="text-gray-700">Average Speed</div>
            </div>
          </div>
        )}

        {/* Map Section */}
        <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">
            Live Traffic Map
          </h2>
          <TrafficMap flowData={flowData} incidents={incidents} />
        </div>

        {/* Charts and Sidebar */}
        <div className="grid lg:grid-cols-3 gap-8">
          {/* Charts */}
          <div className="lg:col-span-2 space-y-8">
            <CongestionChart flowData={flowData} />
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Top Congested Roads */}
            <div className="bg-white rounded-xl shadow-lg p-6">
              <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
                <TrendingUp className="text-red-500" size={24} />
                Most Congested Roads
              </h3>
              <div className="space-y-3">
                {flowData.slice(0, 5).map((road, index) => (
                  <div
                    key={index}
                    className="p-3 bg-gray-50 rounded-lg border border-gray-200"
                  >
                    <div className="flex justify-between items-start mb-2">
                      <div className="font-semibold text-gray-900 text-sm">
                        {road.road}
                      </div>
                      <div
                        className="px-2 py-1 rounded text-xs font-semibold"
                        style={{
                          backgroundColor: road.color + '20',
                          color: road.color,
                        }}
                      >
                        {road.congestionLevel}
                      </div>
                    </div>
                    <div className="text-sm text-gray-600">
                      Speed: {road.currentSpeed} km/h
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Incidents */}
            <div className="bg-white rounded-xl shadow-lg p-6">
              <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
                <AlertCircle className="text-orange-500" size={24} />
                Active Incidents
              </h3>
              <div className="space-y-3">
                {incidents.length > 0 ? (
                  incidents.slice(0, 5).map((incident, index) => (
                    <div
                      key={index}
                      className="p-3 bg-orange-50 rounded-lg border border-orange-200"
                    >
                      <div className="font-semibold text-gray-900 text-sm mb-1">
                        {incident.type}
                      </div>
                      <div className="text-xs text-gray-600">
                        {incident.description}
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="text-center py-4 text-gray-500">
                    No active incidents
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DashboardPage;
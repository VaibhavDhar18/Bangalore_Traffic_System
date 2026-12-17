import { useState } from 'react';
import { TrendingDown, AlertCircle, CheckCircle, Loader } from 'lucide-react';
import { predictCongestion } from '../api';
import ModelInsights from '../components/ModelInsights';

function PredictionPage() {
  const [road, setRoad] = useState('');
  const [vehicles, setVehicles] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  // Suggested roads
  const suggestedRoads = [
    'Outer Ring Road',
    'Hosur Road',
    'Old Madras Road',
    'Bellary Road',
    'Tumkur Road',
    'Mysore Road',
    'Bannerghatta Road',
    'Whitefield Road',
    'Sarjapur Road',
    'Marathahalli Bridge',
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!road || !vehicles) {
      setError('Please fill in all fields');
      return;
    }

    if (parseInt(vehicles) <= 0) {
      setError('Number of vehicles must be greater than 0');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await predictCongestion(road, vehicles);
      
      if (response.success) {
        setResult(response);
      } else {
        setError(response.error || 'Prediction failed');
      }
    } catch (err) {
      setError('Failed to get prediction. Please check your backend connection.');
      console.error('Prediction error:', err);
    } finally {
      setLoading(false);
    }
  };

  const getResultColor = (reduction) => {
    if (reduction < 1) return 'text-gray-600';
    if (reduction < 3) return 'text-blue-600';
    if (reduction < 5) return 'text-green-600';
    if (reduction < 10) return 'text-purple-600';
    return 'text-red-600';
  };

  const getResultBgColor = (reduction) => {
    if (reduction < 1) return 'bg-gray-50 border-gray-200';
    if (reduction < 3) return 'bg-blue-50 border-blue-200';
    if (reduction < 5) return 'bg-green-50 border-green-200';
    if (reduction < 10) return 'bg-purple-50 border-purple-200';
    return 'bg-red-50 border-red-200';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-50 via-white to-blue-50 py-12">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-4">
            Congestion Prediction
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Predict how much congestion can be reduced by replacing private vehicles
            with public transport on specific roads
          </p>
        </div>

        {/* Form Card */}
        <div className="bg-white rounded-2xl shadow-2xl p-8 mb-8">
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Road Name Input */}
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                Select Road
              </label>
              <select
                value={road}
                onChange={(e) => setRoad(e.target.value)}
                className="w-full px-4 py-3 border-2 border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                required
              >
                <option value="">-- Select a road --</option>
                {suggestedRoads.map((r, index) => (
                  <option key={index} value={r}>
                    {r}
                  </option>
                ))}
              </select>
              <p className="mt-2 text-sm text-gray-500">
                Choose one of the 10 monitored Bangalore roads
              </p>
            </div>

            {/* Vehicles Input */}
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                Number of Vehicles to Replace
              </label>
              <input
                type="number"
                value={vehicles}
                onChange={(e) => setVehicles(e.target.value)}
                placeholder="e.g., 200"
                min="1"
                className="w-full px-4 py-3 border-2 border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all"
                required
              />
              <p className="mt-2 text-sm text-gray-500">
                Enter the number of private vehicles to be replaced by public transport
              </p>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 disabled:from-gray-400 disabled:to-gray-500 text-white font-bold py-4 rounded-lg transition-all transform hover:scale-105 disabled:hover:scale-100 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <Loader className="animate-spin" size={20} />
                  Predicting...
                </>
              ) : (
                <>
                  <TrendingDown size={20} />
                  Predict Congestion Reduction
                </>
              )}
            </button>
          </form>

          {/* Error Message */}
          {error && (
            <div className="mt-6 bg-red-50 border-2 border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-center gap-2">
              <AlertCircle size={20} />
              <span>{error}</span>
            </div>
          )}
        </div>

        {/* Result Card */}
        {result && (
          <div
            className={`rounded-2xl shadow-2xl p-8 border-2 ${getResultBgColor(
              result.predicted_reduction
            )} animate-fadeIn`}
          >
            <div className="flex items-center gap-3 mb-6">
              <CheckCircle className="text-green-600" size={32} />
              <h2 className="text-2xl font-bold text-gray-900">
                Prediction Result
              </h2>
            </div>

            <div className="space-y-4">
              <div className="flex justify-between items-center py-3 border-b border-gray-300">
                <span className="text-gray-700 font-semibold">Road:</span>
                <span className="text-gray-900 font-bold">{result.road}</span>
              </div>

              <div className="flex justify-between items-center py-3 border-b border-gray-300">
                <span className="text-gray-700 font-semibold">
                  Vehicles Replaced:
                </span>
                <span className="text-gray-900 font-bold">
                  {result.vehicles_replaced}
                </span>
              </div>

              <div className="flex justify-between items-center py-3 border-b border-gray-300">
                <span className="text-gray-700 font-semibold">
                  Congestion Reduction (peak hour):
                </span>
                <span
                  className={`text-4xl font-bold ${getResultColor(
                    result.predicted_reduction
                  )}`}
                >
                  {result.predicted_reduction}%
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 text-center">
                <div className="bg-white rounded-lg border border-gray-200 p-3">
                  <div className="text-xl font-bold text-gray-900">{result.travel_time_reduction}%</div>
                  <div className="text-xs text-gray-600">shorter total travel time</div>
                </div>
                <div className="bg-white rounded-lg border border-gray-200 p-3">
                  <div className="text-xl font-bold text-gray-900">{result.buses_added}</div>
                  <div className="text-xs text-gray-600">buses needed to carry those people</div>
                </div>
                <div className="bg-white rounded-lg border border-gray-200 p-3">
                  <div className="text-xl font-bold text-gray-900">
                    {result.vc_before} → {result.vc_after}
                  </div>
                  <div className="text-xs text-gray-600">volume / capacity ratio</div>
                </div>
              </div>

              <div className="mt-6 p-4 bg-white rounded-lg border border-gray-200">
                <p className="text-sm text-gray-700">
                  <strong>Interpretation:</strong> {result.interpretation}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Info Box */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-xl p-6">
          <h3 className="font-bold text-blue-900 mb-2 flex items-center gap-2">
            <AlertCircle size={20} />
            How it works
          </h3>
          <p className="text-blue-800 text-sm">
            The estimate uses the BPR volume-delay function from traffic engineering. It takes each
            road&apos;s capacity and peak traffic, removes the private vehicles you enter, adds the buses
            needed to carry those people, and calculates how much the peak-hour congestion delay drops.
          </p>
        </div>

        <ModelInsights road={road} />
      </div>
    </div>
  );
}

export default PredictionPage;
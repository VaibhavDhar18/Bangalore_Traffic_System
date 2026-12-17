import { useEffect, useState } from 'react';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { Calculator, Loader } from 'lucide-react';
import { getModelMetrics } from '../api';

function Stat({ label, value, hint }) {
  return (
    <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
      <div className="text-2xl font-bold text-gray-900">{value ?? '—'}</div>
      <div className="text-sm text-gray-600">{label}</div>
      {hint && <div className="text-xs text-gray-500 mt-1">{hint}</div>}
    </div>
  );
}

function ModelInsights({ road }) {
  const [data, setData] = useState(null); // last successful response (kept while switching roads)
  const [error, setError] = useState('');
  const chartRoad = road || 'Outer Ring Road';

  useEffect(() => {
    let cancelled = false;
    getModelMetrics(chartRoad)
      .then((res) => {
        if (cancelled) return;
        if (res.success) {
          setData(res);
          setError('');
        } else setError(res.error || 'Could not load model details.');
      })
      .catch(() => !cancelled && setError('Could not load model details.'));
    return () => {
      cancelled = true;
    };
  }, [chartRoad]);

  const loading = !data && !error;
  const p = data?.parameters;
  const ra = data?.road_assumptions;

  return (
    <div className="bg-white rounded-2xl shadow-2xl p-8 mt-8">
      <h2 className="text-2xl font-bold text-gray-900 mb-1 flex items-center gap-2">
        <Calculator className="text-purple-600" size={26} />
        How the estimate is calculated
      </h2>
      <p className="text-gray-600 mb-6">
        A transparent rule-based model built on the BPR volume-delay function, the standard formula traffic
        engineers use to relate traffic volume to travel time.
      </p>

      {loading && (
        <div className="flex items-center gap-2 text-gray-600 py-8 justify-center">
          <Loader className="animate-spin" size={18} /> Loading model details…
        </div>
      )}
      {error && <div className="text-red-700 bg-red-50 border border-red-200 px-3 py-2 rounded">{error}</div>}

      {data && !error && (
        <div className="space-y-8">
          <div className="bg-purple-50 border border-purple-200 rounded-lg p-5 text-sm text-gray-800 space-y-2 text-left">
            <div className="font-mono text-base text-purple-900 text-center py-1">
              travel time = free-flow time × (1 + α × (V / C)<sup>β</sup>)
            </div>
            <ol className="list-decimal ml-5 space-y-1">
              <li>
                <strong>V</strong> is peak-hour traffic and <strong>C</strong> the road&apos;s capacity (
                {p.capacity_per_lane} cars per lane per hour). Congestion delay is the extra time α × (V/C)
                <sup>β</sup>, with standard values α = {p.alpha}, β = {p.beta}.
              </li>
              <li>
                Replacing N cars ({p.car_occupancy} people each) needs buses of {p.bus_capacity} seats; each bus uses
                the road space of {p.bus_pcu} cars. So traffic drops by N − {p.bus_pcu} × buses.
              </li>
              <li>The result is how much the congestion delay shrinks at the new, lower V/C.</li>
            </ol>
          </div>

          <div>
            <h3 className="font-semibold text-gray-900 mb-3">Assumptions for {data.road}</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <Stat label="Lanes (both ways)" value={ra.lanes} />
              <Stat label="Capacity" value={`${ra.capacity.toLocaleString()}/h`} hint="cars per hour" />
              <Stat label="Peak traffic" value={`${ra.peak_volume.toLocaleString()}/h`} hint="cars per hour" />
              <Stat
                label="Peak volume / capacity"
                value={ra.peak_vc}
                hint={ra.peak_vc > 1 ? 'over capacity: queues form' : 'below capacity'}
              />
            </div>
          </div>

          <div className="grid lg:grid-cols-2 gap-8">
            <div>
              <h3 className="font-semibold text-gray-900 mb-1">Reduction vs vehicles replaced</h3>
              <p className="text-sm text-gray-600 mb-3">
                {data.road}: from {data.sensitivity_range[0]}% ({data.sensitivity[0].vehicles} vehicles) to{' '}
                {data.sensitivity_range[1]}% ({data.sensitivity[data.sensitivity.length - 1].vehicles} vehicles).
              </p>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={data.sensitivity} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis
                    dataKey="vehicles"
                    type="number"
                    domain={[0, 'dataMax']}
                    tick={{ fontSize: 12 }}
                    label={{ value: 'Vehicles replaced', position: 'insideBottom', offset: -5, fontSize: 12 }}
                  />
                  <YAxis unit="%" domain={[0, 'auto']} tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v) => [`${v}%`, 'Congestion reduction']} labelFormatter={(l) => `${l} vehicles`} />
                  <Line type="monotone" dataKey="reduction" stroke="#2563eb" strokeWidth={2.5} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div>
              <h3 className="font-semibold text-gray-900 mb-1">Same 200 vehicles, every road</h3>
              <p className="text-sm text-gray-600 mb-3">
                Narrower roads gain more: 200 cars are a bigger share of their traffic.
              </p>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart
                  data={[...data.roads].sort((a, b) => b.reduction_200 - a.reduction_200)}
                  layout="vertical"
                  margin={{ top: 0, right: 20, left: 10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e5e7eb" />
                  <XAxis type="number" unit="%" tick={{ fontSize: 12 }} />
                  <YAxis type="category" dataKey="road" width={140} tick={{ fontSize: 12 }} />
                  <Tooltip
                    formatter={(v, _n, item) => [`${v}% (${item.payload.lanes} lanes)`, 'Reduction']}
                  />
                  <Bar dataKey="reduction_200" fill="#7c3aed" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <p className="text-xs text-gray-500">
            Lane counts, capacity and occupancy are planning assumptions, not measurements; the estimate shows the
            expected direction and size of the effect, not a guaranteed outcome.
          </p>
        </div>
      )}
    </div>
  );
}

export default ModelInsights;

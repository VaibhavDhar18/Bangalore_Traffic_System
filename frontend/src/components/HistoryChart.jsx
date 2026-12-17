import { useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { History, Loader } from 'lucide-react';
import { getTrafficHistory } from '../api';

const DAY_OPTIONS = [1, 7, 30];

function formatDate(ts) {
  return ts ? new Date(ts * 1000).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' }) : '';
}

function HistoryChart() {
  const [days, setDays] = useState(7);
  const [road, setRoad] = useState('');
  const [data, setData] = useState(null); // last successful response (kept while switching filters)
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    getTrafficHistory(days, road)
      .then((res) => {
        if (cancelled) return;
        if (res.success) {
          setData(res);
          setError('');
        } else setError(res.error || 'Could not load history.');
      })
      .catch(() => !cancelled && setError('Could not load history.'));
    return () => {
      cancelled = true;
    };
  }, [days, road]);

  const loading = !data && !error;

  const hoursWithData = data?.hours.filter((h) => h.samples > 0).length ?? 0;
  const peak = data?.hours
    .filter((h) => h.congestion != null)
    .reduce((best, h) => (best == null || h.congestion > best.congestion ? h : best), null);

  return (
    <div className="bg-white rounded-xl shadow-lg p-6">
      <div className="flex flex-col md:flex-row md:items-start justify-between gap-4 mb-4">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <History className="text-blue-600" size={24} />
            Congestion by Hour of Day
          </h2>
          <p className="text-gray-600 text-sm mt-1">
            Average share of speed lost versus free-flow, from TomTom readings saved every{' '}
            {data?.interval_minutes ?? 15} minutes while the backend runs.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            value={road}
            onChange={(e) => setRoad(e.target.value)}
            className="border border-gray-300 rounded-md px-3 py-2 text-sm"
          >
            <option value="">All roads</option>
            {(data?.roads || []).map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
          <div className="flex rounded-md border border-gray-300 overflow-hidden text-sm">
            {DAY_OPTIONS.map((d) => (
              <button
                key={d}
                onClick={() => setDays(d)}
                className={`px-3 py-2 ${days === d ? 'bg-blue-600 text-white' : 'bg-white text-gray-700 hover:bg-gray-50'}`}
              >
                {d === 1 ? '24 h' : `${d} days`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading && !data && (
        <div className="flex items-center justify-center gap-2 text-gray-600 h-72">
          <Loader className="animate-spin" size={18} /> Loading history…
        </div>
      )}
      {error && <div className="text-red-700 bg-red-50 border border-red-200 px-3 py-2 rounded">{error}</div>}

      {data && !error && (
        <>
          <div className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-gray-600 mb-3">
            <span>
              <strong className="text-gray-900">{data.total_readings}</strong> readings
            </span>
            <span>
              <strong className="text-gray-900">{hoursWithData}</strong> of 24 hours covered
            </span>
            {peak && (
              <span>
                Busiest hour: <strong className="text-gray-900">{peak.label}</strong> ({peak.congestion}% slower)
              </span>
            )}
            {data.first_reading && <span>Since {formatDate(data.first_reading)}</span>}
          </div>

          {hoursWithData < 3 && (
            <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded px-3 py-2 mb-3">
              History is still building up. Keep the backend running for a day to see the full daily pattern.
            </p>
          )}

          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data.hours} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis dataKey="label" interval={2} tick={{ fontSize: 12 }} />
              <YAxis
                unit="%"
                domain={[0, 'auto']}
                tick={{ fontSize: 12 }}
                label={{ value: 'Slower than free-flow', angle: -90, position: 'insideLeft', fontSize: 12 }}
              />
              <Tooltip
                formatter={(value, name) =>
                  name === 'congestion' ? [`${value}%`, 'Slower than free-flow'] : [`${value} km/h`, 'Avg speed']
                }
                labelFormatter={(l) => `Hour ${l}`}
              />
              <Line
                type="monotone"
                dataKey="congestion"
                stroke="#2563eb"
                strokeWidth={2.5}
                dot={{ r: 3 }}
                connectNulls
              />
            </LineChart>
          </ResponsiveContainer>
        </>
      )}
    </div>
  );
}

export default HistoryChart;

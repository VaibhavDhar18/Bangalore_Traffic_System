import { useEffect, useMemo, useState } from 'react';
import { Download, Loader, Search, AlertCircle } from 'lucide-react';
import { getLprPlates } from '../api';
import { API_BASE_URL } from '../config';
import { formatTime } from '../utils/format';

const API_HOST = API_BASE_URL.replace(/\/api\/?$/, '');

const REGION_STYLE = {
  IN: { label: 'India', className: 'bg-orange-100 text-orange-800' },
  'IN-BH': { label: 'India (BH)', className: 'bg-orange-100 text-orange-800' },
  UK: { label: 'UK', className: 'bg-blue-100 text-blue-800' },
  '': { label: 'Other', className: 'bg-gray-100 text-gray-700' },
};

function toCsv(rows) {
  const header = ['car_id', 'plate', 'region', 'first_seen_s', 'last_seen_s', 'readings', 'ocr_confidence'];
  const escape = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const lines = rows.map((p) =>
    [p.car_id, p.plate, p.region, p.first_seen, p.last_seen, p.readings, p.ocr_confidence].map(escape).join(',')
  );
  return [header.join(','), ...lines].join('\n');
}

function PlatesTable({ jobId, onSeek }) {
  // { jobId, data, error } for the last finished request; loading = it's for another job
  const [result, setResult] = useState({ jobId: null, data: null, error: '' });
  const [query, setQuery] = useState('');

  useEffect(() => {
    let cancelled = false;
    getLprPlates(jobId)
      .then((res) => {
        if (cancelled) return;
        setResult(
          res.success
            ? { jobId, data: res, error: '' }
            : { jobId, data: null, error: res.error || 'Could not load detected plates.' }
        );
      })
      .catch(() => !cancelled && setResult({ jobId, data: null, error: 'Could not load detected plates.' }));
    return () => {
      cancelled = true;
    };
  }, [jobId]);

  const loading = result.jobId !== jobId;
  const data = loading ? null : result.data;
  const error = loading ? '' : result.error;

  const rows = useMemo(() => {
    const plates = data?.plates || [];
    const q = query.replace(/[^a-z0-9]/gi, '').toUpperCase();
    return q ? plates.filter((p) => p.plate.includes(q)) : plates;
  }, [data, query]);

  const downloadCsv = () => {
    const blob = new Blob([toCsv(rows)], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `plates_${jobId.slice(0, 8)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-white shadow-xl rounded-2xl p-6 mt-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="text-xl font-bold text-gray-900">Detected Plates</h2>
          {data && (
            <p className="text-sm text-gray-500">
              {data.count} vehicles with a readable plate · click a row to jump to it in the video
            </p>
          )}
        </div>
        <div className="flex gap-2">
          <div className="relative">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search plate, e.g. KA01"
              className="pl-9 pr-3 py-2 border border-gray-300 rounded-md text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
            />
          </div>
          <button
            onClick={downloadCsv}
            disabled={!rows.length}
            className="inline-flex items-center gap-2 bg-gray-900 hover:bg-gray-700 text-white text-sm px-3 py-2 rounded-md disabled:opacity-50"
          >
            <Download size={16} /> CSV
          </button>
        </div>
      </div>

      {loading && (
        <div className="flex items-center gap-2 text-gray-600 py-8 justify-center">
          <Loader className="animate-spin" size={18} /> Loading plates…
        </div>
      )}
      {error && (
        <div className="flex items-center gap-2 text-red-700 bg-red-50 border border-red-200 px-3 py-2 rounded">
          <AlertCircle size={18} /> {error}
        </div>
      )}

      {!loading && !error && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-gray-500 border-b">
                <th className="py-2 pr-3 font-medium">Plate image</th>
                <th className="py-2 pr-3 font-medium">Plate</th>
                <th className="py-2 pr-3 font-medium">Seen</th>
                <th className="py-2 pr-3 font-medium text-right">Readings</th>
                <th className="py-2 font-medium text-right">OCR confidence</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((p) => {
                const region = REGION_STYLE[p.region] || REGION_STYLE[''];
                return (
                  <tr
                    key={p.car_id}
                    onClick={() => onSeek?.(p.first_seen)}
                    className="border-b last:border-0 hover:bg-blue-50 cursor-pointer"
                    title="Jump to this vehicle in the video"
                  >
                    <td className="py-2 pr-3">
                      <img
                        src={`${API_HOST}${p.image_url}`}
                        alt={`Plate ${p.plate}`}
                        loading="lazy"
                        className="h-10 rounded border border-gray-200 bg-gray-50"
                      />
                    </td>
                    <td className="py-2 pr-3">
                      <div className="font-mono font-bold text-gray-900 tracking-wide">{p.display}</div>
                      <span className={`inline-block mt-1 px-2 py-0.5 rounded text-xs ${region.className}`}>
                        {region.label}
                      </span>
                    </td>
                    <td className="py-2 pr-3 text-gray-700 whitespace-nowrap">
                      {formatTime(p.first_seen)} – {formatTime(p.last_seen)}
                    </td>
                    <td className="py-2 pr-3 text-right text-gray-700">{p.readings}</td>
                    <td className="py-2 text-right text-gray-700">{Math.round(p.ocr_confidence * 100)}%</td>
                  </tr>
                );
              })}
              {!rows.length && (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-gray-500">
                    {query ? 'No plate matches your search.' : 'No readable plates were found in this video.'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default PlatesTable;

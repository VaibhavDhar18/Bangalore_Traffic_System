import { useCallback, useEffect, useRef, useState } from 'react';
import { UploadCloud, Video, Loader, AlertCircle, CheckCircle, RotateCcw } from 'lucide-react';
import { uploadLprVideo, getLprStatus } from '../api';
import { API_BASE_URL } from '../config';
import PlatesTable from '../components/PlatesTable';
import { formatTime } from '../utils/format';

const STORAGE_KEY = 'lprJobId';
const POLL_MS = 3000;
const API_HOST = API_BASE_URL.replace(/\/api\/?$/, '');

function formatDuration(seconds) {
  if (seconds == null) return '';
  if (seconds < 60) return 'less than a minute';
  const m = Math.round(seconds / 60);
  return `about ${m} min`;
}

function PlateVideoPage() {
  const [file, setFile] = useState(null);
  const [jobId, setJobId] = useState(() => localStorage.getItem(STORAGE_KEY) || '');
  // idle | uploading | processing | done | error
  const [phase, setPhase] = useState(() => (localStorage.getItem(STORAGE_KEY) ? 'processing' : 'idle'));
  const [uploadPercent, setUploadPercent] = useState(0);
  const [progress, setProgress] = useState(null);
  const [videoUrl, setVideoUrl] = useState('');
  const [error, setError] = useState('');
  const pollRef = useRef(null);
  const videoRef = useRef(null);

  const stopPolling = () => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const checkStatus = useCallback(async (id) => {
    try {
      const res = await getLprStatus(id);
      if (res.status === 'done') {
        stopPolling();
        setVideoUrl(`${API_HOST}${res.video_url}`);
        setPhase('done');
      } else if (res.status === 'error') {
        stopPolling();
        setError(res.error || 'Processing failed.');
        setPhase('error');
      } else if (res.status === 'processing') {
        setProgress(res.progress || null);
        setPhase('processing');
      }
    } catch (err) {
      if (err.response?.status === 404) {
        // The job folder is gone (e.g. deleted); forget it
        stopPolling();
        localStorage.removeItem(STORAGE_KEY);
        setJobId('');
        setPhase('idle');
      }
      // Other errors (backend briefly down): keep polling
    }
  }, []);

  const startPolling = useCallback(
    (id) => {
      stopPolling();
      checkStatus(id);
      pollRef.current = setInterval(() => checkStatus(id), POLL_MS);
    },
    [checkStatus]
  );

  // Resume a job remembered from before a page refresh
  useEffect(() => {
    if (jobId) startPolling(jobId);
    return stopPolling;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async () => {
    if (!file) {
      setError('Please choose a video file.');
      return;
    }
    stopPolling();
    setError('');
    setVideoUrl('');
    setProgress(null);
    setUploadPercent(0);
    setPhase('uploading');
    try {
      const res = await uploadLprVideo(file, setUploadPercent);
      if (res.success) {
        localStorage.setItem(STORAGE_KEY, res.job_id);
        setJobId(res.job_id);
        setPhase('processing');
        startPolling(res.job_id);
      } else {
        setError(res.error || 'Upload failed.');
        setPhase('error');
      }
    } catch (err) {
      console.error(err);
      setError('Upload failed. Is the backend running?');
      setPhase('error');
    }
  };

  const reset = () => {
    stopPolling();
    localStorage.removeItem(STORAGE_KEY);
    setJobId('');
    setPhase('idle');
    setProgress(null);
    setVideoUrl('');
    setError('');
  };

  const seekTo = (seconds) => {
    const v = videoRef.current;
    if (!v) return;
    v.currentTime = Math.max(0, seconds - 0.5);
    v.play().catch(() => {});
    v.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

  const busy = phase === 'uploading' || phase === 'processing';
  const percent = phase === 'uploading' ? uploadPercent : progress?.percent ?? 0;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50 py-10">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3 mb-8">
          <div className="p-3 bg-blue-100 text-blue-700 rounded-full">
            <Video size={24} />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">License Plate Video</h1>
            <p className="text-gray-600">
              Upload a video, detect vehicles and read their plates (Indian and UK formats), and watch the
              processed output.
            </p>
          </div>
        </div>

        <div className="bg-white shadow-xl rounded-2xl p-6 mb-6">
          <div className="space-y-4">
            <label className="font-semibold text-gray-700">Video file (mp4)</label>
            <input
              type="file"
              accept="video/mp4,video/*"
              disabled={busy}
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-sm text-gray-700 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
            />
            <div className="flex flex-wrap gap-3">
              <button
                onClick={handleUpload}
                disabled={busy || !file}
                className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {busy ? <Loader className="animate-spin" size={18} /> : <UploadCloud size={18} />}
                {phase === 'uploading' ? 'Uploading…' : phase === 'processing' ? 'Processing…' : 'Upload & Process'}
              </button>
              {jobId && !busy && (
                <button
                  onClick={reset}
                  className="inline-flex items-center gap-2 border border-gray-300 text-gray-700 hover:bg-gray-50 px-4 py-2 rounded-md"
                >
                  <RotateCcw size={16} /> New video
                </button>
              )}
            </div>

            {busy && (
              <div className="rounded-lg border border-blue-100 bg-blue-50/60 p-4">
                <div className="flex justify-between text-sm mb-2">
                  <span className="font-medium text-gray-800">
                    {phase === 'uploading' ? 'Uploading video' : progress?.stage_label || 'Starting'}
                  </span>
                  <span className="text-gray-700 tabular-nums">{Math.round(percent)}%</span>
                </div>
                <div className="h-3 w-full bg-blue-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-600 rounded-full transition-all duration-700"
                    style={{ width: `${Math.max(2, percent)}%` }}
                  />
                </div>
                {phase === 'processing' && (
                  <div className="flex flex-wrap justify-between gap-2 text-xs text-gray-600 mt-2">
                    <span>
                      {progress?.elapsed_seconds != null && `Running for ${formatTime(progress.elapsed_seconds)}`}
                      {progress?.plates_so_far != null && ` · ${progress.plates_so_far} plate readings so far`}
                    </span>
                    <span>
                      {progress?.eta_seconds != null
                        ? `${formatDuration(progress.eta_seconds)} left`
                        : 'Estimating time left…'}
                    </span>
                  </div>
                )}
                {phase === 'processing' && (
                  <p className="text-xs text-gray-500 mt-2">
                    You can refresh or close this page; the job keeps running and this page will pick it up again.
                  </p>
                )}
              </div>
            )}

            {error && (
              <div className="flex items-center gap-2 text-red-700 bg-red-50 border border-red-200 px-3 py-2 rounded">
                <AlertCircle size={18} /> {error}
              </div>
            )}
            {jobId && !error && (
              <div className="flex items-center gap-2 text-green-700 bg-green-50 border border-green-200 px-3 py-2 rounded">
                <CheckCircle size={18} /> Job ID: {jobId}
              </div>
            )}
          </div>
        </div>

        {videoUrl && (
          <div className="bg-white shadow-xl rounded-2xl p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-3">Processed Video</h2>
            <video
              ref={videoRef}
              key={videoUrl}
              src={videoUrl}
              controls
              preload="metadata"
              className="w-full rounded-lg border border-gray-200 shadow"
              onError={(e) => {
                const err = e.target.error;
                let msg = 'Failed to load video. ';
                if (err?.code === err?.MEDIA_ERR_SRC_NOT_SUPPORTED) msg += 'Video format not supported.';
                else if (err?.code === err?.MEDIA_ERR_NETWORK) msg += 'Network error.';
                else if (err?.code === err?.MEDIA_ERR_DECODE) msg += 'Video decode error.';
                else if (err) msg += `Error code: ${err.code}`;
                console.error('Video load error:', msg, e);
                setError(msg);
              }}
              onLoadedData={() => setError('')}
            >
              Your browser does not support the video tag.
            </video>
            <p className="text-sm text-gray-500 mt-2">
              Video URL:{' '}
              <a href={videoUrl} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline text-xs">
                {videoUrl}
              </a>
            </p>
          </div>
        )}

        {phase === 'done' && jobId && <PlatesTable jobId={jobId} onSeek={seekTo} />}
      </div>
    </div>
  );
}

export default PlateVideoPage;

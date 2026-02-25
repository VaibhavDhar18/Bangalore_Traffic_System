import { useEffect, useState, useRef } from 'react';
import { UploadCloud, Video, Loader, AlertCircle, CheckCircle } from 'lucide-react';
import { uploadLprVideo, getLprStatus } from '../api';
import { API_BASE_URL } from '../config';

function PlateVideoPage() {
  const [file, setFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [jobId, setJobId] = useState('');
  const pollRef = useRef(null);

  const handleUpload = async () => {
    if (!file) {
      setError('Please choose a video file.');
      return;
    }
    setLoading(true);
    setError('');
    setVideoUrl('');
    setJobId('');
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    try {
      const res = await uploadLprVideo(file);
      if (res.success) {
        setJobId(res.job_id);
        // start polling status
        pollRef.current = setInterval(async () => {
          try {
            const statusRes = await getLprStatus(res.job_id);
            if (statusRes.status === 'done') {
              // Construct full video URL
              const baseHost = API_BASE_URL.replace(/\/api\/?$/, '');
              const url = `${baseHost}${res.video_url}`;
              console.log('Video ready, URL:', url);
              setVideoUrl(url);
              clearInterval(pollRef.current);
              pollRef.current = null;
              setLoading(false);
            } else if (statusRes.status === 'error') {
              setError(statusRes.error || 'Processing failed.');
              clearInterval(pollRef.current);
              pollRef.current = null;
              setLoading(false);
            }
          } catch (pollErr) {
            console.error(pollErr);
          }
        }, 5000);
      } else {
        setError(res.error || 'Processing failed.');
        setLoading(false);
      }
    } catch (err) {
      console.error(err);
      setError('Upload or processing failed. Please try again.');
      setLoading(false);
    }
  };

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50 py-10">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3 mb-8">
          <div className="p-3 bg-blue-100 text-blue-700 rounded-full">
            <Video size={24} />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">License Plate Video</h1>
            <p className="text-gray-600">Upload a video, run detection, and watch the processed output.</p>
          </div>
        </div>

        <div className="bg-white shadow-xl rounded-2xl p-6 mb-6">
          <div className="space-y-4">
            <label className="font-semibold text-gray-700">Video file (mp4)</label>
            <input
              type="file"
              accept="video/mp4,video/*"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-sm text-gray-700 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
            />
            <button
              onClick={handleUpload}
              disabled={loading || !file}
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {loading ? <Loader className="animate-spin" size={18} /> : <UploadCloud size={18} />}
              {loading ? 'Processing...' : 'Upload & Process'}
            </button>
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
              key={videoUrl}
              src={videoUrl}
              controls
              preload="metadata"
              className="w-full rounded-lg border border-gray-200 shadow"
              onError={(e) => {
                const videoEl = e.target;
                const error = videoEl.error;
                let errorMsg = 'Failed to load video. ';
                if (error) {
                  if (error.code === error.MEDIA_ERR_SRC_NOT_SUPPORTED) {
                    errorMsg += 'Video format not supported.';
                  } else if (error.code === error.MEDIA_ERR_NETWORK) {
                    errorMsg += 'Network error.';
                  } else if (error.code === error.MEDIA_ERR_DECODE) {
                    errorMsg += 'Video decode error.';
                  } else {
                    errorMsg += `Error code: ${error.code}`;
                  }
                }
                console.error('Video load error:', errorMsg, e);
                setError(errorMsg);
              }}
              onLoadedData={() => {
                console.log('Video loaded successfully');
                setError('');
              }}
            >
              Your browser does not support the video tag.
            </video>
            <p className="text-sm text-gray-500 mt-2">
              Video URL: <a href={videoUrl} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline text-xs">{videoUrl}</a>
            </p>
            <p className="text-xs text-gray-400 mt-1">
              If the video doesn't play above, try clicking the URL to open it directly.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default PlateVideoPage;

import { useEffect, useRef, useState } from 'react';
import { Camera, RefreshCcw, ShieldCheck, TriangleAlert, Loader } from 'lucide-react';
import { detectVehiclesInRegion } from '../api';

const vehicleColors = {
  car: '#0066CC',
  bus: '#CC0000',
  truck: '#009900',
  motorcycle: '#9900CC',
  bicycle: '#FF6600',
};

function YoloDetectionPage() {
  const [selectedImage, setSelectedImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [polygonPoints, setPolygonPoints] = useState([]);
  const [detections, setDetections] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const imageRef = useRef(null);
  const polygonCanvasRef = useRef(null);
  const boxesCanvasRef = useRef(null);

  const handleImageUpload = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setSelectedImage(file);
    setImagePreview(URL.createObjectURL(file));
    setPolygonPoints([]);
    setDetections([]);
    setError('');
  };

  const handleImageClick = (event) => {
    if (!imageRef.current || polygonPoints.length >= 4) return;
    const rect = imageRef.current.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    const imageX = (x / rect.width) * imageRef.current.naturalWidth;
    const imageY = (y / rect.height) * imageRef.current.naturalHeight;
    const updated = [...polygonPoints, { x: imageX, y: imageY }];
    setPolygonPoints(updated);
  };

  const drawPolygon = () => {
    if (!polygonCanvasRef.current || !imageRef.current) return;
    const canvas = polygonCanvasRef.current;
    const ctx = canvas.getContext('2d');
    const rect = imageRef.current.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (polygonPoints.length < 1) return;

    ctx.strokeStyle = '#ef4444';
    ctx.lineWidth = 3;
    ctx.beginPath();
    polygonPoints.forEach((point, idx) => {
      const x = (point.x / imageRef.current.naturalWidth) * rect.width;
      const y = (point.y / imageRef.current.naturalHeight) * rect.height;
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
      ctx.fillStyle = '#ef4444';
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, 2 * Math.PI);
      ctx.fill();
    });
    if (polygonPoints.length === 4) ctx.closePath();
    ctx.stroke();
  };

  const drawBoxes = () => {
    if (!boxesCanvasRef.current || !imageRef.current) return;
    const canvas = boxesCanvasRef.current;
    const ctx = canvas.getContext('2d');
    const img = imageRef.current;
    const rect = img.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const scaleX = rect.width / img.naturalWidth;
    const scaleY = rect.height / img.naturalHeight;

    detections.forEach((det, index) => {
      const color = vehicleColors[det.class_name?.toLowerCase()] || '#22c55e';
      const x = det.x1 * scaleX;
      const y = det.y1 * scaleY;
      const w = (det.x2 - det.x1) * scaleX;
      const h = (det.y2 - det.y1) * scaleY;
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(x, y, w, h);
      const label = `${det.class_name?.toUpperCase() || 'VEHICLE'} ${(det.confidence * 100).toFixed(1)}%`;
      ctx.font = 'bold 14px Arial';
      const textWidth = ctx.measureText(label).width;
      const textHeight = 16;
      ctx.fillStyle = color;
      ctx.fillRect(x, y - textHeight - 6, textWidth + 10, textHeight + 6);
      ctx.fillStyle = '#fff';
      ctx.fillText(label, x + 5, y - 8);
      ctx.fillStyle = color;
      ctx.font = 'bold 12px Arial';
      ctx.fillText(`#${index + 1}`, x + w - 24, y + 16);
    });
  };

  useEffect(() => {
    drawPolygon();
  }, [polygonPoints, imagePreview]);

  useEffect(() => {
    drawBoxes();
  }, [detections, imagePreview]);

  const detect = async () => {
    if (!selectedImage || polygonPoints.length !== 4) {
      setError('Upload an image and mark exactly 4 points.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await detectVehiclesInRegion(selectedImage, polygonPoints);
      if (!res.success) {
        setError(res.error || 'Detection failed.');
        setDetections([]);
        return;
      }
      setDetections(res.detections || []);
    } catch (err) {
      console.error(err);
      setError('Backend error. Check the API or model file.');
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setPolygonPoints([]);
    setDetections([]);
    setError('');
  };

  const vehicleStats = detections.reduce((acc, det) => {
    const type = det.class_name?.toLowerCase() || 'vehicle';
    if (!acc[type]) acc[type] = { count: 0, scores: [] };
    acc[type].count += 1;
    acc[type].scores.push(det.confidence);
    return acc;
  }, {});

  const total = detections.length;
  const highConf = detections.filter((d) => d.confidence > 0.7).length;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50 py-10">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3 mb-8">
          <div className="p-3 bg-blue-100 text-blue-700 rounded-full">
            <Camera size={24} />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-gray-900">YOLOv8 Vehicle Density</h1>
            <p className="text-gray-600">Upload an image, select 4 points, and detect vehicles in that region.</p>
          </div>
        </div>

        <div className="bg-white shadow-xl rounded-2xl p-6 mb-8">
          <div className="flex flex-col gap-4">
            <label className="font-semibold text-gray-700">Upload traffic image</label>
            <input
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              className="block w-full text-sm text-gray-700 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
            />

            {imagePreview && (
              <div className="relative border-2 border-gray-200 rounded-xl overflow-hidden shadow-md">
                <img
                  ref={imageRef}
                  src={imagePreview}
                  alt="Uploaded"
                  onClick={handleImageClick}
                  className="w-full h-auto cursor-crosshair select-none"
                  draggable={false}
                />
                <canvas ref={polygonCanvasRef} className="absolute inset-0 pointer-events-none" />
                <canvas ref={boxesCanvasRef} className="absolute inset-0 pointer-events-none" />
              </div>
            )}

            <div className="flex flex-wrap gap-3">
              <button
                onClick={detect}
                disabled={loading || !selectedImage || polygonPoints.length !== 4}
                className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-md disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {loading ? <Loader className="animate-spin" size={18} /> : <ShieldCheck size={18} />}
                {loading ? 'Detecting...' : 'Detect vehicles'}
              </button>
              <button
                onClick={reset}
                className="inline-flex items-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-800 px-4 py-2 rounded-md"
              >
                <RefreshCcw size={18} />
                Reset selection
              </button>
              <div className="text-sm text-gray-600 flex items-center gap-2">
                <TriangleAlert className="text-amber-500" size={16} />
                Click exactly 4 points on the image to form the polygon.
              </div>
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-md">
                {error}
              </div>
            )}
          </div>
        </div>

        {total > 0 && (
          <div className="grid gap-6 md:grid-cols-2">
            <div className="bg-white rounded-2xl shadow-lg p-6 border border-gray-100">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Summary</h2>
              <div className="grid grid-cols-3 gap-4">
                <div className="p-4 bg-blue-50 rounded-lg text-center">
                  <div className="text-3xl font-bold text-blue-700">{total}</div>
                  <div className="text-sm text-gray-600">Total vehicles</div>
                </div>
                <div className="p-4 bg-green-50 rounded-lg text-center">
                  <div className="text-3xl font-bold text-green-700">{highConf}</div>
                  <div className="text-sm text-gray-600">High confidence (&gt;70%)</div>
                </div>
                <div className="p-4 bg-amber-50 rounded-lg text-center">
                  <div className="text-3xl font-bold text-amber-700">{Object.keys(vehicleStats).length}</div>
                  <div className="text-sm text-gray-600">Vehicle types</div>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-2xl shadow-lg p-6 border border-gray-100">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Type breakdown</h2>
              <div className="space-y-3">
                {Object.entries(vehicleStats).map(([type, stats]) => {
                  const avg =
                    stats.scores.reduce((sum, s) => sum + s, 0) / (stats.scores.length || 1);
                  return (
                    <div
                      key={type}
                      className="flex items-center justify-between p-3 rounded-lg border"
                      style={{ borderColor: vehicleColors[type] || '#e5e7eb' }}
                    >
                      <div className="flex items-center gap-3">
                        <span
                          className="w-4 h-4 rounded-sm"
                          style={{ backgroundColor: vehicleColors[type] || '#9ca3af' }}
                        />
                        <span className="font-semibold capitalize text-gray-800">{type}</span>
                      </div>
                      <div className="text-right">
                        <div className="font-bold text-gray-900">{stats.count} vehicles</div>
                        <div className="text-sm text-gray-600">
                          Avg confidence: {(avg * 100).toFixed(1)}%
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default YoloDetectionPage;









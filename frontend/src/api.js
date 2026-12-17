import axios from 'axios';
import { API_BASE_URL } from './config';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Traffic API calls
export const getTrafficFlow = async () => {
  try {
    const response = await api.get('/traffic/flow');
    return response.data;
  } catch (error) {
    console.error('Error fetching traffic flow:', error);
    throw error;
  }
};

export const getTrafficIncidents = async () => {
  try {
    const response = await api.get('/traffic/incidents');
    return response.data;
  } catch (error) {
    console.error('Error fetching traffic incidents:', error);
    throw error;
  }
};

export const getTrafficStats = async () => {
  try {
    const response = await api.get('/traffic/stats');
    return response.data;
  } catch (error) {
    console.error('Error fetching traffic stats:', error);
    throw error;
  }
};

// Prediction API call
export const predictCongestion = async (road, vehicles) => {
  try {
    const response = await api.post('/predict', {
      road,
      vehicles: parseInt(vehicles),
    });
    return response.data;
  } catch (error) {
    console.error('Error predicting congestion:', error);
    throw error;
  }
};

export const getModelInfo = async () => {
  try {
    const response = await api.get('/model-info');
    return response.data;
  } catch (error) {
    console.error('Error fetching model info:', error);
    throw error;
  }
};

// YOLO Detection API call
export const detectVehiclesInRegion = async (file, polygonPoints) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('polygon', JSON.stringify(polygonPoints));

  const response = await api.post('/yolo/detect-region', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000, // allow longer processing time for inference
  });
  return response.data;
};

// License plate video processing upload
export const uploadLprVideo = async (file, onUploadPercent) => {
  const formData = new FormData();
  formData.append('video', file);
  const response = await api.post('/lpr/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 600000, // large videos take a while to upload; processing then runs in background
    onUploadProgress: (e) => {
      if (onUploadPercent && e.total) onUploadPercent(Math.round((e.loaded / e.total) * 100));
    },
  });
  return response.data;
};

export const getLprStatus = async (jobId) => {
  const response = await api.get(`/lpr/status/${jobId}`);
  return response.data;
};

export const getLprPlates = async (jobId) => {
  // First load of an older job may need to cut plate images out of the video
  const response = await api.get(`/lpr/plates/${jobId}`, { timeout: 180000 });
  return response.data;
};

// Model insights for the prediction page
export const getModelMetrics = async (road) => {
  const response = await api.get('/model-metrics', { params: road ? { road } : {} });
  return response.data;
};

// Stored TomTom readings, averaged by hour of day
export const getTrafficHistory = async (days = 7, road = '') => {
  const response = await api.get('/traffic/history', { params: { days, ...(road ? { road } : {}) } });
  return response.data;
};

export default api;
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
export const uploadLprVideo = async (file) => {
  const formData = new FormData();
  formData.append('video', file);
  const response = await api.post('/lpr/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000, // quick response; processing happens in background
  });
  return response.data;
};

export const getLprStatus = async (jobId) => {
  const response = await api.get(`/lpr/status/${jobId}`);
  return response.data;
};

export default api;
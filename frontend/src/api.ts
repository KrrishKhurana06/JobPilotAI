import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Profile API
export const apiService = {
  getProfile: () => api.get('/profiles/'),
  getProfileById: (id: string) => api.get(`/profiles/${id}`),
  createProfile: (data: any) => api.post('/profiles/', data),
  updateProfile: (id: string, data: any) => api.put(`/profiles/${id}`, data),

  // Resume API
  getResumes: () => api.get('/resumes/'),
  getResumeById: (id: string) => api.get(`/resumes/${id}`),
  uploadResume: (formData: FormData) => api.post('/resumes/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  deleteResume: (id: string) => api.delete(`/resumes/${id}`),

  // Health check
  getHealth: () => api.get('/api/v1/health'),
  getOpenApi: () => api.get('/api/v1/openapi.json'),
};

export default api;

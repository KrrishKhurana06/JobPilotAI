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
  getProfiles: () => api.get('/profiles/'),
  getProfileById: (id: string) => api.get(`/profiles/${id}`),
  createProfile: (data: any) => api.post('/profiles/', data),
  updateProfile: (id: string, data: any) => api.put(`/profiles/${id}`, data),

  // Resume API
  getResumes: (params?: any) => api.get('/resumes/', { params }),
  getResumeById: (id: string) => api.get(`/resumes/${id}`),
  uploadResume: (formData: FormData) => api.post('/resumes/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  deleteResume: (id: string) => api.delete(`/resumes/${id}`),
  parseResume: (id: string) => api.get(`/resumes/${id}/parse`),
  setMasterResume: (id: string) => api.post(`/resumes/${id}/set-master`),
  generateCoverLetter: (resumeId: string, jobId: string) => api.post(`/resumes/${resumeId}/generate-cover-letter/${jobId}`),
  generateTailoredResume: (resumeId: string, jobId: string) => api.post(`/resumes/${resumeId}/generate-tailored/${jobId}`),
  getApplicationStats: (userId: string) => api.get(`/api/v1/applications/stats?user_id=${userId}`),
  getApplications: (params?: any) => api.get('/api/v1/applications', { params }),
  createApplication: (data: any) => api.post('/api/v1/applications', null, {
    params: {
      job_id: data.job_id,
      user_id: data.user_id,
      notes: data.notes,
      resume_id: data.resume_id,
      cover_letter_id: data.cover_letter_id,
    }
  }),
  updateApplicationStatus: (id: string, status: string) => api.put(`/api/v1/applications/${id}/status?new_status=${status}`),
  deleteApplication: (id: string) => api.delete(`/api/v1/applications/${id}`),
  setReadyForApproval: (id: string, notes?: string, resumeId?: string, coverLetterId?: string) => 
    api.post(`/api/v1/applications/${id}/ready-for-approval`, null, {
      params: { notes, resume_id: resumeId, cover_letter_id: coverLetterId }
    }),
  approveApplication: (id: string) => api.post(`/api/v1/applications/${id}/approve`),
  confirmSubmission: (id: string) => api.post(`/api/v1/applications/${id}/confirm-submission`),
  createFollowUp: (applicationId: string, scheduledFor: string, notes?: string) => 
    api.post(`/api/v1/applications/${applicationId}/follow-up`, null, {
      params: { scheduled_for: scheduledFor, reminder_notes: notes }
    }),
  getOverdueFollowUps: (applicationId: string) => api.get(`/api/v1/applications/${applicationId}/overdue-follow-ups`),
  getJobApplicationData: (id: string) => api.get(`/api/v1/applications/${id}/job-application-data`),
  getJobs: (params?: any) => api.get('/api/v1/jobs', { params }),
  saveJob: (jobId: string) => api.post(`/api/v1/jobs/${jobId}/save`),
  unsaveJob: (jobId: string) => api.post(`/api/v1/jobs/${jobId}/unsave`),
  matchJobs: (params?: any) => api.post('/api/v1/jobs/match', null, { params }),
  getJobFacets: () => api.get('/api/v1/jobs/facets'),
  getJobStats: () => api.get('/api/v1/dashboard/stats'),
  getHealth: () => api.get('/api/v1/health'),
  getOpenApi: () => api.get('/api/v1/openapi.json'),
};

export default api;
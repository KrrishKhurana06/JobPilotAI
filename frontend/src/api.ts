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
  getParsedResume: (id: string) => api.get(`/resumes/${id}/parsed`),
  uploadResume: (formData: FormData) => api.post('/resumes/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  deleteResume: (id: string) => api.delete(`/resumes/${id}`),
  parseResume: (id: string) => api.get(`/resumes/${id}/parse`),
  analyzeResume: (id: string) => api.get(`/resumes/${id}/analysis`),
  atsAnalysis: (id: string) => api.get(`/resumes/${id}/ats`),
  matchResumeToJob: (resumeId: string, jobId: string) => api.post(`/resumes/${resumeId}/match/${jobId}`),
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

  // Resume Optimization API
  optimizeResume: (resumeId: string, jobId?: string) =>
    api.post('/resumes/optimize', { resume_id: resumeId, job_id: jobId || null }),
  tailorResume: (resumeId: string, jobId: string) =>
    api.post(`/resumes/${resumeId}/tailor/${jobId}`),
  getResumeVersions: (resumeId: string) => api.get(`/resumes/${resumeId}/versions`),
  createResumeVersion: (resumeId: string, data: any) =>
    api.post(`/resumes/${resumeId}/versions`, data),
  restoreResumeVersion: (resumeId: string, versionId: string) =>
    api.post(`/resumes/${resumeId}/versions/${versionId}/restore`),
  suggestionAction: (suggestionId: string, action: string) =>
    api.post(`/resumes/suggestions/${suggestionId}/action`, {
      suggestion_id: suggestionId,
      action,
    }),

  // Job Discovery Intelligence API (Mission 04)
  scanDuplicates: (limit?: number, threshold?: number) =>
    api.post('/api/v1/jobs/duplicates/scan', null, {
      params: { limit: limit || 200, threshold: threshold || 0.7 }
    }),
  checkDuplicate: (jobA: any, jobB: any) =>
    api.post('/api/v1/jobs/duplicates/check', { job_a: jobA, job_b: jobB }),
  scanExpired: (maxAgeDays?: number) =>
    api.post('/api/v1/jobs/expired/scan', null, {
      params: { max_age_days: maxAgeDays || 30 }
    }),
  getJobRecommendations: (resumeId: string, limit?: number, minScore?: number) =>
    api.get(`/api/v1/jobs/recommendations/${resumeId}`, {
      params: { limit: limit || 20, min_score: minScore || 0 }
    }),
  runAutomatedDiscovery: (limitPerSource?: number, maxRetries?: number) =>
    api.post('/api/v1/jobs/automation/run', null, {
      params: { limit_per_source: limitPerSource || 100, max_retries: maxRetries ?? 2 }
    }),
  getAutomationHealth: () => api.get('/api/v1/jobs/automation/health'),
  getAutomationLogs: (limit?: number) =>
    api.get('/api/v1/jobs/automation/logs', { params: { limit: limit || 20 } }),

  // Preferences API
  getPreferences: (userId: string) => api.get(`/preferences/${userId}`),
  createPreferences: (userId: string, data: any) => api.post('/preferences/', data, {
    params: { user_id: userId }
  }),
  updatePreferences: (userId: string, data: any) => api.put(`/preferences/${userId}`, data),

  // Career Copilot API (Mission 07)
  getProfileCompleteness: (userId: string) => api.get(`/api/v1/career-copilot/profile-completeness?user_id=${userId}`),
  getCareerMilestones: (timeframe: string) => api.get(`/api/v1/career-copilot/milestones?timeframe=${timeframe}`),
  getProfileSummary: (userId: string) => api.get(`/api/v1/career-copilot/profile-summary?user_id=${userId}`),
  getCareerRoadmap: (userId: string) => api.get(`/api/v1/career-copilot/roadmap?user_id=${userId}`),
  getSkillGapDashboard: (userId: string) => api.get(`/api/v1/career-copilot/skill-gap?user_id=${userId}`),
  getJobMatchInsights: (userId: string) => api.get(`/api/v1/career-copilot/job-match-insights?user_id=${userId}`),
  getCareerCopilotChat: (userId: string) => api.get(`/api/v1/career-copilot/chat?user_id=${userId}`),

  // Interview Intelligence API (Mission 08)
  createInterviewSession: (data: {
    user_profile_id: string,
    title?: string,
    interview_type?: string,
    difficulty?: string,
    question_count?: number,
    duration_minutes?: number,
    technical_focus?: boolean,
    job_listing_id?: string,
  }) => api.post('/api/v1/interview/sessions/', data),
  getInterviewSessions: (user_profile_id: string, status?: string) =>
    api.get('/api/v1/interview/sessions/', { params: { user_profile_id, status } }),
  getInterviewSession: (session_id: string, user_profile_id: string) =>
    api.get('/api/v1/interview/sessions/{session_id}', { params: { session_id, user_profile_id } }),
  startInterviewSession: (session_id: string, user_profile_id: string) =>
    api.post('/api/v1/interview/sessions/{session_id}/start', { session_id, user_profile_id }),
  getNextInterviewQuestion: (session_id: string, user_profile_id: string, current_order?: number) =>
    api.post('/api/v1/interview/sessions/{session_id}/questions', { session_id, user_profile_id, current_order }),
  submitInterviewAnswer: (session_id: string, user_profile_id: string, question_id: string, answer_text: string) =>
    api.post('/api/v1/interview/sessions/{session_id}/answers', { session_id, user_profile_id, question_id, answer_text }),
  evaluateInterviewAnswer: (session_id: string, user_profile_id: string, answer_id: string) =>
    api.post('/api/v1/interview/sessions/{session_id}/evaluate', { session_id, user_profile_id, answer_id }),
  completeInterviewSession: (session_id: string, user_profile_id: string) =>
    api.post('/api/v1/interview/sessions/{session_id}/complete', { session_id, user_profile_id }),
  getInterviewAnalytics: (session_id: string, user_profile_id: string) =>
    api.get('/api/v1/interview/sessions/{session_id}/analytics', { params: { session_id, user_profile_id } }),
  getInterviewPreparationPlan: (session_id: string, user_profile_id: string) =>
    api.get('/api/v1/interview/sessions/{session_id}/preparation-plan', { params: { session_id, user_profile_id } }),
  
  // Command Center API (Mission 09)
  getDashboardSummary: (userId: string) => api.get(`/v1/command-center/dashboard/${userId}`),
  pipelineOverview: (userId: string) => api.get(`/v1/command-center/pipeline/${userId}`),
  calendarEvents: (userId: string) => api.get(`/v1/command-center/calendar/${userId}`),
  notifications: (userId: string, limit?: number) => api.get(`/v1/command-center/notifications/${userId}`, { params: { limit } }),
  activityFeed: (userId: string, limit?: number) => api.get(`/v1/command-center/activity/${userId}`, { params: { limit } }),
  aiRecommendations: (userId: string) => api.get(`/v1/command-center/recommendations/${userId}`),
};

export default api;
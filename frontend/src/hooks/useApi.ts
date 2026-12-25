import { useState, useEffect } from 'react';
import { apiService } from '../api';
import { useActiveProfileContext } from '../contexts/ActiveProfileContext';

export function useApi() {
  const {
    activeProfileId,
    setActiveProfileId,
    clearActiveProfileId,
    profiles,
    registerProfiles,
  } = useActiveProfileContext();

  const [profile, setProfile] = useState<any>(null);
  // `profiles` comes from the shared context - one authoritative list for all consumers
  const [resume, setResume] = useState<any>(null);
  const [resumes, setResumes] = useState<any[]>([]);
  const [parsedResume, setParsedResume] = useState<any>(null);
  const [stats, setStats] = useState<any>({});
  const [health, setHealth] = useState<any>(null);
  const [applications, setApplications] = useState<any[]>([]);
  const [applicationStats, setApplicationStats] = useState<any>({});
  const [jobApplicationData, setJobApplicationData] = useState<any>(null);
  const [overdueFollowUps, setOverdueFollowUps] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  // Load resume + application-stat data for the given profile (active dependents).
  const loadProfileDependents = async (profileId: string | null) => {
    let resumeList: any[] = [];
    let appStats: any = {};
    if (profileId) {
      try {
        const resumesRes = await apiService.getResumes(profileId);
        resumeList = resumesRes.data || [];
      } catch (e) {
        // Resumes may not exist yet
      }
      try {
        const res = await apiService.getApplicationStats(profileId);
        appStats = res.data || {};
      } catch (e) {
        // Application stats may not exist yet
      }
    }
    setResumes(resumeList);
    setApplicationStats(appStats);
    return { resumeList, appStats };
  };

  // When the active profile changes, refresh dependent state. On mount the
  // profiles list is empty so this is skipped; fetchData loads it initially.
  useEffect(() => {
    if (profiles.length === 0) return;
    loadProfileDependents(activeProfileId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeProfileId]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [profileRes, healthRes, statsRes] = await Promise.allSettled([
        apiService.getProfiles(),
        apiService.getHealth(),
        apiService.getJobStats(),
      ]);

      // Extract profile data early for consistency
      let profileDataList: any[] = [];
      let profileTotal = 0;

      if (profileRes.status === 'fulfilled') {
        const data = profileRes.value.data;
        profileDataList = Array.isArray(data) ? data : [data || {}];
        registerProfiles(profileDataList);
        setProfile(data[0] || data);
        profileTotal = profileDataList.length;
      }

      if (healthRes.status === 'fulfilled') {
        setHealth(healthRes.value.data);
      }

      // Validate the stored active profile against the real profile list.
      // Invalid or missing selections are cleared - never silently fall back to the first profile.
      if (activeProfileId && !profileDataList.some((p) => p?.id === activeProfileId)) {
        clearActiveProfileId();
      }

      // Load dependents for the active profile (resumes + application stats)
      const { resumeList, appStats } = await loadProfileDependents(activeProfileId);

      // Fetch job stats from the API
      let jobStats: any = {};
      if (statsRes.status === 'fulfilled') {
        jobStats = statsRes.value.data || {};
      }

      setStats({
        profiles: { total: profileTotal },
        resumes: { total: resumeList.length },
        applications: appStats,
        jobs: { matched: jobStats.matched_jobs ?? 0 },
        jobStats: jobStats
      });
    } catch (err: any) {
      console.error('Error fetching data:', err);
      setError(err?.message || 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  };

  const uploadResume = async (formData: FormData) => {
    const response = await apiService.uploadResume(formData);
    await fetchData();
    return response.data;
  };

  const parseResume = async (resumeId: string) => {
    const response = await apiService.parseResume(resumeId);
    setParsedResume(response.data);
    return response.data;
  };

  const analyzeResume = async (resumeId: string) => {
    const response = await apiService.analyzeResume(resumeId);
    return response;
  };

  const atsAnalysis = async (resumeId: string) => {
    const response = await apiService.atsAnalysis(resumeId);
    return response;
  };

  const matchResumeToJob = async (resumeId: string, jobId: string) => {
    const response = await apiService.matchResumeToJob(resumeId, jobId);
    return response;
  };

  const getParsedResume = async (resumeId: string) => {
    const response = await apiService.getParsedResume(resumeId);
    return response;
  };

  const setMasterResume = async (resumeId: string) => {
    const response = await apiService.setMasterResume(resumeId);
    await fetchData();
    return response.data;
  };

  // Active profile management
  const setActiveProfile = (id: string | null) => {
    if (id && profiles.length > 0 && !profiles.some((p) => p?.id === id)) {
      console.warn('setActiveProfile: unknown profile id ignored', id);
      return;
    }
    setActiveProfileId(id);
  };

  const clearActiveProfile = () => {
    clearActiveProfileId();
  };

  // Profile management methods
  const createProfile = async (data: any) => {
    const response = await apiService.createProfile(data);
    await fetchData();
    return response.data;
  };

  const updateProfile = async (id: string, data: any) => {
    const response = await apiService.updateProfile(id, data);
    await fetchData();
    return response.data;
  };

  // Application methods
  const fetchApplications = async (params?: any) => {
    const response = await apiService.getApplications(params);
    setApplications(response.data || []);
    return response.data;
  };

  const fetchApplicationStats = async (userId: string) => {
    const response = await apiService.getApplicationStats(userId);
    setApplicationStats(response.data || {});
    return response.data;
  };

  const createApplication = async (data: any) => {
    const response = await apiService.createApplication(data);
    await fetchData();
    return response.data;
  };

  const updateApplicationStatus = async (id: string, status: string) => {
    const response = await apiService.updateApplicationStatus(id, status);
    await fetchData();
    return response.data;
  };

  const deleteApplication = async (id: string) => {
    await apiService.deleteApplication(id);
    await fetchData();
    return { success: true };
  };

  // Milestone 8: Application Preparation & Approval
  const setReadyForApproval = async (id: string, notes?: string, resumeId?: string, coverLetterId?: string) => {
    const response = await apiService.setReadyForApproval(id, notes, resumeId, coverLetterId);
    await fetchData();
    return response.data;
  };

  const approveApplication = async (id: string) => {
    const response = await apiService.approveApplication(id);
    await fetchData();
    return response.data;
  };

  const confirmSubmission = async (id: string) => {
    const response = await apiService.confirmSubmission(id);
    await fetchData();
    return response.data;
  };

  const createFollowUp = async (applicationId: string, scheduledFor: string, notes?: string) => {
    const response = await apiService.createFollowUp(applicationId, scheduledFor, notes);
    return response.data;
  };

  const getOverdueFollowUps = async (applicationId: string) => {
    const response = await apiService.getOverdueFollowUps(applicationId);
    setOverdueFollowUps(response.data);
    return response.data;
  };

  const getJobApplicationData = async (applicationId: string) => {
    const response = await apiService.getJobApplicationData(applicationId);
    setJobApplicationData(response.data);
    return response.data;
  };

  // Milestone 8: Cover Letter Generation
  const generateCoverLetter = async (resumeId: string, jobId: string) => {
    const response = await apiService.generateCoverLetter(resumeId, jobId);
    return response.data;
  };

  // Milestone 8: Tailored Resume Generation
  const generateTailoredResume = async (resumeId: string, jobId: string) => {
    const response = await apiService.generateTailoredResume(resumeId, jobId);
    return response.data;
  };

  // Resume Optimization
  const optimizeResume = async (resumeId: string, jobId?: string) => {
    const response = await apiService.optimizeResume(resumeId, jobId);
    return response.data;
  };

  const tailorResume = async (resumeId: string, jobId: string) => {
    const response = await apiService.tailorResume(resumeId, jobId);
    return response.data;
  };

  const getResumeVersions = async (resumeId: string) => {
    const response = await apiService.getResumeVersions(resumeId);
    return response.data;
  };

  const createResumeVersion = async (resumeId: string, data: any) => {
    const response = await apiService.createResumeVersion(resumeId, data);
    return response.data;
  };

  const restoreResumeVersion = async (resumeId: string, versionId: string) => {
    const response = await apiService.restoreResumeVersion(resumeId, versionId);
    return response.data;
  };

  const suggestionAction = async (suggestionId: string, action: string) => {
    const response = await apiService.suggestionAction(suggestionId, action);
    return response.data;
  };

  const getJobs = async (params?: any) => {
    const response = await apiService.getJobs(params);
    return response.data;
  };

  const saveJob = async (jobId: string) => {
    const response = await apiService.saveJob(jobId);
    return response.data;
  };

  const unsaveJob = async (jobId: string) => {
    const response = await apiService.unsaveJob(jobId);
    return response.data;
  };

  const matchJobs = async (params?: any) => {
    const response = await apiService.matchJobs(params);
    return response.data;
  };

  const getJobFacets = async () => {
    const response = await apiService.getJobFacets();
    return response.data;
  };

  return {
    profile,
    profiles,
    activeProfileId,
    activeProfile: profiles.find((p) => p?.id === activeProfileId) || null,
    setActiveProfile,
    clearActiveProfile,
    resume,
    resumes,
    parsedResume,
    setParsedResume,
    stats,
    health,
    applications,
    applicationStats,
    jobApplicationData,
    overdueFollowUps,
    loading,
    error,
    refetch: fetchData,
    uploadResume,
    parseResume,
    analyzeResume,
    atsAnalysis,
    matchResumeToJob,
    getParsedResume,
    setMasterResume,
    fetchApplications,
    fetchApplicationStats,
    createApplication,
    updateApplicationStatus,
    deleteApplication,
    setReadyForApproval,
    approveApplication,
    confirmSubmission,
    createFollowUp,
    getOverdueFollowUps,
    getJobApplicationData,
    generateCoverLetter,
    generateTailoredResume,
    getJobs,
    saveJob,
    unsaveJob,
    matchJobs,
    getJobFacets,
    optimizeResume,
    tailorResume,
    getResumeVersions,
    createResumeVersion,
    restoreResumeVersion,
    suggestionAction,
    createProfile,
    updateProfile,
    profileCount: profiles?.length ?? 0,
  };
}

export default useApi;
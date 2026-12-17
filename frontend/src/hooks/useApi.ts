import { useState, useEffect } from 'react';
import { apiService } from '../api';

export function useApi() {
  const [profile, setProfile] = useState<any>(null);
  const [profiles, setProfiles] = useState<any[]>([]);
  const [resume, setResume] = useState<any>(null);
  const [resumes, setResumes] = useState<any[]>([]);
  const [stats, setStats] = useState<any>({});
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [profileRes, healthRes] = await Promise.allSettled([
        apiService.getProfile(),
        apiService.getHealth()
      ]);

      if (profileRes.status === 'fulfilled') {
        const data = profileRes.value.data;
        setProfiles(Array.isArray(data) ? data : [data]);
        setProfile(data[0] || data);
      }

      if (healthRes.status === 'fulfilled') {
        setHealth(healthRes.value.data);
      }

      // Set mock stats for now
      setStats({
        profiles: { total: profiles.length },
        resumes: { total: resumes.length },
        applications: { total: 0 },
        jobs: { matched: 0 }
      });
    } catch (err) {
      console.error('Error fetching data:', err);
      setError(err.message || 'Failed to fetch data');
    } finally {
      setLoading(false);
    }
  };

  const uploadResume = async (formData: FormData) => {
    const response = await apiService.uploadResume(formData);
    await fetchData();
    return response.data;
  };

  return {
    profile,
    profiles,
    resume,
    resumes,
    stats,
    health,
    loading,
    error,
    refetch: fetchData,
    uploadResume,
  };
}

export default useApi;

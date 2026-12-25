import React, { useState, useEffect, useCallback } from 'react';
import { Briefcase, Filter, Check } from 'lucide-react';
import { apiService } from '../api';

interface JobFilters {
  query: string;
  location: string;
  employmentType: 'any' | 'internship' | 'entry-level' | '0-1 years' | '1-2 years' | '2-5 years' | '5+';
  workArrangement: 'any' | 'remote' | 'on-site' | 'hybrid';
  remoteOnly: boolean;
}

interface JobCard {
  id: string;
  title: string;
  company: string;
  location: string | null;
  employmentType: string | null;
  source: string | null;
  description: string | null;
  salaryRange: string | null;
  postedAt: string | null;
  isSaved: boolean;
  url?: string;
}

const applyFilters = (filters: JobFilters, page: number, savedJobIds: Set<string>) => {
  const params = new URLSearchParams();
  if (filters.query) params.append('query', filters.query);
  if (filters.location) params.append('location', filters.location);
  if (filters.employmentType && filters.employmentType !== 'any')
    params.append('employment_type', filters.employmentType);
  if (filters.workArrangement && filters.workArrangement !== 'any')
    params.append('work_arrangement', filters.workArrangement);
  if (filters.remoteOnly) params.append('remote_only', 'true');
  if (page > 1) params.append('offset', String((page - 1) * 20));

  return apiService.getJobs(Object.fromEntries(params.entries()));
};

export default function Jobs() {
  // State initialization
  const [jobs, setJobs] = useState<JobCard[]>([]);
  const [filters, setFilters] = useState<JobFilters>({
    query: '',
    location: '',
    employmentType: 'any',
    workArrangement: 'any',
    remoteOnly: false,
  });
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedJobIds, setSavedJobIds] = useState<Set<string>>(new Set());

  // Apply filters
  useEffect(() => {
    setLoading(true);
    setError(null);

    const params = new URLSearchParams();
    if (filters.query) params.append('query', filters.query);
    if (filters.location) params.append('location', filters.location);
    if (filters.employmentType && filters.employmentType !== 'any')
      params.append('employment_type', filters.employmentType);
    if (filters.workArrangement && filters.workArrangement !== 'any')
      params.append('work_arrangement', filters.workArrangement);
    if (filters.remoteOnly) params.append('remote_only', 'true');
    if (page > 1) params.append('offset', String((page - 1) * 20));

    apiService
      .getJobs(Object.fromEntries(params.entries()))
      .then((response: any) => {
        const data = response?.data || response || { jobs: [], total: 0 };
        const jobsList = Array.isArray(data) ? data : (data?.jobs || []);

        setJobs(jobsList.map((job: any) => ({
          id: job.id,
          title: job.title,
          company: job.company_name,
          location: job.location || null,
          employmentType: job.employment_type || null,
          source: job.source_name || null,
          description: job.description || null,
          salaryRange: job.salary_range ? `${job.salary_min}-${job.salary_max}` : null,
          postedAt: job.posted_at?.toString() || null,
          isSaved: savedJobIds.has(job.id),
        })));
        setHasMore((jobsList.length >= 20));
      })
      .catch((err: any) => {
        setError(err?.response?.data?.detail || err?.message || 'Failed to fetch jobs');
      })
      .finally(() => setLoading(false));
  }, [filters, page, savedJobIds]);

  // Toggle save job
  const toggleSave = async (jobId: string) => {
    setError(null);
    try {
      if (savedJobIds.has(jobId)) {
        await apiService.unsaveJob(jobId);
        setSavedJobIds(prev => {
          const newSet = new Set(prev);
          newSet.delete(jobId);
          return newSet;
        });
      } else {
        await apiService.saveJob(jobId);
        setSavedJobIds(prev => new Set(prev.add(jobId)));
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to save job');
    }
  };

  // Clear all filters
  const clearFilters = useCallback(() => {
    setFilters({
      query: '',
      location: '',
      employmentType: 'any',
      workArrangement: 'any',
      remoteOnly: false,
    });
    setPage(1);
    setHasMore(true);
    setJobs([]);
    setError(null);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Job Discovery</h1>
        <p className="text-muted-foreground mt-1">
          Find internships, entry-level jobs, and freelance opportunities
        </p>
      </div>

      {/* Filters Section */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <h3 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
          <Filter className="h-5 w-5" />
          Filters
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <input
            type="text"
            placeholder="Search keywords..."
            value={filters.query}
            onChange={(e) => setFilters({ ...filters, query: e.target.value })}
            className="bg-background border border-border rounded-lg p-3"
          />
          <select
            value={filters.location}
            onChange={(e) => setFilters({ ...filters, location: e.target.value })}
            className="bg-background border border-border rounded-lg p-3"
          >
            <option value="">Any Location</option>
            <option value="Remote">Remote</option>
            <option value="On-site">On-site</option>
            <option value="Hybrid">Hybrid</option>
          </select>

          <select
            value={filters.employmentType}
            onChange={(e) => setFilters({ ...filters, employmentType: e.target.value as any })}
            className="bg-background border border-border rounded-lg p-3"
          >
            <option value="any">Any Job Type</option>
            <option value="internship">Internship</option>
            <option value="entry-level">Entry-level</option>
            <option value="0-1 years">0-1 years</option>
            <option value="1-2 years">1-2 years</option>
            <option value="2-5 years">2-5 years</option>
            <option value="5+">5+</option>
          </select>

          <select
            value={filters.workArrangement}
            onChange={(e) => setFilters({ ...filters, workArrangement: e.target.value as any })}
            className="bg-background border border-border rounded-lg p-3"
          >
            <option value="any">Any Work Arrangement</option>
            <option value="remote">Remote</option>
            <option value="on-site">On-site</option>
            <option value="hybrid">Hybrid</option>
          </select>

          <label className="flex items-center gap-2 bg-background border border-border rounded-lg p-3">
            <input
              type="checkbox"
              checked={filters.remoteOnly}
              onChange={(e) => setFilters({ ...filters, remoteOnly: e.target.checked })}
              className="rounded border-border"
            />
            <span>Remote only</span>
          </label>

          <button
            onClick={() => setPage(1)}
            className="bg-primary text-white rounded-lg px-4 py-2 hover:bg-primary/90 transition-colors"
          >
            Apply Filters
          </button>

          <button
            onClick={clearFilters}
            className="bg-surface border border-border text-foreground rounded-lg px-4 py-2 hover:bg-background transition-colors"
          >
            Clear
          </button>
        </div>
      </div>

      {/* Loading/Error States */}
      {loading && (
        <div className="text-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto"></div>
          <p className="text-muted-foreground mt-2">Loading jobs...</p>
        </div>
      )}

      {error && (
        <div className="bg-destructive/10 border border-destructive rounded-lg p-4 text-destructive">
          {error}
        </div>
      )}

      {/* Job Cards */}
      {!loading && jobs.length === 0 && (
        <div className="bg-surface border border-border rounded-xl p-6 text-center">
          <Briefcase className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <h4 className="text-lg font-medium text-foreground mb-2">No Jobs Found</h4>
          <p className="text-muted-foreground mb-4">
            Try adjusting your filters or check back later for new opportunities.
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {jobs.map((job) => (
          <div key={job.id} className="bg-surface border border-border rounded-xl p-4">
            <div className="flex justify-between items-start mb-2">
              <h4 className="font-semibold text-foreground">{job.title}</h4>
              {job.isSaved && <Check className="h-4 w-4 text-green-500" />}
            </div>
            <p className="text-sm text-muted-foreground mb-2">{job.company}</p>
            <p className="text-xs text-muted-foreground mb-3">{job.location}</p>
            <div className="flex gap-2">
              <button
                onClick={() => toggleSave(job.id)}
                className="flex-1 text-center text-sm py-1 px-2 rounded border border-border hover:bg-background transition-colors"
              >
                {job.isSaved ? 'Saved' : 'Save'}
              </button>
              <a
                href={job.url || '#'}
                target="_blank"
                rel="noopener noreferrer"
                className="flex-1 text-center text-sm py-1 px-2 rounded bg-primary text-white hover:bg-primary/90 transition-colors"
              >
                View
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* Load More */}
      {hasMore && !loading && jobs.length > 0 && (
        <div className="text-center py-4">
          <button
            onClick={() => setPage(p => p + 1)}
            className="px-4 py-2 rounded-lg border border-border hover:bg-background transition-colors"
          >
            Load More
          </button>
        </div>
      )}
    </div>
  );
}
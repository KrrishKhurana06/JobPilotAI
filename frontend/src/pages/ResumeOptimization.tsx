import React, { useState, useEffect } from 'react';
import { useApi } from '../hooks/useApi';
import { Link } from 'react-router-dom';

interface OptimizationSuggestion {
  suggestion_id: string;
  section: string;
  category: string;
  original: string;
  suggested: string;
  explanation: string;
  job_requirement?: string | null;
  confidence: number;
  no_fabrication: boolean;
  status?: string;
}

interface OptimizationResponse {
  resume_id: string;
  job_id?: string | null;
  generated_at: string;
  optimization_type: string;
  no_fabrication: boolean;
  suggestions: OptimizationSuggestion[];
  total_suggestions: number;
  categories: Record<string, number>;
  target_job?: string | null;
  disclaimer: string;
}

interface JobListing {
  id: string;
  title: string;
  company_name: string;
}

export default function ResumeOptimization() {
  const {
    resumes,
    loading,
    optimizeResume,
    tailorResume,
    getJobs,
    suggestionAction,
    activeProfileId,
  } = useApi();

  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [optimizationResult, setOptimizationResult] = useState<OptimizationResponse | null>(null);
  const [jobs, setJobs] = useState<JobListing[]>([]);
  const [optimizing, setOptimizing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (resumes && resumes.length > 0 && !selectedResumeId) {
      setSelectedResumeId(resumes[0].id);
    }
  }, [resumes, selectedResumeId]);

  useEffect(() => {
    if (activeProfileId) {
      getJobs({ user_id: activeProfileId })
        .then((data: any) => setJobs(data?.jobs || data || []))
        .catch(() => {
          // Jobs may not be available; continue without job list
        });
    }
  }, [activeProfileId, getJobs]);

  const handleOptimize = async () => {
    if (!selectedResumeId) return;
    setError(null);
    setOptimizing(true);
    try {
      const result = await optimizeResume(selectedResumeId, selectedJobId || undefined);
      setOptimizationResult(result);
    } catch (err: any) {
      setError(`Optimization failed: ${err?.message || err}`);
    } finally {
      setOptimizing(false);
    }
  };

  const handleTailor = async () => {
    if (!selectedResumeId || !selectedJobId) return;
    setError(null);
    setOptimizing(true);
    try {
      const result = await tailorResume(selectedResumeId, selectedJobId);
      setOptimizationResult({
        resume_id: selectedResumeId,
        job_id: selectedJobId,
        generated_at: result.generated_at,
        optimization_type: 'job_tailored',
        no_fabrication: result.no_fabrication,
        suggestions: [],
        total_suggestions: 0,
        categories: {},
        target_job: result.job_title,
        disclaimer: 'Tailored resume generated from existing content only — no facts invented.',
      });
    } catch (err: any) {
      setError(`Tailoring failed: ${err?.message || err}`);
    } finally {
      setOptimizing(false);
    }
  };

  const handleSuggestionAction = async (suggestionId: string, action: string) => {
    setError(null);
    try {
      await suggestionAction(suggestionId, action);
      setOptimizationResult((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          suggestions: prev.suggestions.map((s) =>
            s.suggestion_id === suggestionId ? { ...s, status: action } : s
          ),
        };
      });
    } catch (err: any) {
      setError(`Action failed: ${err?.message || err}`);
    }
  };

  if (!resumes || resumes.length === 0) {
    return (
      <div className="space-y-6 p-6 max-w-4xl mx-auto">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold text-foreground">Resume Optimization</h1>
          <p className="text-muted-foreground">AI-powered resume optimization, tailoring, and version management</p>
        </div>
        <div className="bg-surface border border-border rounded-xl p-12 text-center">
          <p className="text-muted-foreground">No resumes uploaded yet. Please upload a resume first.</p>
        </div>
      </div>
    );
  }

  const selectedResume = resumes.find((r: any) => r.id === selectedResumeId);

  return (
    <div className="space-y-6 p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Resume Optimization</h1>
          <p className="text-muted-foreground mt-1">
            Generate optimization suggestions, tailor for specific jobs, and manage resume versions
          </p>
        </div>
        <Link
          to="/resumes/analysis"
          className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border hover:bg-surface transition-colors"
        >
          ← Back to Analysis
        </Link>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200">
          <p className="text-red-700 text-sm">{error}</p>
        </div>
      )}

      {/* Resume & Job Selection */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Select Resume:</label>
            <select
              value={selectedResumeId || ""}
              onChange={(e) => {
                setSelectedResumeId(e.target.value);
                setOptimizationResult(null);
              }}
              className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            >
              {resumes.map((r: any) => (
                <option key={r.id} value={r.id}>
                  {r.title} ({r.file_type?.toUpperCase()})
                </option>
              ))}
            </select>
            {selectedResumeId && (
              <p className="text-xs text-muted-foreground mt-1">
                Selected: {selectedResume?.title}
              </p>
            )}
          </div>
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Target Job (optional):</label>
            <select
              value={selectedJobId || ""}
              onChange={(e) => setSelectedJobId(e.target.value || null)}
              className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="">No specific job</option>
              {jobs.map((j: JobListing) => (
                <option key={j.id} value={j.id}>
                  {j.title} @ {j.company_name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-6 flex gap-3">
          <button
            onClick={handleOptimize}
            disabled={optimizing || !selectedResumeId}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium ${
              optimizing || !selectedResumeId
                ? 'bg-border text-muted-foreground cursor-not-allowed'
                : 'bg-primary text-white hover:bg-primary/90 transition-colors'
            }`}
          >
            {optimizing ? 'Optimizing...' : 'Generate Optimization Suggestions'}
          </button>
          <button
            onClick={handleTailor}
            disabled={optimizing || !selectedResumeId || !selectedJobId}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium ${
              optimizing || !selectedResumeId || !selectedJobId
                ? 'bg-border text-muted-foreground cursor-not-allowed'
                : 'bg-secondary text-white hover:bg-secondary/90 transition-colors'
            }`}
          >
            Tailor for Selected Job
          </button>
        </div>
      </div>

      {/* Optimization Results */}
      {optimizationResult && (
        <div className="space-y-6">
          <div className="bg-surface border border-border rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-semibold text-foreground">
                  Optimization Results
                </h2>
                <p className="text-muted-foreground text-sm">
                  {optimizationResult.total_suggestions} suggestions • {optimizationResult.optimization_type}
                  {optimizationResult.target_job ? ` • Target: ${optimizationResult.target_job}` : ''}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span
                  className={`px-2 py-1 rounded text-xs font-medium ${
                    optimizationResult.no_fabrication
                      ? 'bg-green-50 text-green-700 border border-green-100'
                      : 'bg-amber-50 text-amber-700 border border-amber-100'
                  }`}
                >
                  No Fabrication
                </span>
              </div>
            </div>
            <p className="text-sm italic text-muted-foreground mb-4">
              {optimizationResult.disclaimer}
            </p>

            {/* Categories Summary */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              {Object.entries(optimizationResult.categories).map(([cat, count]) => (
                <div key={cat} className="bg-background p-3 rounded-lg border border-border text-center">
                  <p className="text-xs text-muted-foreground">{cat}</p>
                  <p className="text-xl font-semibold text-foreground">{count}</p>
                </div>
              ))}
              {Object.keys(optimizationResult.categories).length === 0 && (
                <div className="bg-background p-3 rounded-lg border border-border text-center">
                  <p className="text-xs text-muted-foreground">Suggestions</p>
                  <p className="text-xl font-semibold text-foreground">
                    {optimizationResult.total_suggestions}
                  </p>
                </div>
              )}
            </div>

            {/* Suggestions List */}
            <h3 className="text-lg font-semibold mb-4">Optimization Suggestions</h3>
            {optimizationResult.suggestions.length === 0 ? (
              <div className="bg-background rounded-lg border border-border p-8 text-center text-muted-foreground">
                No optimization suggestions found. Your resume is already well-structured!
              </div>
            ) : (
              <div className="space-y-4">
                {optimizationResult.suggestions.map((s) => (
                  <div
                    key={s.suggestion_id}
                    className="bg-background border border-border rounded-lg p-4 flex flex-col md:flex-row md:items-center gap-4"
                  >
                    <div className="md:w-1/3 flex flex-col gap-2">
                      <div className="flex items-center gap-2 text-sm">
                        <span
                          className={`px-2 py-0.5 rounded text-xs font-bold ${
                            s.status === 'accepted'
                              ? 'bg-green-100 text-green-700'
                              : s.status === 'rejected'
                                ? 'bg-red-100 text-red-700'
                                : 'bg-border text-muted-foreground'
                          }`}
                        >
                          {s.status || 'pending'}
                        </span>
                        <span className="text-xs text-muted-foreground">
                          {s.category}
                        </span>
                      </div>
                      <div className="font-medium text-foreground">
                        {s.section.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
                      </div>
                      {s.job_requirement && (
                        <div className="text-xs text-blue-600 italic">
                          Job: {s.job_requirement}
                        </div>
                      )}
                    </div>
                    <div className="md:w-2/3 flex flex-col gap-2">
                      <div className="flex justify-between items-start">
                        <div>
                          <div className="text-xs font-medium text-muted-foreground">Original</div>
                          <div className="text-sm text-muted-foreground break-words italic">
                            {s.original}
                          </div>
                        </div>
                      </div>
                      <div className="text-sm text-foreground break-words font-medium mt-2">
                        {s.suggested}
                      </div>
                      <div className="text-xs text-muted-foreground mt-2">
                        {s.explanation}
                      </div>
                    </div>
                    <div className="md:w-1/3 flex justify-end md:justify-start gap-2 mt-4 md:mt-0">
                      {s.status !== 'accepted' && (
                        <button
                          onClick={() => handleSuggestionAction(s.suggestion_id, 'accept')}
                          className="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 transition-colors text-sm font-medium"
                        >
                          Accept
                        </button>
                      )}
                      {s.status !== 'rejected' && (
                        <button
                          onClick={() => handleSuggestionAction(s.suggestion_id, 'reject')}
                          className="px-4 py-2 bg-red-100 text-red-700 rounded hover:bg-red-200 transition-colors text-sm font-medium"
                        >
                          Reject
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {!optimizationResult && !optimizing && (
        <div className="text-center py-20 text-muted-foreground">
          <p>Generate optimization suggestions to see improvement recommendations.</p>
        </div>
      )}
    </div>
  );
}
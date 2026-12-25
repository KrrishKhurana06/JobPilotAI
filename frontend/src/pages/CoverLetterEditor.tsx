import React, { useState, useEffect } from 'react';
import { useApi } from '../hooks/useApi';
import { Link, useParams, useNavigate } from 'react-router-dom';

interface CoverLetterResult {
  id: string;
  resume_id: string;
  job_id: string;
  title: string;
  content: string;
  style: string;
  file_path?: string | null;
  created_at: string;
}

interface JobListing {
  id: string;
  title: string;
  company_name: string;
}

export default function CoverLetterEditor() {
  const {
    generateCoverLetter,
    getJobs,
    resumes,
    activeProfileId,
    loading,
  } = useApi();

  const { resumeId } = useParams<{ resumeId: string }>();
  const navigate = useNavigate();

  const [jobs, setJobs] = useState<JobListing[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [style, setStyle] = useState<'formal' | 'professional' | 'conversational' | 'concise'>('professional');
  const [coverLetter, setCoverLetter] = useState<CoverLetterResult | null>(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);

  const resumeList = resumes || [];

  useEffect(() => {
    if (activeProfileId) {
      getJobs({ user_id: activeProfileId })
        .then((data: any) => setJobs(data?.jobs || data || []))
        .catch(() => {
          // Jobs may not be available
        });
    }
  }, [activeProfileId, getJobs]);

  const handleGenerate = async () => {
    if (!resumeId || !selectedJobId) return;
    setError(null);
    setGenerating(true);
    try {
      const result = await generateCoverLetter(resumeId, selectedJobId);
      setCoverLetter(result.data || result);
      setSaved(result.data?.id || result.id);
      setTimeout(() => setSaved(null), 2000);
    } catch (err: any) {
      setError(`Cover letter generation failed: ${err?.message || err}`);
    } finally {
      setGenerating(false);
    }
  };

  if (!resumeId) {
    return (
      <div className="p-6 max-w-2xl mx-auto">
        <div className="bg-surface border border-border rounded-xl p-12 text-center">
          <h2 className="text-xl font-semibold text-foreground mb-2">Cover Letter Editor</h2>
          <p className="text-muted-foreground">No resume selected.</p>
        </div>
      </div>
    );
  }

  const selectedResume = resumeList.find((r: any) => r.id === resumeId);

  return (
    <div className="space-y-6 p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <Link to="/resumes/analysis" className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border hover:bg-surface transition-colors">
          ← Back to Analysis
        </Link>
        <div className="text-right">
          <h1 className="text-2xl font-bold text-foreground">Cover Letter Editor</h1>
          <p className="text-muted-foreground text-sm">
            Generate and edit cover letters for job applications
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200">
          <p className="text-red-700 text-sm">{error}</p>
        </div>
      )}

      {saved && (
        <div className="p-4 rounded-lg bg-green-50 border border-green-200">
          <p className="text-green-700 text-sm font-medium">Cover letter generated successfully.</p>
        </div>
      )}

      {/* Generation Form */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <h2 className="text-lg font-semibold mb-4">Generate Cover Letter</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Select Resume:</label>
            <div className="text-sm text-foreground">
              {selectedResume?.title || resumeId}
            </div>
          </div>
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Target Job:</label>
            <select
              value={selectedJobId || ""}
              onChange={(e) => setSelectedJobId(e.target.value || null)}
              className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="">Select a job</option>
              {jobs.map((j: JobListing) => (
                <option key={j.id} value={j.id}>
                  {j.title} @ {j.company_name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Style:</label>
            <select
              value={style}
              onChange={(e) => setStyle(e.target.value as any)}
              className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="formal">Formal</option>
              <option value="professional">Professional</option>
              <option value="conversational">Conversational</option>
              <option value="concise">Concise</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              onClick={handleGenerate}
              disabled={generating || !selectedJobId}
              className="w-full px-4 py-2 bg-primary text-white rounded hover:bg-primary/90 transition-colors disabled:opacity-50"
            >
              {generating ? 'Generating...' : 'Generate Cover Letter'}
            </button>
          </div>
        </div>
      </div>

      {/* Cover Letter Preview & Editor */}
      {coverLetter && (
        <div className="bg-surface border border-border rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-xl font-semibold text-foreground mb-1">
                {coverLetter.title || 'Cover Letter'}
              </h2>
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-100">
                  {coverLetter.style}
                </span>
                <span className="ml-2">{new Date(coverLetter.created_at).toLocaleDateString()}</span>
              </div>
            </div>
          </div>
          <div className="prose prose-sm max-w-none border border-border rounded-lg p-4 bg-background">
            {coverLetter.content.split('\n\n').map((para, i) => (
              <p key={i} className="mb-4 text-sm leading-relaxed">
                {para}
              </p>
            ))}
          </div>
          <div className="mt-4 flex gap-2">
            <button
              className="px-4 py-2 bg-secondary text-white rounded hover:bg-secondary/90 transition-colors text-sm font-medium"
            >
              Download PDF
            </button>
            <button
              className="px-4 py-2 bg-border text-muted-foreground rounded hover:bg-surface transition-colors text-sm font-medium"
            >
              Copy to Clipboard
            </button>
          </div>
        </div>
      )}

      {!coverLetter && !generating && (
        <div className="text-center py-20 text-muted-foreground">
          <p>Select a job and generate a cover letter.</p>
        </div>
      )}
    </div>
  );
}
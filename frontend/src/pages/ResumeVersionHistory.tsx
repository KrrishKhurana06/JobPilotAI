import React, { useState, useEffect } from 'react';
import { useApi } from '../hooks/useApi';
import { Link, useParams, useNavigate } from 'react-router-dom';

interface ResumeVersion {
  id: string;
  master_resume_id: string;
  job_id?: string | null;
  name: string;
  version_type: string;
  content: any;
  is_active: boolean;
  created_at: string;
  updated_at?: string | null;
}

export default function ResumeVersionHistory() {
  const {
    getResumeVersions,
    createResumeVersion,
    restoreResumeVersion,
    resumes,
    loading,
  } = useApi();

  const { resumeId } = useParams<{ resumeId: string }>();
  const navigate = useNavigate();

  const [versions, setVersions] = useState<ResumeVersion[]>([]);
  const [loadingVersions, setLoadingVersions] = useState(false);
  const [creatingVersion, setCreatingVersion] = useState(false);
  const [newVersionName, setNewVersionName] = useState('');
  const [newVersionType, setNewVersionType] = useState<'manual' | 'optimized' | 'job_tailored'>('manual');
  const [error, setError] = useState<string | null>(null);
  const [restored, setRestored] = useState<string | null>(null);

  const resumeList = resumes || [];

  useEffect(() => {
    if (resumeId) {
      loadVersions(resumeId);
    }
  }, [resumeId, getResumeVersions]);

  const loadVersions = async (id: string) => {
    setError(null);
    setLoadingVersions(true);
    try {
      const data = await getResumeVersions(id);
      setVersions(data || []);
    } catch (err: any) {
      setError(`Failed to load versions: ${err?.message || err}`);
    } finally {
      setLoadingVersions(false);
    }
  };

  const handleCreateVersion = async () => {
    if (!resumeId || !newVersionName.trim()) return;
    setError(null);
    setCreatingVersion(true);
    try {
      const currentResume = resumeList.find((r: any) => r.id === resumeId);
      const data = await createResumeVersion(resumeId, {
        name: newVersionName.trim(),
        version_type: newVersionType,
        content: currentResume ? {
          title: currentResume.title,
          file_type: currentResume.file_type,
          extracted_text: currentResume.extracted_text,
        } : {},
        is_active: false,
      });
      setVersions((prev) => [...prev, data]);
      setNewVersionName('');
      setNewVersionType('manual');
      await loadVersions(resumeId);
    } catch (err: any) {
      setError(`Failed to create version: ${err?.message || err}`);
    } finally {
      setCreatingVersion(false);
    }
  };

  const handleRestore = async (versionId: string, versionName: string) => {
    setError(null);
    try {
      await restoreResumeVersion(resumeId!, versionId);
      setRestored(versionId);
      setTimeout(() => setRestored(null), 2000);
      await loadVersions(resumeId!);
    } catch (err: any) {
      setError(`Restore failed: ${err?.message || err}`);
    }
  };

  if (!resumeId) {
    return (
      <div className="p-6 max-w-2xl mx-auto">
        <div className="bg-surface border border-border rounded-xl p-12 text-center">
          <h2 className="text-xl font-semibold text-foreground mb-2">Resume Version History</h2>
          <p className="text-muted-foreground">No resume selected.</p>
        </div>
      </div>
    );
  }

  const selectedResume = resumeList.find((r: any) => r.id === resumeId);

  return (
    <div className="space-y-6 p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between">
        <Link to="/resumes/optimization" className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border hover:bg-surface transition-colors">
          ← Back to Optimization
        </Link>
        <div className="text-right">
          <h1 className="text-2xl font-bold text-foreground">Resume Version History</h1>
          <p className="text-muted-foreground text-sm">
            Manage and restore saved versions of your resume
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200">
          <p className="text-red-700 text-sm">{error}</p>
        </div>
      )}

      {restored && (
        <div className="p-4 rounded-lg bg-green-50 border border-green-200">
          <p className="text-green-700 text-sm font-medium">Version restored as active.</p>
        </div>
      )}

      {/* Create New Version */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <h2 className="text-lg font-semibold mb-4">Create New Version</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Version Name:</label>
            <input
              value={newVersionName}
              onChange={(e) => setNewVersionName(e.target.value)}
              placeholder="e.g., Optimized for Software Engineer"
              className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-muted-foreground block mb-2">Version Type:</label>
            <select
              value={newVersionType}
              onChange={(e) => setNewVersionType(e.target.value as any)}
              className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value="manual">Manual</option>
              <option value="optimized">Optimized</option>
              <option value="job_tailored">Job Tailored</option>
            </select>
          </div>
          <div className="flex items-end">
            <button
              onClick={handleCreateVersion}
              disabled={creatingVersion || !newVersionName.trim()}
              className="w-full px-4 py-2 bg-primary text-white rounded hover:bg-primary/90 transition-colors disabled:opacity-50"
            >
              {creatingVersion ? 'Creating...' : 'Create Version'}
            </button>
          </div>
        </div>
      </div>

      {/* Versions List */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <h2 className="text-lg font-semibold mb-4">Saved Versions</h2>
        {loadingVersions ? (
          <div className="p-8 text-center text-muted-foreground">Loading versions...</div>
        ) : versions.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">
            No versions saved yet. Create your first version above.
          </div>
        ) : (
          <div className="space-y-3">
            {versions.map((version) => (
              <div
                key={version.id}
                className="flex items-center justify-between p-3 rounded-lg border border-border bg-background"
              >
                <div className="flex items-center gap-3">
                  <span
                    className={`px-2 py-0.5 rounded text-xs font-bold ${
                      version.is_active
                        ? 'bg-green-100 text-green-700'
                        : 'bg-blue-100 text-blue-700'
                    }`}
                  >
                    {version.is_active ? 'ACTIVE' : version.version_type}
                  </span>
                  <div>
                    <div className="font-medium text-foreground">{version.name}</div>
                    <div className="text-xs text-muted-foreground">
                      {new Date(version.created_at).toLocaleDateString()}
                      {version.updated_at ? ` • Updated ${new Date(version.updated_at).toLocaleDateString()}` : ''}
                    </div>
                  </div>
                </div>
                <div className="flex gap-2">
                  {version.is_active ? (
                    <span className="text-xs text-green-600 font-medium">Active</span>
                  ) : (
                    <button
                      onClick={() => handleRestore(version.id, version.name)}
                      className="text-xs px-3 py-1 bg-blue-100 text-blue-700 rounded hover:bg-blue-200 transition-colors"
                    >
                      Restore
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="text-center py-8">
        <Link to="/resumes/analysis" className="text-sm text-primary hover:underline">
          ← Back to Resume Analysis
        </Link>
      </div>
    </div>
  );
}
import React, { useState, useEffect } from 'react';
import { useApi } from '../hooks/useApi';
import { Link, useParams, useNavigate } from 'react-router-dom';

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

export default function SuggestionEditor() {
  const {
    optimizeResume,
    suggestionAction,
    resumes,
    loading,
  } = useApi();

  const { resumeId } = useParams<{ resumeId: string }>();
  const navigate = useNavigate();

  const [optimizationResult, setOptimizationResult] = useState<OptimizationResponse | null>(null);
  const [editingSuggestion, setEditingSuggestion] = useState<OptimizationSuggestion | null>(null);
  const [manualEdit, setManualEdit] = useState<string>('');
  const [optimizing, setOptimizing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);

  const resumeList = resumes || [];

  useEffect(() => {
    if (resumeId && !optimizationResult) {
      loadOptimization(resumeId);
    }
  }, [resumeId]);

  const loadOptimization = async (id: string) => {
    setError(null);
    setOptimizing(true);
    try {
      const result = await optimizeResume(id, undefined);
      setOptimizationResult(result);
    } catch (err: any) {
      setError(`Failed to load suggestions: ${err?.message || err}`);
    } finally {
      setOptimizing(false);
    }
  };

  const handleAccept = async (suggestion: OptimizationSuggestion) => {
    setError(null);
    try {
      await suggestionAction(suggestion.suggestion_id, 'accept');
      setOptimizationResult((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          suggestions: prev.suggestions.map((s) =>
            s.suggestion_id === suggestion.suggestion_id ? { ...s, status: 'accepted' } : s
          ),
        };
      });
      setSaved(suggestion.suggestion_id);
      setTimeout(() => setSaved(null), 2000);
    } catch (err: any) {
      setError(`Accept failed: ${err?.message || err}`);
    }
  };

  const handleReject = async (suggestion: OptimizationSuggestion) => {
    setError(null);
    try {
      await suggestionAction(suggestion.suggestion_id, 'reject');
      setOptimizationResult((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          suggestions: prev.suggestions.map((s) =>
            s.suggestion_id === suggestion.suggestion_id ? { ...s, status: 'rejected' } : s
          ),
        };
      });
      setSaved(suggestion.suggestion_id);
      setTimeout(() => setSaved(null), 2000);
    } catch (err: any) {
      setError(`Reject failed: ${err?.message || err}`);
    }
  };

  const handleSaveManualEdit = (suggestion: OptimizationSuggestion) => {
    setOptimizationResult((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        suggestions: prev.suggestions.map((s) =>
          s.suggestion_id === suggestion.suggestion_id
            ? { ...s, suggested: manualEdit, status: 'applied' }
            : s
        ),
      };
    });
    setEditingSuggestion(null);
    setManualEdit('');
    setSaved(suggestion.suggestion_id);
    setTimeout(() => setSaved(null), 2000);
  };

  if (!resumeId) {
    return (
      <div className="p-6 max-w-2xl mx-auto">
        <div className="bg-surface border border-border rounded-xl p-12 text-center">
          <h2 className="text-xl font-semibold text-foreground mb-2">Suggestion Editor</h2>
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
          <h1 className="text-2xl font-bold text-foreground">Suggestion Editor</h1>
          <p className="text-muted-foreground text-sm">
            Review, accept, reject, or manually edit optimization suggestions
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
          <p className="text-green-700 text-sm font-medium">Suggestion updated successfully.</p>
        </div>
      )}

      {optimizing ? (
        <div className="bg-surface border border-border rounded-xl p-12 text-center">
          <p className="text-muted-foreground">Loading optimization suggestions...</p>
        </div>
      ) : optimizationResult ? (
        <div className="space-y-6">
          <div className="bg-surface border border-border rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-semibold text-foreground">Optimization Suggestions</h2>
                <p className="text-muted-foreground text-sm">
                  {optimizationResult.total_suggestions} suggestions • {optimizationResult.optimization_type}
                  {optimizationResult.target_job ? ` • Target: ${optimizationResult.target_job}` : ''}
                </p>
              </div>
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
            <p className="text-sm italic text-muted-foreground mb-4">
              {optimizationResult.disclaimer}
            </p>
          </div>

          {optimizationResult.suggestions.length === 0 ? (
            <div className="bg-background rounded-lg border border-border p-8 text-center text-muted-foreground">
              No suggestions to edit.
            </div>
          ) : (
            <div className="space-y-4">
              {optimizationResult.suggestions.map((suggestion) => (
                <div
                  key={suggestion.suggestion_id}
                  className="bg-background border border-border rounded-lg p-4 flex flex-col gap-4"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <span
                        className={`px-2 py-0.5 rounded text-xs font-bold ${
                          suggestion.status === 'accepted'
                            ? 'bg-green-100 text-green-700'
                            : suggestion.status === 'rejected'
                              ? 'bg-red-100 text-red-700'
                              : suggestion.status === 'applied'
                                ? 'bg-blue-100 text-blue-700'
                                : 'bg-border text-muted-foreground'
                        }`}
                      >
                        {suggestion.status || 'pending'}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {suggestion.section} • {suggestion.category}
                      </span>
                      {suggestion.job_requirement && (
                        <span className="text-xs text-blue-600 italic">
                          Job: {suggestion.job_requirement}
                        </span>
                      )}
                    </div>
                    <div className="flex gap-2">
                      {editingSuggestion?.suggestion_id !== suggestion.suggestion_id && suggestion.status !== 'accepted' && (
                        <button
                          onClick={() => handleAccept(suggestion)}
                          className="text-xs px-3 py-1 bg-green-100 text-green-700 rounded hover:bg-green-200 transition-colors"
                        >
                          Accept
                        </button>
                      )}
                      {editingSuggestion?.suggestion_id !== suggestion.suggestion_id && suggestion.status !== 'rejected' && (
                        <button
                          onClick={() => handleReject(suggestion)}
                          className="text-xs px-3 py-1 bg-red-100 text-red-700 rounded hover:bg-red-200 transition-colors"
                        >
                          Reject
                        </button>
                      )}
                      {editingSuggestion?.suggestion_id !== suggestion.suggestion_id && (
                        <button
                          onClick={() => {
                            setEditingSuggestion(suggestion);
                            setManualEdit(suggestion.suggested);
                          }}
                          className="text-xs px-3 py-1 bg-blue-100 text-blue-700 rounded hover:bg-blue-200 transition-colors"
                        >
                          Edit
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <div className="text-xs font-medium text-muted-foreground">Original Content</div>
                      <div className="bg-border rounded-lg p-3 text-sm text-muted-foreground break-words italic border border-border">
                        {suggestion.original}
                      </div>
                    </div>
                    <div className="space-y-2">
                      <div className="text-xs font-medium text-muted-foreground">
                        Suggested Content
                        {editingSuggestion?.suggestion_id === suggestion.suggestion_id && (
                          <span className="text-xs text-blue-600 ml-2">(editing)</span>
                        )}
                      </div>
                      {editingSuggestion?.suggestion_id === suggestion.suggestion_id ? (
                        <div className="flex flex-col gap-2">
                          <textarea
                            value={manualEdit}
                            onChange={(e) => setManualEdit(e.target.value)}
                            rows={4}
                            className="w-full border border-border rounded-lg p-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary font-mono"
                          />
                          <div className="flex gap-2">
                            <button
                              onClick={() => handleSaveManualEdit(suggestion)}
                              disabled={!manualEdit.trim()}
                              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 transition-colors text-sm font-medium disabled:opacity-50"
                            >
                              Save Edit
                            </button>
                            <button
                              onClick={() => {
                                setEditingSuggestion(null);
                                setManualEdit('');
                              }}
                              className="px-4 py-2 bg-border text-muted-foreground rounded hover:bg-border/80 transition-colors text-sm font-medium"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="bg-background rounded-lg p-3 text-sm text-foreground break-words border border-border">
                          {suggestion.suggested}
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="mt-3">
                    <div className="text-xs font-medium text-muted-foreground mb-1">Explanation</div>
                    <div className="text-sm text-muted-foreground break-words">
                      {suggestion.explanation}
                    </div>
                    <div className="text-xs text-gray-500 mt-1">
                      Confidence: {(suggestion.confidence * 100).toFixed(0)}% •
                      {suggestion.no_fabrication ? 'No fabrication' : 'May contain AI-generated content'}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="text-center py-20 text-muted-foreground">
          <p>Loading suggestions...</p>
        </div>
      )}
    </div>
  );
}
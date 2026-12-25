import React, { useState, useEffect } from 'react';
import { useApi } from '../hooks/useApi';

interface AnalysisResult {
  overall_score: number;
  section_scores: Record<string, any>;
  achievements_score: number;
  missing_sections: string[];
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
  readability: Record<string, any>;
  sections_present: number;
  total_sections: number;
}

interface ATSResult {
  ats_score: number;
  rating: string;
  disclaimer: string;
  breakdown: Record<string, any>;
  issues: string[];
  suggestions: string[];
}

interface MatchResult {
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  skill_gaps: string[];
  improvement_recommendations: string[];
  explanation: string[];
  match_breakdown: Record<string, any>;
}

interface ResumeItem {
  id: string;
  title: string;
  file_type: string;
  extracted_text?: string;
}

export default function ResumeAnalysisDashboard() {
  const {
    resumes,
    loading,
    analyzeResume,
    atsAnalysis,
    matchResumeToJob,
    getParsedResume,
  } = useApi();

  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [atsResult, setAtsResult] = useState<ATSResult | null>(null);
  const [matchResult, setMatchResult] = useState<MatchResult | null>(null);
  const [parsedResumeData, setParsedResumeData] = useState<any>(null);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<'analysis' | 'ats' | 'match'>('analysis');

  useEffect(() => {
    if (resumes && resumes.length > 0 && !selectedResumeId) {
      setSelectedResumeId(resumes[0].id);
    }
  }, [resumes, selectedResumeId]);

  const handleAnalyze = async () => {
    if (!selectedResumeId) return;
    try {
      setError(null);
      const [analysisRes, atsRes] = await Promise.all([
        analyzeResume(selectedResumeId),
        atsAnalysis(selectedResumeId),
      ]);
      setAnalysis(analysisRes.data);
      setAtsResult(atsRes.data);
    } catch (err: any) {
      setError(`Analysis failed: ${err?.message || err}`);
    }
  };

  const handleMatch = async () => {
    if (!selectedResumeId || !selectedJobId) return;
    try {
      setError(null);
      const matchRes = await matchResumeToJob(selectedResumeId, selectedJobId);
      setMatchResult(matchRes.data);
    } catch (err: any) {
      setError(`Job matching failed: ${err?.message || err}`);
    }
  };

  const handleParse = async () => {
    if (!selectedResumeId) return;
    try {
      const parsed = await getParsedResume(selectedResumeId);
      setParsedResumeData(parsed.data);
    } catch (err: any) {
      setError(`Parse failed: ${err?.message || err}`);
    }
  };

  const sectionColor = (score: number) => {
    if (score >= 0.8) return 'text-green-600';
    if (score >= 0.6) return 'text-yellow-600';
    return 'text-red-600';
  };

  if (!resumes || resumes.length === 0) {
    return (
      <div className="space-y-6 p-6">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold text-foreground">Resume Analysis Dashboard</h1>
          <p className="text-muted-foreground">Analyze your resume quality, ATS compatibility, and job fit</p>
        </div>
        <div className="bg-surface border border-border rounded-xl p-12 text-center">
          <p className="text-muted-foreground">No resumes uploaded yet. Please upload a resume first.</p>
        </div>
      </div>
    );
  }

  const selectedResume = resumes.find((r: ResumeItem) => r.id === selectedResumeId);

  return (
    <div className="space-y-6 p-6 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Resume Analysis Dashboard</h1>
          <p className="text-muted-foreground mt-1">
            Analyze resume quality, ATS compatibility, and job match scores
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleAnalyze}
            disabled={loading || !selectedResumeId}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg ${
              loading || !selectedResumeId
                ? 'bg-border text-muted-foreground'
                : 'bg-primary text-white hover:bg-primary/90'
            }`}
          >
            {loading ? 'Analyzing...' : 'Run Analysis'}
          </button>
          <button
            onClick={handleParse}
            disabled={loading || !selectedResumeId}
            className="flex items-center gap-2 px-4 py-2 bg-secondary text-white rounded-lg hover:bg-secondary/90 transition-colors"
          >
            View Parsed Data
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200">
          <p className="text-red-700 text-sm">{error}</p>
        </div>
      )}

      {/* Resume Selector */}
      <div className="bg-surface border border-border rounded-lg p-4 flex items-center gap-4">
        <span className="text-sm font-medium text-muted-foreground">Select Resume:</span>
        <select
          value={selectedResumeId || ""}
          onChange={(e) => {
            setSelectedResumeId(e.target.value);
            setAnalysis(null);
            setAtsResult(null);
            setMatchResult(null);
          }}
          className="bg-background border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
        >
          {resumes.map((r: ResumeItem) => (
            <option key={r.id} value={r.id}>
              {r.title} ({r.file_type?.toUpperCase()})
            </option>
          ))}
        </select>
        {selectedResumeId && (
          <span className="text-sm text-muted-foreground">
            Selected: {selectedResume?.title}
          </span>
        )}
      </div>

      {/* Job Match Selection */}
      <div className="bg-surface border border-border rounded-lg p-4">
        <h3 className="text-lg font-semibold mb-3">Job Matching</h3>
        <label className="text-sm text-muted-foreground block mb-2">Job ID:</label>
        <input
          type="text"
          placeholder="Enter Job ID"
          value={selectedJobId || ""}
          onChange={(e) => setSelectedJobId(e.target.value || null)}
          className="w-full border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
        />
        <button
          onClick={handleMatch}
          disabled={!selectedResumeId || !selectedJobId || loading}
          className="mt-4 w-full px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50"
        >
          Match with Job
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-6 border-b border-border mb-6">
        {(['analysis', 'ats', 'match'] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`py-3 text-sm font-medium border-b-2 ${
              activeTab === tab
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-muted-foreground'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* Analysis Tab */}
      {activeTab === 'analysis' && analysis && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Overall Score */}
          <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-semibold text-foreground">Overall Resume Score</h2>
                <p className="text-muted-foreground text-sm">Section-weighted quality assessment</p>
              </div>
              <div className="text-3xl font-bold text-primary">{analysis.overall_score}/100</div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {[analysis.sections_present, analysis.total_sections, analysis.achievements_score.toFixed(1), analysis.readability.word_count || 0].map((val, i) => (
                <div key={i} className="bg-background p-4 rounded-lg border border-border">
                  <p className="text-xs text-muted-foreground mb-1">
                    {i === 0 ? 'Sections Present' : i === 1 ? 'Total Sections' : i === 2 ? 'Achievements' : 'Word Count'}
                  </p>
                  <p className="text-2xl font-semibold text-foreground">{val}</p>
                  {i === 1 && <p className="text-xs text-muted-foreground">{analysis.sections_present}/{analysis.total_sections}</p>}
                </div>
              ))}
            </div>
          </div>

          {/* Section Scores Bar Chart (CSS) */}
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Section Scores</h3>
            <div className="space-y-3">
              {Object.entries(analysis.section_scores).map(([name, data]: [string, any]) => {
                const pct = Math.round(data.score * 100);
                return (
                  <div key={name} className="flex flex-col gap-1">
                    <div className="flex justify-between text-sm">
                      <span className="text-muted-foreground">{name.replace(/_/g, ' ')}</span>
                      <span className={`${sectionColor(data.score)} font-medium`}>{pct}%</span>
                    </div>
                    <div className="w-full h-2 bg-border rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-primary-400 to-accent-400"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Strengths & Weaknesses */}
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Strengths</h3>
            <ul className="space-y-2 text-sm">
              {analysis.strengths.map((s, i) => (
                <li key={i} className="flex items-start gap-2 text-green-700">
                  <span className="text-xs font-bold">✓</span>
                  {s}
                </li>
              ))}
              {analysis.strengths.length === 0 && <p className="text-muted-foreground text-sm">None identified</p>}
            </ul>
          </div>
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Weaknesses</h3>
            <ul className="space-y-2 text-sm">
              {analysis.weaknesses.map((w, i) => (
                <li key={i} className="flex items-start gap-2 text-red-700">
                  <span className="text-xs font-bold">!</span>
                  {w}
                </li>
              ))}
              {analysis.weaknesses.length === 0 && <p className="text-muted-foreground text-sm">None identified</p>}
            </ul>
          </div>

          {/* Missing Sections */}
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Missing Sections</h3>
            <ul className="space-y-2 text-sm">
              {analysis.missing_sections.map((s, i) => (
                <li key={i} className="flex items-center gap-2 text-yellow-700">
                  <span className="text-xs font-bold">-</span>
                  {s.replace(/_/g, ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())}
                </li>
              ))}
              {analysis.missing_sections.length === 0 && <p className="text-muted-foreground text-sm">All core sections present</p>}
            </ul>
          </div>

          {/* Recommendations */}
          <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Improvement Recommendations</h3>
            <ol className="space-y-3 text-sm">
              {analysis.recommendations.map((r, i) => (
                <li key={i} className="flex items-start gap-2 text-blue-700">
                  <span className="text-xs font-bold">{i + 1}</span>
                  {r}
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}

      {/* ATS Tab */}
      {activeTab === 'ats' && atsResult && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* ATS Score */}
          <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-semibold text-foreground">ATS Compatibility</h2>
                <p className="text-muted-foreground text-sm">Applicant Tracking System optimization</p>
              </div>
              <div className="text-3xl font-bold">
                <span className={atsResult.ats_score >= 70 ? 'text-green-600' : atsResult.ats_score >= 50 ? 'text-yellow-600' : 'text-red-600'}>
                  {atsResult.ats_score}
                </span>
                <span className="text-sm text-muted-foreground ml-2">/ 100</span>
              </div>
            </div>
            <p className="text-sm text-muted-foreground mb-4">{atsResult.rating}</p>
            <p className="text-sm italic">{atsResult?.disclaimer}</p>
          </div>

          {/* Breakdown cards */}
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Section Headings</h3>
            <div className="space-y-2 text-sm">
              <p className="text-muted-foreground">{atsResult.breakdown.section_headings.score?.toFixed(1)}/100</p>
              <ul className="list-disc list-inside text-sm">
                {atsResult.breakdown.section_headings.passed.map((p: string) => (
                  <li key={p} className="text-green-700">{p}</li>
                ))}
                {atsResult.breakdown.section_headings.issues.map((i: string) => (
                  <li key={i} className="text-red-700">{i}</li>
                ))}
              </ul>
            </div>
          </div>
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Bullet Quality</h3>
            <div className="space-y-2 text-sm">
              <p className="text-muted-foreground">{atsResult.breakdown.bullet_quality.score?.toFixed(1)}/100</p>
              <p className="text-sm text-muted-foreground mb-2">
                {atsResult.breakdown.bullet_quality.action_verb_count}/{atsResult.breakdown.bullet_quality.total_bullets} action verbs
              </p>
              <p className="text-sm text-muted-foreground mb-2">
                {atsResult.breakdown.bullet_quality.metric_bullet_count}/{atsResult.breakdown.bullet_quality.total_bullets} metrics
              </p>
              {atsResult.breakdown.bullet_quality.issues.map((i: string) => (
                <p key={i} className="text-red-700 text-sm">{i}</p>
              ))}
            </div>
          </div>

          <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Suggestions</h3>
            <ul className="space-y-2 text-sm">
              {atsResult.suggestions.map((s, i) => (
                <li key={i} className="flex items-start gap-2 text-blue-700">
                  <span className="text-xs font-bold">→</span>
                  {s}
                </li>
              ))}
              {atsResult.suggestions.length === 0 && <p className="text-muted-foreground text-sm">No suggestions</p>}
            </ul>
          </div>
        </div>
      )}

      {/* Match Tab */}
      {activeTab === 'match' && matchResult && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-semibold text-foreground">Job Match Score</h2>
                <p className="text-muted-foreground text-sm">{matchResult.match_score}/100 match with job</p>
              </div>
              <div className="text-3xl font-bold text-primary">{matchResult.match_score}%</div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
              {Object.entries(matchResult.match_breakdown).map(([key, val]) => (
                <div key={key} className="bg-background p-3 rounded-lg border border-border text-center">
                  <p className="text-xs text-muted-foreground">{key.charAt(0).toUpperCase() + key.slice(1)}</p>
                  <p className="text-xl font-semibold">{val}%</p>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Matched Skills</h3>
            <div className="flex flex-wrap gap-2">
              {matchResult.matched_skills.map((s, i) => (
                <span key={i} className="px-2 py-1 bg-green-100 text-green-700 rounded text-xs font-medium">{s}</span>
              ))}
              {matchResult.matched_skills.length === 0 && <p className="text-muted-foreground text-sm">None matched</p>}
            </div>
          </div>
          <div className="bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Missing Skills</h3>
            <div className="flex flex-wrap gap-2">
              {matchResult.missing_skills.map((s, i) => (
                <span key={i} className="px-2 py-1 bg-red-100 text-red-700 rounded text-xs font-medium">{s}</span>
              ))}
              {matchResult.missing_skills.length === 0 && <p className="text-muted-foreground text-sm">No missing skills</p>}
            </div>
          </div>
          <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6">
            <h3 className="text-lg font-semibold mb-4">Improvement Recommendations</h3>
            <ul className="space-y-2 text-sm">
              {matchResult.improvement_recommendations.map((r, i) => (
                <li key={i} className="flex items-start gap-2 text-blue-700">
                  <span className="text-xs font-bold">{i + 1}</span>
                  {r}
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
      {activeTab === 'match' && !matchResult && selectedResumeId && !selectedJobId && (
        <div className="text-center py-20 text-muted-foreground">
          <p>Enter a Job ID and click "Match with Job" to see match results.</p>
        </div>
      )}
    </div>
  );
}

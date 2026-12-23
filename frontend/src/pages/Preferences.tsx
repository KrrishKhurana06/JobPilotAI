import React, { useState, useEffect } from 'react';
import { Target, MapPin, Briefcase, DollarSign, Globe, Filter, Save, X, ChevronDown, ChevronUp } from 'lucide-react';
import { apiService } from '../api';

interface JobPreferences {
  target_roles: string[];
  desired_locations: string[];
  job_types: string[];
  min_salary: number;
  currency: string;
  remote_only: boolean;
  auto_apply_threshold: number;
  excluded_companies: string[];
  id?: string;
  created_at?: string;
  updated_at?: string;
}

interface JobPreferencesPageState {
  preferences: JobPreferences | null;
  loading: boolean;
  saving: boolean;
  error: string | null;
  success: boolean;
  userId: string | null;
  // Form state
  targetRolesInput: string;
  desiredLocationsInput: string;
  jobTypesInput: string;
  excludedCompaniesInput: string;
  minSalaryInput: number;
  remoteOnly: boolean;
  selectedJobTypes: string[];
  currency: string;
  autoApplyThreshold: number;
}

const EXPERIENCE_LEVELS = [
  { value: 'fresher', label: 'Fresher' },
  { value: 'entry', label: 'Entry-level' },
  { value: '0-1', label: '0-1 years' },
  { value: '1-2', label: '1-2 years' },
  { value: '2-5', label: '2-5 years' },
  { value: '5+', label: '5+ years' }
];

const CURRENCIES = [
  { value: 'INR', label: '? INR (Indian Rupee)' },
  { value: 'USD', label: '$ USD (US Dollar)' },
  { value: 'EUR', label: '� EUR (Euro)' },
  { value: 'GBP', label: '� GBP (British Pound)' }
];

const JOB_TYPES = ['internship', 'full-time', 'part-time', 'contract', 'freelance'];

const DEFAULT_PREFERENCES: JobPreferences = {
  target_roles: [],
  desired_locations: [],
  job_types: [],
  min_salary: 0,
  currency: 'INR',
  remote_only: false,
  auto_apply_threshold: 0.75,
  excluded_companies: []
};

export default function PreferencesPage() {
  const [state, setState] = useState<JobPreferencesPageState>({
    preferences: null,
    loading: true,
    saving: false,
    error: null,
    success: false,
    userId: null,
    targetRolesInput: '',
    desiredLocationsInput: '',
    jobTypesInput: '',
    excludedCompaniesInput: '',
    minSalaryInput: 0,
    remoteOnly: false,
    selectedJobTypes: [],
    currency: 'INR',
    autoApplyThreshold: 75
  });

  useEffect(() => {
    // Get first profile to get user_id
    loadUserProfile();
  }, []);

  const loadUserProfile = async () => {
    try {
      const response = await apiService.getProfiles();
      const profiles = response.data;
      if (profiles && profiles.length > 0) {
        setState(prev => ({
          ...prev,
          userId: profiles[0].id
        }));
      }
    } catch (err) {
      console.error('Error loading profile:', err);
      setState(prev => ({ ...prev, error: 'Failed to load user profile' }));
    }
  };

  useEffect(() => {
    if (state.userId) {
      loadPreferences();
    }
  }, [state.userId]);

  const loadPreferences = async () => {
    if (!state.userId) return;

    setState(prev => ({ ...prev, loading: true }));

    try {
      const response = await apiService.getPreferences(state.userId);
      const prefs = response.data;

      // Update state with loaded preferences
      setState({
        preferences: prefs,
        loading: false,
        saving: false,
        error: null,
        success: false,  // Clear success state after loading
        userId: state.userId,
        targetRolesInput: prefs.target_roles ? prefs.target_roles.join(', ') : '',
        desiredLocationsInput: prefs.desired_locations ? prefs.desired_locations.join(', ') : '',
        jobTypesInput: prefs.job_types ? prefs.job_types.join(', ') : '',
        excludedCompaniesInput: prefs.excluded_companies ? prefs.excluded_companies.join(', ') : '',
        minSalaryInput: prefs.min_salary || 0,
        remoteOnly: prefs.remote_only || false,
        selectedJobTypes: prefs.job_types || [],
        currency: prefs.currency || 'INR',
        autoApplyThreshold: Math.round((prefs.auto_apply_threshold || 0.75) * 100)
      });
    } catch (err: any) {
      // If 404, preferences don't exist yet - that's okay
      if (err.response?.status === 404) {
        setState(prev => ({
          ...prev,
          loading: false,
          preferences: null // null means no preferences exist yet
        }));
      } else {
        console.error('Error loading preferences:', err);
        setState(prev => ({ ...prev, error: 'Failed to load preferences', loading: false }));
      }
    }
  };

  const parseTags = (input: string): string[] => {
    return input.split(',').map(s => s.trim()).filter(s => s.length > 0);
  };

  const handleTagKeyDown = (e: React.KeyboardEvent<HTMLInputElement>, fieldName: keyof JobPreferencesPageState) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      const input = e.currentTarget;
      const value = input.value.trim();
      if (value) {
        setState(prev => ({ ...prev, [fieldName]: value }));
        input.value = '';
      }
    }
  };

  const handleSave = async () => {
    if (!state.userId) {
      setState(prev => ({ ...prev, error: 'Please refresh the page - user profile not loaded' }));
      return;
    }

    setState(prev => ({ ...prev, saving: true, error: null, success: false }));

    try {
      const preferencesData: JobPreferences = {
        target_roles: parseTags(state.targetRolesInput),
        desired_locations: parseTags(state.desiredLocationsInput),
        job_types: state.selectedJobTypes,
        min_salary: state.minSalaryInput || 0,
        currency: state.currency,
        remote_only: state.remoteOnly,
        auto_apply_threshold: state.autoApplyThreshold / 100,
        excluded_companies: parseTags(state.excludedCompaniesInput)
      };

      // Debug: Log what we're about to send
      console.log('Saving preferences for user:', state.userId);
      console.log('Preferences to save:', JSON.stringify(preferencesData, null, 2));

      if (state.preferences) {
        // Update existing
        console.log('Calling updatePreferences...');
        const response = await apiService.updatePreferences(state.userId, preferencesData);

        // Update state from API response
        setState(prev => ({
          ...prev,
          preferences: response.data,
          saving: false,
          success: true,
          error: null
        }));
      } else {
        // Create new
        console.log('Calling createPreferences...');
        const response = await apiService.createPreferences(state.userId, preferencesData);

        // Update state from API response
        setState(prev => ({
          ...prev,
          preferences: response.data,
          saving: false,
          success: true,
          error: null
        }));
      }
    } catch (err: any) {
      console.error('Error saving preferences:', err);
      setState(prev => ({
        ...prev,
        saving: false,
        error: err.response?.data?.detail || 'Failed to save preferences'
      }));
    }
  };

  const handleReset = () => {
    setState(prev => ({
      ...prev,
      preferences: null,
      targetRolesInput: '',
      desiredLocationsInput: '',
      jobTypesInput: '',
      excludedCompaniesInput: '',
      minSalaryInput: 0,
      remoteOnly: false,
      selectedJobTypes: [],
      currency: 'INR',
      autoApplyThreshold: 75,
      error: null,
      success: false
    }));
  };

  if (state.loading || !state.userId) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-foreground">Job Preferences</h1>
        <div className="animate-pulse">Loading user profile...</div>
      </div>
    );
  }

  // Use default values when no preferences exist yet
  const prefs = state.preferences || DEFAULT_PREFERENCES;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Job Preferences</h1>
        <p className="text-muted-foreground mt-1">
          Configure your job search preferences
        </p>
      </div>

      {state.error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200">
          <p className="text-red-700">{state.error}</p>
        </div>
      )}

      {state.success && (
        <div className="p-4 rounded-lg bg-green-50 border border-green-200">
          <p className="text-green-700">Preferences saved successfully!</p>
        </div>
      )}

      {!state.preferences && !state.loading && (
        <div className="p-4 rounded-lg bg-blue-50 border border-blue-200">
          <p className="text-blue-700">No preferences saved yet. Add your preferences below.</p>
        </div>
      )}

      <div className="space-y-4">
        {/* Target Roles */}
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">Target Roles</label>
          <div className="flex flex-wrap gap-2 mb-2">
            {prefs.target_roles && prefs.target_roles.length > 0 ? (
              prefs.target_roles.map(role => (
                <span key={role} className="px-3 py-1 text-sm rounded-full bg-primary/10 text-primary font-medium">
                  {role}
                </span>
              ))
            ) : (
              <span className="text-muted-foreground text-sm">No roles added</span>
            )}
          </div>
          {!state.preferences && (
            <input
              type="text"
              placeholder="Add role (e.g., Software Engineer, AI Researcher) and press Enter"
              value={state.targetRolesInput}
              onChange={e => setState(prev => ({ ...prev, targetRolesInput: e.target.value }))}
              onKeyDown={e => handleTagKeyDown(e, 'targetRolesInput')}
              className="w-full border border-border rounded-lg px-3 py-2 bg-background text-foreground"
            />
          )}
        </div>

        {/* Desired Locations */}
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">Desired Locations</label>
          <div className="flex flex-wrap gap-2 mb-2">
            {prefs.desired_locations && prefs.desired_locations.length > 0 ? (
              prefs.desired_locations.map(loc => (
                <span key={loc} className="px-3 py-1 text-sm rounded-full bg-accent/10 text-accent-foreground font-medium">
                  {loc}
                </span>
              ))
            ) : (
              <span className="text-muted-foreground text-sm">No locations added</span>
            )}
          </div>
          {!state.preferences && (
            <input
              type="text"
              placeholder="Add location (e.g., Remote, India, Bangalore) and press Enter"
              value={state.desiredLocationsInput}
              onChange={e => setState(prev => ({ ...prev, desiredLocationsInput: e.target.value }))}
              onKeyDown={e => handleTagKeyDown(e, 'desiredLocationsInput')}
              className="w-full border border-border rounded-lg px-3 py-2 bg-background text-foreground"
            />
          )}
        </div>

        {/* Job Types */}
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">Job Types</label>
          <div className="flex flex-wrap gap-2">
            {JOB_TYPES.map(type => (
              <label key={type} className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={state.selectedJobTypes.includes(type)}
                  onChange={e => {
                    const newTypes = e.target.checked
                      ? [...state.selectedJobTypes, type]
                      : state.selectedJobTypes.filter(t => t !== type);
                    setState(prev => ({ ...prev, selectedJobTypes: newTypes }));
                  }}
                  className="w-4 h-4 rounded border-border"
                />
                <span className="text-sm text-foreground">{type.charAt(0).toUpperCase() + type.slice(1)}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Remote Only */}
        <div className="flex items-center gap-3 p-4 bg-surface border border-border rounded-xl">
          <input
            type="checkbox"
            id="remote_only"
            checked={state.remoteOnly}
            onChange={e => setState(prev => ({ ...prev, remoteOnly: e.target.checked }))}
            className="w-4 h-4 rounded border-border"
          />
          <label htmlFor="remote_only" className="text-foreground">
            Remote work only
          </label>
        </div>

        {/* Salary Range */}
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">Min Salary/Stipend</label>
          <div className="flex items-center gap-3">
            <select
              value={state.currency}
              onChange={e => setState(prev => ({ ...prev, currency: e.target.value }))}
              className="border border-border rounded-lg px-3 py-2 bg-background text-foreground"
            >
              {CURRENCIES.map(currency => (
                <option key={currency.value} value={currency.value}>
                  {currency.label}
                </option>
              ))}
            </select>
            <input
              type="number"
              value={state.minSalaryInput}
              onChange={e => setState(prev => ({ ...prev, minSalaryInput: parseInt(e.target.value, 10) || 0 }))}
              className="w-24 border border-border rounded-lg px-3 py-2 bg-background text-foreground"
              min="0"
            />
          </div>
        </div>

        {/* Auto Apply Threshold */}
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">
            Auto Apply Threshold: {state.autoApplyThreshold}%
          </label>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={state.autoApplyThreshold}
            onChange={e => setState(prev => ({
              ...prev,
              autoApplyThreshold: parseInt(e.target.value, 10)
            }))}
            className="w-full"
          />
          <div className="flex justify-between text-sm text-muted-foreground mt-2">
            <span>0%</span>
            <span>50%</span>
            <span>100%</span>
          </div>
        </div>

        {/* Excluded Companies */}
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">Excluded Companies</label>
          <div className="flex flex-wrap gap-2 mb-2">
            {prefs.excluded_companies && prefs.excluded_companies.length > 0 ? (
              prefs.excluded_companies.map(company => (
                <span key={company} className="px-3 py-1 text-sm rounded-full bg-red-100 text-red-600 font-medium">
                  {company} �
                </span>
              ))
            ) : (
              <span className="text-muted-foreground text-sm">No excluded companies</span>
            )}
          </div>
          {!state.preferences && (
            <input
              type="text"
              placeholder="Add company to exclude (e.g., Big Corp) and press Enter"
              value={state.excludedCompaniesInput}
              onChange={e => setState(prev => ({ ...prev, excludedCompaniesInput: e.target.value }))}
              onKeyDown={e => handleTagKeyDown(e, 'excludedCompaniesInput')}
              className="w-full border border-border rounded-lg px-3 py-2 bg-background text-foreground"
            />
          )}
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-3 justify-end">
        <button
          onClick={handleReset}
          disabled={state.saving}
          className="px-4 py-2 bg-border text-muted-foreground rounded-lg hover:bg-background transition-colors"
        >
          Reset
        </button>
        <button
          onClick={handleSave}
          disabled={state.saving}
          className="flex items-center px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors"
        >
          {state.saving ? (
            <>
              <div className="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full mr-2" />
              Saving...
            </>
          ) : (
            <>
              <Save className="h-4 w-4 mr-1 inline" />
              Save Preferences
            </>
          )}
        </button>
      </div>
    </div>
  );
}


import React, { useState, useEffect } from 'react';
import { Users, Mail, Calendar, Target, MapPin, DollarSign, Save, X, Plus } from 'lucide-react';
import { apiService } from '../api';

interface ProfileData {
  id?: string;
  full_name: string;
  email: string;
  phone?: string;
  location?: string;
  headline?: string;
  bio?: string;
  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;
  years_experience: number;
  skills: string[];
  created_at?: string;
  updated_at?: string;
}

export default function Profile() {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [isEditing, setIsEditing] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [formData, setFormData] = useState<ProfileData>({
    full_name: '',
    email: '',
    years_experience: 0,
    skills: []
  });

  const [newSkill, setNewSkill] = useState('');

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    setLoading(true);
    try {
      const response = await apiService.getProfiles();
      const profiles = response.data;

      if (profiles && profiles.length > 0) {
        setProfile(profiles[0]);
        setFormData(profiles[0]);
      } else {
        setProfile(null);
      }
    } catch (err: any) {
      console.error('Error fetching profile:', err);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;

    if (name === 'years_experience') {
      setFormData(prev => ({ ...prev, [name]: parseFloat(value) || 0 }));
    } else {
      setFormData(prev => ({ ...prev, [name]: value }));
    }
  };

  const addSkill = () => {
    if (newSkill.trim() && !formData.skills.includes(newSkill.trim())) {
      setFormData(prev => ({
        ...prev,
        skills: [...prev.skills, newSkill.trim()]
      }));
      setNewSkill('');
    }
  };

  const removeSkill = (skill: string) => {
    setFormData(prev => ({
      ...prev,
      skills: prev.skills.filter(s => s !== skill)
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setSuccess(null);

    try {
      if (isCreating) {
        await apiService.createProfile(formData);
        setSuccess('Profile created successfully!');
      } else if (isEditing && profile?.id) {
        await apiService.updateProfile(profile.id, formData);
        setSuccess('Profile updated successfully!');
      }

      await fetchProfile();
      setIsEditing(false);
      setIsCreating(false);

      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      console.error('Error saving profile:', err);
      setError(err.response?.data?.detail || 'Failed to save profile');
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setIsEditing(false);
    setIsCreating(false);
    setError(null);
    if (profile) {
      setFormData(profile);
    }
  };

  const startCreate = () => {
    setIsCreating(true);
    setFormData({
      full_name: '',
      email: '',
      years_experience: 0,
      skills: []
    });
    setError(null);
  };

  const startEdit = () => {
    setIsEditing(true);
    setError(null);
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-foreground">User Profile</h1>
        <div className="animate-pulse">Loading...</div>
      </div>
    );
  }

  const userInfo = profile || formData;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">User Profile</h1>
          <p className="text-muted-foreground mt-1">
            Manage your personal information and job preferences
          </p>
        </div>

        {!isEditing && !isCreating && (
          <button
            onClick={profile ? startEdit : startCreate}
            className="flex items-center gap-2 px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors"
          >
            {profile ? 'Edit Profile' : 'Create Profile'}
          </button>
        )}
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-red-50 border border-red-200">
          <p className="text-red-700">{error}</p>
        </div>
      )}

      {success && (
        <div className="p-4 rounded-lg bg-green-50 border border-green-200">
          <p className="text-green-700">{success}</p>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Header */}
        <div className="lg:col-span-1">
          <div className="bg-surface border border-border rounded-xl p-6">
            <div className="text-center">
              <div className="w-24 h-24 rounded-full bg-primary/20 flex items-center justify-center mx-auto mb-4">
                <span className="text-2xl font-bold text-primary">
                  {userInfo.full_name?.[0] || 'J'}
                </span>
              </div>
              <h2 className="text-xl font-semibold text-foreground">
                {isEditing || isCreating ? formData.full_name || 'Your Name' : userInfo.full_name || 'Not set'}
              </h2>
              <p className="text-muted-foreground text-sm">
                {isEditing || isCreating ? formData.headline || 'Professional headline' : userInfo.headline || 'Profile incomplete'}
              </p>
            </div>
          </div>
        </div>

        {/* Profile Details */}
        <div className="lg:col-span-2">
          <div className="bg-surface border border-border rounded-xl p-6">
            <div className="space-y-6">
              {/* Personal Information */}
              <div>
                <h3 className="text-lg font-semibold text-foreground mb-4">
                  {isEditing || isCreating ? 'Personal Information' : 'Personal Information'}
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">Full Name *</label>
                    {isEditing || isCreating ? (
                      <input
                        type="text"
                        name="full_name"
                        value={formData.full_name}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="John Doe"
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.full_name || 'Not set'}</p>
                    )}
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">Email *</label>
                    {isEditing || isCreating ? (
                      <input
                        type="email"
                        name="email"
                        value={formData.email}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="john@example.com"
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.email || 'Not set'}</p>
                    )}
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">Phone</label>
                    {isEditing || isCreating ? (
                      <input
                        type="tel"
                        name="phone"
                        value={formData.phone || ''}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="+1 234 567 8900"
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.phone || 'Not set'}</p>
                    )}
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">Location</label>
                    {isEditing || isCreating ? (
                      <input
                        type="text"
                        name="location"
                        value={formData.location || ''}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="San Francisco, CA (or Remote)"
                      />
                    ) : (
                      <div className="flex items-center gap-2">
                        {userInfo.location ? (
                          <>
                            <MapPin className="h-4 w-4 text-muted-foreground" />
                            <span className="text-foreground">{userInfo.location}</span>
                          </>
                        ) : (
                          'Not set'
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Professional Information */}
              <div>
                <h3 className="text-lg font-semibold text-foreground mb-4">Professional Information</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="md:col-span-2">
                    <label className="text-xs text-muted-foreground block mb-1">Headline</label>
                    {isEditing || isCreating ? (
                      <input
                        type="text"
                        name="headline"
                        value={formData.headline || ''}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="Software Engineer | AI Enthusiast"
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.headline || 'Not set'}</p>
                    )}
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">Years of Experience</label>
                    {isEditing || isCreating ? (
                      <input
                        type="number"
                        name="years_experience"
                        value={formData.years_experience}
                        onChange={handleInputChange}
                        min="0"
                        step="0.5"
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.years_experience || 0} years</p>
                    )}
                  </div>
                  <div className="md:col-span-2">
                    <label className="text-xs text-muted-foreground block mb-1">Bio / Summary</label>
                    {isEditing || isCreating ? (
                      <textarea
                        name="bio"
                        value={formData.bio || ''}
                        onChange={handleInputChange}
                        rows={4}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="Brief professional summary..."
                      />
                    ) : (
                      <p className="text-foreground whitespace-pre-wrap">{userInfo.bio || 'Not set'}</p>
                    )}
                  </div>
                </div>
              </div>

              {/* Skills */}
              <div>
                <h3 className="text-lg font-semibold text-foreground mb-4">Skills</h3>
                {isEditing || isCreating ? (
                  <div>
                    <div className="flex flex-wrap gap-2 mb-3">
                      {formData.skills.map((skill: string) => (
                        <span
                          key={skill}
                          className="flex items-center gap-1 px-3 py-1 text-sm rounded-full bg-primary/10 text-primary font-medium"
                        >
                          {skill}
                          <button
                            onClick={() => removeSkill(skill)}
                            className="hover:text-primary/80"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </span>
                      ))}
                    </div>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={newSkill}
                        onChange={(e) => setNewSkill(e.target.value)}
                        className="flex-1 px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="Add a skill..."
                        onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addSkill())}
                      />
                      <button
                        onClick={addSkill}
                        disabled={!newSkill.trim()}
                        className="px-3 py-2 bg-accent text-white rounded-lg hover:bg-accent/90 transition-colors disabled:opacity-50"
                      >
                        <Plus className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {userInfo.skills && userInfo.skills.length > 0 ? (
                      userInfo.skills.map((skill: string) => (
                        <span
                          key={skill}
                          className="px-3 py-1 text-sm rounded-full bg-primary/10 text-primary font-medium"
                        >
                          {skill}
                        </span>
                      ))
                    ) : (
                      <p className="text-muted-foreground">No skills added yet</p>
                    )}
                  </div>
                )}
              </div>

              {/* Social Links */}
              <div>
                <h3 className="text-lg font-semibold text-foreground mb-4">Social Links</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">LinkedIn URL</label>
                    {isEditing || isCreating ? (
                      <input
                        type="url"
                        name="linkedin_url"
                        value={formData.linkedin_url || ''}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="https://linkedin.com/in/..."
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.linkedin_url || 'Not set'}</p>
                    )}
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground block mb-1">GitHub URL</label>
                    {isEditing || isCreating ? (
                      <input
                        type="url"
                        name="github_url"
                        value={formData.github_url || ''}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="https://github.com/..."
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.github_url || 'Not set'}</p>
                    )}
                  </div>
                  <div className="md:col-span-2">
                    <label className="text-xs text-muted-foreground block mb-1">Portfolio URL</label>
                    {isEditing || isCreating ? (
                      <input
                        type="url"
                        name="portfolio_url"
                        value={formData.portfolio_url || ''}
                        onChange={handleInputChange}
                        className="w-full px-3 py-2 bg-background border border-border rounded-lg text-foreground focus:ring-2 focus:ring-primary focus:outline-none"
                        placeholder="https://myportfolio.com/..."
                      />
                    ) : (
                      <p className="text-foreground">{userInfo.portfolio_url || 'Not set'}</p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      {(isEditing || isCreating) && (
        <div className="flex gap-3">
          <button
            onClick={handleSave}
            disabled={saving || !formData.full_name || !formData.email}
            className="flex items-center gap-2 px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors disabled:opacity-50"
          >
            {saving ? 'Saving...' : <><Save className="h-4 w-4" /> Save Changes</>}
          </button>
          <button
            onClick={handleCancel}
            disabled={saving}
            className="flex items-center gap-2 px-4 py-2 bg-border text-muted-foreground rounded-lg hover:bg-background transition-colors"
          >
            <X className="h-4 w-4" /> Cancel
          </button>
        </div>
      )}
    </div>
  );
}


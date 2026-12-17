import React from 'react';
import { Users, Mail, Calendar, Target, MapPin, DollarSign } from 'lucide-react';
import { useApi } from '../hooks/useApi';

export default function Profile() {
  const { profile, loading } = useApi();

  if (loading) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-foreground">User Profile</h1>
        <div className="animate-pulse">Loading...</div>
      </div>
    );
  }

  const userInfo = profile || {
    id: '',
    full_name: '',
    email: '',
    location: '',
    headline: '',
    bio: '',
    years_experience: 0,
    skills: []
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">User Profile</h1>
        <p className="text-muted-foreground mt-1">
          Manage your personal information and job preferences
        </p>
      </div>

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
                {userInfo.full_name || 'Not set'}
              </h2>
              <p className="text-muted-foreground text-sm">
                {userInfo.headline || 'Profile incomplete'}
              </p>
            </div>
          </div>
        </div>

        {/* Profile Details */}
        <div className="lg:col-span-2">
          <div className="bg-surface border border-border rounded-xl p-6">
            <div className="space-y-6">
              {/* Basic Info */}
              <div>
                <h3 className="text-lg font-semibold text-foreground mb-4">Personal Information</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="text-xs text-muted-foreground">Full Name</label>
                    <p className="text-foreground">{userInfo.full_name || 'Not set'}</p>
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground">Email</label>
                    <p className="text-foreground">{userInfo.email || 'Not set'}</p>
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground">Location</label>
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
                  </div>
                  <div>
                    <label className="text-xs text-muted-foreground">Experience</label>
                    <p className="text-foreground">
                      {userInfo.years_experience || 0} years
                    </p>
                  </div>
                </div>
              </div>

              {/* Skills */}
              <div>
                <h3 className="text-lg font-semibold text-foreground mb-3">Skills</h3>
                {userInfo.skills && userInfo.skills.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {userInfo.skills.map((skill: string) => (
                      <span
                        key={skill}
                        className="px-3 py-1 text-sm rounded-full bg-primary/10 text-primary font-medium"
                      >
                        {skill}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="text-muted-foreground">No skills added yet</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

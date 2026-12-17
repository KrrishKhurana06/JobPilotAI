import React from 'react';
import { Users, Briefcase, FileText } from 'lucide-react';
import { useApi } from '../hooks/useApi';

export default function Dashboard() {
  const { stats, loading } = useApi();

  const statsCards = [
    {
      title: 'Total Applications',
      value: stats?.applications?.total ?? 0,
      icon: <FileText className="h-6 w-6 text-primary" />,
      change: '+12% from last month'
    },
    {
      title: 'Profiles Created',
      value: stats?.profiles?.total ?? 0,
      icon: <Users className="h-6 w-6 text-accent" />,
      change: 'Ready to apply'
    },
    {
      title: 'Jobs Matched',
      value: stats?.jobs?.matched ?? 0,
      icon: <Briefcase className="h-6 w-6 text-green-500" />,
      change: '+5 new matches'
    },
    {
      title: 'Resumes Uploaded',
      value: stats?.resumes?.total ?? 0,
      icon: <FileText className="h-6 w-6 text-purple-500" />,
      change: '3 master resumes'
    }
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
        <p className="text-muted-foreground mt-1">
          Track your job search progress and applications
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statsCards.map((card, index) => (
          <div key={index} className="bg-surface border border-border rounded-xl p-6">
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-background rounded-lg">
                {card.icon}
              </div>
            </div>
            <h3 className="text-sm text-muted-foreground mb-1">{card.title}</h3>
            <p className="text-2xl font-bold text-foreground">{card.value}</p>
            <p className="text-xs text-muted-foreground mt-2">{card.change}</p>
          </div>
        ))}
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-surface border border-border rounded-xl p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">Quick Actions</h3>
          <div className="space-y-3">
            <button className="w-full text-left p-3 rounded-lg border border-border hover:bg-background transition-colors">
              <span className="font-medium text-foreground">Create User Profile</span>
              <p className="text-sm text-muted-foreground">Set up your job search profile</p>
            </button>
            <button className="w-full text-left p-3 rounded-lg border border-border hover:bg-background transition-colors">
              <span className="font-medium text-foreground">Upload Resume</span>
              <p className="text-sm text-muted-foreground">Add a new resume to your library</p>
            </button>
          </div>
        </div>

        <div className="bg-surface border border-border rounded-xl p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">Application Status</h3>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Submitted</span>
              <span className="font-medium">5</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Interview</span>
              <span className="font-medium">2</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Offers</span>
              <span className="font-medium text-green-500">1</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

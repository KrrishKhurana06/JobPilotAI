import React from 'react';
import { Users, Mail, Calendar, Target, FileText } from 'lucide-react';

export default function Settings() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Settings</h1>
        <p className="text-muted-foreground mt-1">
          Configure your job search preferences
        </p>
      </div>

      {/* Settings Sections - Placeholder */}
      <div className="space-y-4">
        <div className="bg-surface border border-border rounded-xl p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">API Configuration</h3>
          <p className="text-muted-foreground">
            Configure your AI providers and external services.
          </p>
        </div>

        <div className="bg-surface border border-border rounded-xl p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">Notification Preferences</h3>
          <p className="text-muted-foreground">
            Set up email and push notifications.
          </p>
        </div>

        <div className="bg-surface border border-border rounded-xl p-6">
          <h3 className="text-lg font-semibold text-foreground mb-4">Account</h3>
          <p className="text-muted-foreground">
            Manage your account and billing (when available).
          </p>
        </div>
      </div>
    </div>
  );
}

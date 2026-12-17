import React from 'react';
import { Users, Mail, Calendar, Target, FileText } from 'lucide-react';

export default function Applications() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Applications</h1>
        <p className="text-muted-foreground mt-1">
          Track your job applications and follow-ups
        </p>
      </div>

      {/* Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-surface border border-border rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-foreground">0</p>
          <p className="text-sm text-muted-foreground">Draft</p>
        </div>
        <div className="bg-surface border border-border rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-foreground">0</p>
          <p className="text-sm text-muted-foreground">Submitted</p>
        </div>
        <div className="bg-surface border border-border rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-foreground">0</p>
          <p className="text-sm text-muted-foreground">Interview</p>
        </div>
        <div className="bg-surface border border-border rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-foreground">0</p>
          <p className="text-sm text-muted-foreground">Offers</p>
        </div>
      </div>

      {/* Applications List - Placeholder */}
      <div>
        <div className="bg-surface border border-border rounded-xl p-6 text-center">
          <FileText className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <h4 className="text-lg font-medium text-foreground mb-2">No Applications Yet</h4>
          <p className="text-muted-foreground mb-4">
            Start by discovering jobs and creating applications.
          </p>
          <div className="text-xs text-muted-foreground">
            <p>Planned features:</p>
            <ul className="list-disc list-inline mt-2 space-x-4">
              <li>Create applications</li>
              <li>Batch approval before submission</li>
              <li>Email sending via integrations</li>
              <li>Follow-up scheduling</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}

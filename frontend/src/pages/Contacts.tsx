import React from 'react';
import { Users, Mail, Calendar, Target, FileText } from 'lucide-react';

export default function Contacts() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">HR Contacts</h1>
        <p className="text-muted-foreground mt-1">
          Manage contacts from job postings and applications
        </p>
      </div>

      {/* Contacts List - Placeholder */}
      <div>
        <div className="bg-surface border border-border rounded-xl p-6 text-center">
          <Users className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
          <h4 className="text-lg font-medium text-foreground mb-2">No Contacts Yet</h4>
          <p className="text-muted-foreground mb-4">
            HR contacts will be extracted from job postings and applications.
          </p>
          <div className="text-xs text-muted-foreground">
            <p>Planned features:</p>
            <ul className="list-disc list-inline mt-2 space-x-4">
              <li>Auto-extract from job posts</li>
              <li>Email outreach workflow</li>
              <li>Contact tagging and notes</li>
              <li>Follow-up tracking</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}

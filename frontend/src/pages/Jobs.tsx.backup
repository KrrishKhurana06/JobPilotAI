import React from 'react';
import { Briefcase, Filter, MapPin, DollarSign, Calendar, Send } from 'lucide-react';

export default function Jobs() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Job Discovery</h1>
        <p className="text-muted-foreground mt-1">
          Find internships, entry-level jobs, and freelance opportunities
        </p>
      </div>

      {/* Filters Section - Placeholder */}
      <div className="bg-surface border border-border rounded-xl p-6">
        <h3 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
          <Filter className="h-5 w-5" />
          Filters
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <select className="bg-background border border-border rounded-lg p-3">
            <option>Any Job Type</option>
            <option>Internship</option>
            <option>Entry-level</option>
            <option>Freelance</option>
          </select>

          <select className="bg-background border border-border rounded-lg p-3">
            <option>Any Location</option>
            <option>Remote</option>
            <option>On-site</option>
            <option>Hybrid</option>
          </select>

          <input
            type="text"
            placeholder="Search keywords..."
            className="bg-background border border-border rounded-lg p-3"
          />

          <button className="bg-primary text-white rounded-lg px-4 py-2 hover:bg-primary/90 transition-colors">
            Apply Filters
          </button>
        </div>
      </div>

      {/* Job Cards - Placeholder */}
      <div>
        <h3 className="text-lg font-semibold text-foreground mb-4">
          Found Jobs (4)
        </h3>
      </div>

      {/* Placeholder Notice */}
      <div className="bg-surface border border-border rounded-xl p-6 text-center">
        <Briefcase className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
        <h4 className="text-lg font-medium text-foreground mb-2">Job Discovery Coming Soon</h4>
        <p className="text-muted-foreground mb-4">
          Job connectors for LinkedIn, Indeed, and other platforms will be implemented
          to discover relevant opportunities.
        </p>
        <div className="text-xs text-muted-foreground">
          <p>Planned features:</p>
          <ul className="list-disc list-inside mt-2 space-y-1">
            <li>LinkedIn job scraping</li>
            <li>Indeed API integration</li>
            <li>Custom RSS sources</li>
            <li>Real-time matching with your profile</li>
          </ul>
        </div>
      </div>
    </div>
  );
}

import React from 'react';
import { Sun, Moon } from 'lucide-react';

export default function Header() {
  return (
    <header className="flex items-center justify-between px-6 py-4 border-b border-border bg-surface">
      <div>
        <h2 className="text-lg font-semibold text-foreground">
          Dashboard
        </h2>
        <p className="text-sm text-muted-foreground">
          Welcome to your job application dashboard
        </p>
      </div>

      <div className="flex items-center gap-4">
        <button
          className="p-2 rounded-lg hover:bg-surface text-muted-foreground hover:text-foreground transition-colors"
          aria-label="Toggle theme"
        >
          <Moon className="h-5 w-5" />
        </button>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-sm font-medium text-foreground">John Doe</div>
            <div className="text-xs text-muted-foreground">john@example.com</div>
          </div>
          <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center">
            <span className="text-primary font-bold">J</span>
          </div>
        </div>
      </div>
    </header>
  );
}

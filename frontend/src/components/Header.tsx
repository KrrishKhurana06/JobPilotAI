import React, { useState } from 'react';
import { User, ChevronDown, Check, X, Plus } from 'lucide-react';
import { useApi } from '../hooks/useApi';
import { useNavigate } from 'react-router-dom';

export default function Header() {
  const { profiles, activeProfile, activeProfileId, setActiveProfile, clearActiveProfile } = useApi();
  const [isOpen, setIsOpen] = useState(false);
  const navigate = useNavigate();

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
        {/* Profile Selector Dropdown */}
        <div className="relative">
          <button
            onClick={() => setIsOpen(!isOpen)}
            className="flex items-center gap-3 p-1.5 px-3 rounded-lg border border-border bg-background hover:bg-surface/80 transition-colors"
          >
            {activeProfile ? (
              <>
                <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold text-sm shrink-0">
                  {activeProfile.full_name?.[0]?.toUpperCase() || 'U'}
                </div>
                <div className="text-left hidden sm:block max-w-[140px]">
                  <div className="text-xs font-semibold text-foreground truncate">
                    {activeProfile.full_name}
                  </div>
                  <div className="text-[10px] text-muted-foreground truncate">
                    {activeProfile.email}
                  </div>
                </div>
              </>
            ) : (
              <>
                <div className="w-8 h-8 rounded-full bg-amber-500/20 text-amber-500 flex items-center justify-center shrink-0">
                  <User className="h-4 w-4" />
                </div>
                <div className="text-left hidden sm:block max-w-[140px]">
                  <div className="text-xs font-semibold text-amber-600 dark:text-amber-400 truncate">
                    No Active Profile
                  </div>
                  <div className="text-[10px] text-muted-foreground truncate">
                    Select a profile to apply
                  </div>
                </div>
              </>
            )}
            <ChevronDown className="h-4 w-4 text-muted-foreground ml-1 shrink-0" />
          </button>

          {isOpen && (
            <div className="absolute right-0 mt-2 w-64 bg-surface border border-border rounded-xl shadow-lg z-50 overflow-hidden animate-in fade-in zoom-in-95 duration-100">
              <div className="p-2 border-b border-border text-[11px] font-bold text-muted-foreground uppercase tracking-wider">
                Select Active Profile
              </div>
              <div className="max-h-56 overflow-y-auto py-1">
                {profiles && profiles.length > 0 ? (
                  profiles.map((p) => {
                    const isSelected = p.id === activeProfileId;
                    return (
                      <button
                        key={p.id}
                        onClick={() => {
                          setActiveProfile(p.id);
                          setIsOpen(false);
                        }}
                        className={`w-full text-left px-3 py-2 flex items-center justify-between text-xs hover:bg-background transition-colors ${
                          isSelected ? 'bg-primary/10 text-primary font-semibold' : 'text-foreground'
                        }`}
                      >
                        <div className="truncate pr-2">
                          <div className="font-medium truncate">{p.full_name}</div>
                          <div className="text-[10px] text-muted-foreground truncate">{p.email}</div>
                        </div>
                        {isSelected && <Check className="h-4 w-4 text-primary shrink-0" />}
                      </button>
                    );
                  })
                ) : (
                  <div className="p-3 text-xs text-muted-foreground text-center">
                    No profiles found
                  </div>
                )}
              </div>

              <div className="p-2 border-t border-border bg-background/50 flex flex-col gap-1">
                {activeProfileId && (
                  <button
                    onClick={() => {
                      clearActiveProfile();
                      setIsOpen(false);
                    }}
                    className="w-full text-left px-2 py-1.5 text-xs text-red-500 hover:bg-red-50 dark:hover:bg-red-950/20 rounded flex items-center gap-1.5 transition-colors font-medium"
                  >
                    <X className="h-3.5 w-3.5" />
                    Clear Active Profile
                  </button>
                )}
                <button
                  onClick={() => {
                    setIsOpen(false);
                    navigate('/profile');
                  }}
                  className="w-full text-left px-2 py-1.5 text-xs text-primary hover:bg-primary/10 rounded flex items-center gap-1.5 transition-colors font-medium"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Manage / Create Profile
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
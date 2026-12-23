import React, { createContext, useContext, useEffect, useState, ReactNode } from 'react';

const ACTIVE_PROFILE_STORAGE_KEY = 'jobpilot.active_profile_id';

interface ActiveProfileContextValue {
  activeProfileId: string | null;
  setActiveProfileId: (id: string | null) => void;
  clearActiveProfileId: () => void;
  /** Shared profile list fetched from the API - one authoritative copy for all consumers */
  profiles: any[];
  /** Called by useApi after fetching profiles so every consumer sees the same list */
  registerProfiles: (profiles: any[]) => void;
}

const ActiveProfileContext = createContext<ActiveProfileContextValue | null>(null);

export function useActiveProfileContext(): ActiveProfileContextValue {
  const ctx = useContext(ActiveProfileContext);
  if (!ctx) {
    throw new Error('useActiveProfileContext must be used within ActiveProfileProvider');
  }
  return ctx;
}

interface ActiveProfileProviderProps {
  children: ReactNode;
}

export function ActiveProfileProvider({ children }: ActiveProfileProviderProps) {
  /** Shared, authoritative profile list - registered by useApi after fetching */
  const [profiles, setProfiles] = useState<any[]>([]);

  const [activeProfileId, setActiveProfileIdState] = useState<string | null>(() => {
    try {
      return window.localStorage.getItem(ACTIVE_PROFILE_STORAGE_KEY);
    } catch {
      return null;
    }
  });

  useEffect(() => {
    if (activeProfileId === null) {
      try {
        window.localStorage.removeItem(ACTIVE_PROFILE_STORAGE_KEY);
      } catch {
        // Storage unavailable, ignore
      }
    } else {
      try {
        window.localStorage.setItem(ACTIVE_PROFILE_STORAGE_KEY, activeProfileId);
      } catch {
        // Storage unavailable, ignore
      }
    }
  }, [activeProfileId]);

  const setActiveProfileId = (id: string | null) => {
    setActiveProfileIdState(id);
  };

  const clearActiveProfileId = () => {
    setActiveProfileIdState(null);
  };

  const registerProfiles = (list: any[]) => {
    setProfiles(Array.isArray(list) ? list : []);
  };

  return (
    <ActiveProfileContext.Provider value={{
      activeProfileId,
      setActiveProfileId,
      clearActiveProfileId,
      profiles,
      registerProfiles,
    }}>
      {children}
    </ActiveProfileContext.Provider>
  );
}


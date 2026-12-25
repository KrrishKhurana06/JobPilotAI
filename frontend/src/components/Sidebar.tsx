import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { LayoutDashboard, FileText, Users, Briefcase, Settings, Copy, BarChart, Sliders } from 'lucide-react';

interface NavItem {
  name: string;
  path: string;
  icon: React.ReactNode;
}

const navItems: NavItem[] = [
  { name: 'Dashboard', path: '/dashboard', icon: <LayoutDashboard className="h-5 w-5" /> },
  { name: 'Job Discovery', path: '/jobs', icon: <Briefcase className="h-5 w-5" /> },
  { name: 'Resumes', path: '/resumes', icon: <FileText className="h-5 w-5" /> },
  { name: 'Resume Analysis', path: '/resumes/analysis', icon: <BarChart className="h-5 w-5" /> },
  { name: 'Resume Optimization', path: '/resumes/optimization', icon: <Sliders className="h-5 w-5" /> },
  { name: 'Profile', path: '/profile', icon: <Users className="h-5 w-5" /> },
  { name: 'Preferences', path: '/preferences', icon: <Copy className="h-5 w-5" /> },
  { name: 'Applications', path: '/applications', icon: <Copy className="h-5 w-5" /> },
  { name: 'HR Contacts', path: '/contacts', icon: <Users className="h-5 w-5" /> },
  { name: 'Settings', path: '/settings', icon: <Settings className="h-5 w-5" /> },
];

export default function Sidebar() {
  const location = useLocation();

  return (
    <aside className="hidden lg:flex flex-col w-64 bg-surface border-r border-border h-screen">
      <div className="p-6 border-b border-border">
        <h1 className="text-2xl font-bold text-foreground">
          <span className="bg-gradient-to-r from-primary-500 to-accent-500 bg-clip-text text-transparent">
            JobPilot AI
          </span>
        </h1>
      </div>

      <nav className="flex-1 p-4 space-y-2">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <NavLink
              key={item.name}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200 ${
                  isActive
                    ? 'bg-primary/10 text-primary font-medium'
                    : 'text-muted-foreground hover:bg-surface hover:text-foreground'
                }`
              }
            >
              {item.icon}
              <span className="text-sm">{item.name}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-4 border-t border-border">
        <div className="text-xs text-muted-foreground text-center">
          JobPilot AI v1.0.0
        </div>
      </div>
    </aside>
  );
}

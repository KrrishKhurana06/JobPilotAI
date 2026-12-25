import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import Profile from './pages/Profile';
import Resumes from './pages/Resumes';
import Jobs from './pages/Jobs';
import ResumeAnalysisDashboard from './pages/ResumeAnalysisDashboard';
import ResumeOptimization from './pages/ResumeOptimization';
import SuggestionEditor from './pages/SuggestionEditor';
import ResumeVersionHistory from './pages/ResumeVersionHistory';
import CoverLetterEditor from './pages/CoverLetterEditor';
import Applications from './pages/Applications';
import Contacts from './pages/Contacts';
import Settings from './pages/Settings';
import Preferences from './pages/Preferences';
import Sidebar from './components/Sidebar';
import Header from './components/Header';

function App() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="flex">
        <Sidebar />
        <div className="flex-1 flex flex-col">
          <Header />
          <main className="flex-1 p-6">
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/jobs" element={<Jobs />} />
              <Route path="/resumes" element={<Resumes />} />
              <Route path="/resumes/analysis" element={<ResumeAnalysisDashboard />} />
              <Route path="/resumes/optimization" element={<ResumeOptimization />} />
              <Route path="/resumes/optimization/:resumeId/suggestions" element={<SuggestionEditor />} />
              <Route path="/resumes/:resumeId/versions" element={<ResumeVersionHistory />} />
              <Route path="/resumes/:resumeId/cover-letter" element={<CoverLetterEditor />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="/preferences" element={<Preferences />} />
              <Route path="/applications" element={<Applications />} />
              <Route path="/contacts" element={<Contacts />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="*" element={<div className="text-center py-12">Page not found</div>} />
            </Routes>
          </main>
        </div>
      </div>
    </div>
  );
}

export default App;

import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import './index.css';
import { ActiveProfileProvider } from './contexts/ActiveProfileContext';

createRoot(document.getElementById('root') as HTMLElement).render(
  <React.StrictMode>
    <BrowserRouter>
      <ActiveProfileProvider>
        <App />
      </ActiveProfileProvider>
    </BrowserRouter>
  </React.StrictMode>
);
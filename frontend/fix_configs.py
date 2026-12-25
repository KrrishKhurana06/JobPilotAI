#!/usr/bin/env python3
import os

# Write postcss.config.cjs
postcss_content = '''module.exports = require("tailwindcss");
'''
with open(r'e:/Development/JobPilotAI/frontend/postcss.config.cjs', 'w', encoding='utf-8', newline='\n') as f:
    f.write(postcss_content)

# Write vite.config.mts
vite_content = '''import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    open: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        secure: false,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: true,
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom'],
        },
      },
    },
  },
});
'''
with open(r'e:/Development/JobPilotAI/frontend/vite.config.mts', 'w', encoding='utf-8', newline='\n') as f:
    f.write(vite_content)

print("Files written successfully")
'''

print("Script created successfully")
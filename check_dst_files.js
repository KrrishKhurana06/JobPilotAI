require('fs');
const { execSync } = require('child_process');
const glob = require('glob');

const files = [
  'src/App.d.ts',
  'src/api.d.ts',
  'src/components/Header.d.ts',
  'src/components/Sidebar.d.ts',
  'src/contexts/ActiveProfileContext.d.ts',
  'src/hooks/useApi.d.ts',
  'src/main.d.ts',
  'src/pages/Applications.d.ts',
  'src/pages/Contacts.d.ts',
  'src/pages/Dashboard.d.ts',
  'src/pages/Jobs.d.ts',
  'src/pages/Preferences.d.ts',
  'src/pages/Profile.d.ts',
  'src/pages/ProfileNew.d.ts',
  'src/pages/Resumes.d.ts',
  'src/pages/Settings.d.ts'
];

console.log('Stale .d.ts files that need removal:');
files.forEach(f => {
  const full = 'frontend/' + f;
  if (fs.existsSync(full)) {
    const stat = fs.statSync(full);
    console.log('  EXISTS:', f, '(' + stat.size + ' bytes)');
  }
});
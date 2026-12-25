require('fs');
['check_dst_files.js', 'remove_dst.js', 'cleanup_temp.js'].forEach(f => {
  if (fs.existsSync(f)) fs.unlinkSync(f);
});
console.log('Cleaned up temp files');

// Remove stale .d.ts files
const { execSync } = require('child_process');
try {
  execSync('git checkout -- frontend/src/**/*.d.ts 2>nul || true', { cwd: process.cwd() });
  console.log('Restored .d.ts files (if any)');
} catch(e) {}

// Just list what .d.ts files exist
const glob = require('glob');
const files = glob.sync('frontend/src/**/*.d.ts');
console.log('Stale .d.ts files exist:', files.length);
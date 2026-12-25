require('fs');

// Remove stale .d.ts files that cause TS6305 errors
const glob = require('glob');
const files = glob.sync('frontend/src/**/*.d.ts');

console.log('Removing stale declaration files:');
files.forEach(f => {
  if (fs.existsSync(f)) {
    const stat = fs.statSync(f);
    console.log('  REMOVING:', f, '(' + stat.size + ' bytes)');
    fs.unlinkSync(f);
  }
});

console.log('Done. Removed', files.length, 'files.');
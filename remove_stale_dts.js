require('fs');

// Find and display stale .d.ts files
const glob = require('glob');
const files = glob.sync('frontend/src/**/*.d.ts');

console.log('Stale .d.ts files found:', files.length);
files.forEach(f => {
  const stat = fs.statSync(f);
  console.log('  ', f, '(' + stat.size + ' bytes, modified ' + stat.mtime.toISOString() + ')');
});

// Remove them - they are stale and causing TS6305 errors
console.log('\nRemoving stale declaration files...');
files.forEach(f => {
  fs.unlinkSync(f);
  console.log('  REMOVED:', f);
});

console.log('\nDone. Run tsc --noEmit to verify.');
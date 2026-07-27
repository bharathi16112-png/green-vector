const fs = require('fs');
const path = require('path');

function walk(dir, done) {
  let results = [];
  fs.readdir(dir, function(err, list) {
    if (err) return done(err);
    let pending = list.length;
    if (!pending) return done(null, results);
    list.forEach(function(file) {
      file = path.resolve(dir, file);
      fs.stat(file, function(err, stat) {
        if (stat && stat.isDirectory()) {
          walk(file, function(err, res) {
            results = results.concat(res);
            if (!--pending) done(null, results);
          });
        } else {
          results.push(file);
          if (!--pending) done(null, results);
        }
      });
    });
  });
}

walk(path.resolve(__dirname, 'apps/web/src'), function(err, results) {
  if (err) throw err;
  results.forEach(file => {
    if (!file.endsWith('.ts') && !file.endsWith('.tsx')) return;
    
    const content = fs.readFileSync(file, 'utf8');
    const webDir = path.resolve(__dirname, 'apps/web');
    const relPath = path.relative(webDir, file);
    // +1 to go out of apps/web to root
    const depth = relPath.split(path.sep).length; 
    const newImportPath = '../'.repeat(depth) + 'packages/types';
    
    const newContent = content.replace(/import\s+(type\s+)?{([^}]+)}\s+from\s+['"].*?packages\/types['"];?/g, 
      (match, p1, p2) => `import ${p1 || ''}{${p2}} from '${newImportPath}';`);
      
    if (newContent !== content) {
      fs.writeFileSync(file, newContent, 'utf8');
      console.log('Fixed', file);
    }
  });
});

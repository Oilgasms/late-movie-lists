// Runs the app's own list reader over the files here, so a list it would turn down never gets pushed.
const fs = require('fs'), path = require('path'), at = f => path.join(__dirname, '..', f), v = JSON.parse(fs.readFileSync(at('version.json')));
const window = {}, localStorage = {};
for (const k of ['music', 'movies', 'crafts', 'archive', 'xtreme', 'fire']) { const s = fs.readFileSync(at(k + '.json'), 'utf8'); if (JSON.parse(s).v !== v[k]) throw new Error(k + ' and version.json disagree'); localStorage['list-' + k] = s; }
new Function('window', 'localStorage', fs.readFileSync(path.join(__dirname, 'lists.js'), 'utf8'))(window, localStorage);
const bad = ['music', 'movies', 'crafts', 'archive', 'xtreme', 'fire'].filter(k => !localStorage['list-' + k] || window.LISTS.got[k] !== v[k]);
if (bad.length) { console.error('Refused: ' + bad.join(', ')); process.exit(1); }
const ids = window.TUNES.map(t => t[4]); if (new Set(ids).size !== ids.length) { console.error('A song is in twice'); process.exit(1); }
console.log('The app accepts all six lists:', window.TUNES.length, 'songs,', window.FILMS.length, 'films,', window.CRAFTS.length, 'craft shows,', window.REELS.length, 'archive shows,', window.XTREME.length, 'xtreme shows,', window.FIRES.length, 'fireplace shows.', Math.round(Object.values(localStorage).join('').length / 1024), 'KB');

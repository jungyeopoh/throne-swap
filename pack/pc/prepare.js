/* 저장소의 게임 파일을 game/ 으로 옮긴다(art/_orig·docs·tools 빼고). 이 판의 표시: 스토브, 처음 언어 한국어 */
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..'), OUT = path.join(__dirname, 'game');
fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
const copy = (rel) => { const s = path.join(ROOT, rel), d = path.join(OUT, rel); if (!fs.existsSync(s)) return; const st = fs.statSync(s);
  if (st.isDirectory()) { if (/(^|[\\/])_orig$/.test(rel)) return; fs.mkdirSync(d, { recursive: true }); for (const n of fs.readdirSync(s)) copy(path.join(rel, n)); }
  else fs.copyFileSync(s, d); };
for (const r of ['art', 'fonts', 'favicon.ico', 'manifest.webmanifest', 'manifest.en.webmanifest', 'LICENSE.md', 'THIRD_PARTY_NOTICES.md']) copy(r);
let html = fs.readFileSync(process.env.THRONE_SRC || path.join(ROOT, 'index.html'), 'utf8');
html = html.split('https://jungyeopoh.github.io/throne-swap/').join('');
html = html.replace('<script>', "<script>window.THRONE_BUILD={store:'stove',lang:'ko'};");
fs.writeFileSync(path.join(OUT, 'index.html'), html);
console.log('game/ 준비됨');

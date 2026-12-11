/* 역전의 왕좌 · PC 판(스토브인디용 윈도 판, P5). 바깥 주소를 부르지 않는다. 광고는 꺼져 있다(게임의 AD.mode='off' 그대로).
   세이브: 게임은 localStorage와 함께 이 껍데기의 save.json(윈도 %APPDATA%/ThroneSwap/save.json)에도 쓰고, 켤 때 둘 중 더 멀리 간 쪽을 고른다(index.html의 SVL). */
const { app, BrowserWindow, ipcMain, Menu, screen, session } = require('electron');
const path = require('path'), fs = require('fs');

app.setName('ThroneSwap');
const DIR = path.join(app.getPath('appData'), 'ThroneSwap');
app.setPath('userData', DIR);
const FILE = path.join(DIR, 'save.json');

function readSave() { try { return fs.readFileSync(FILE, 'utf8'); } catch (e) { return null; } }
/* 임시 파일에 쓰고 이름을 바꾼다: 쓰다가 꺼져도 save.json이 깨지지 않는다 */
function writeSave(txt) {
  try { fs.mkdirSync(DIR, { recursive: true }); const tmp = FILE + '.tmp'; fs.writeFileSync(tmp, txt, 'utf8'); fs.renameSync(tmp, FILE); return true; }
  catch (e) { return false; }
}
ipcMain.on('save-read', e => { e.returnValue = readSave(); });
ipcMain.on('save-write', (e, txt) => { e.returnValue = writeSave(String(txt)); });
/* F11, Alt+Enter: 전체 화면(키는 preload.js가 받아 넘긴다) */
ipcMain.on('toggle-fs', e => { const w = BrowserWindow.fromWebContents(e.sender); if (!w) return; w.setFullScreen(!w.isFullScreen()); if (process.env.THRONE_TEST) console.log('fullscreen-toggle', w.isFullScreen()); });

/* 크로뮴의 백그라운드 통신(구성 요소 업데이트 등)도 끈다 */
for (const sw of ['disable-background-networking', 'disable-component-update', 'disable-domain-reliability', 'no-pings']) app.commandLine.appendSwitch(sw);
Menu.setApplicationMenu(null);

function create() {
  const wa = screen.getPrimaryDisplay().workAreaSize;
  let k = Math.floor(Math.min(wa.width / 1152, (wa.height - 32) / 648));
  if (k < 1) k = Math.max(0.5, Math.floor(Math.min(wa.width / 1152, (wa.height - 32) / 648) * 4) / 4);
  const win = new BrowserWindow({
    width: Math.round(1152 * k), height: Math.round(648 * k), useContentSize: true, backgroundColor: '#140c1d',
    title: '역전의 왕좌', autoHideMenuBar: true, icon: path.join(__dirname, 'game', 'art', 'icon-512.png'),
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: false, spellcheck: false }
  });
  /* 바깥 주소는 하나도 부르지 않는다 */
  session.defaultSession.webRequest.onBeforeRequest({ urls: ['http://*/*', 'https://*/*', 'ws://*/*', 'wss://*/*'] }, (d, cb) => cb({ cancel: true }));
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith('file:')) e.preventDefault(); });
  /* 끌 때 마지막 저장: 게임이 beforeunload에서 save.json에 동기로 쓴다(index.html P5) */
  win.loadFile(path.join(__dirname, 'game', 'index.html'));
}

app.whenReady().then(create);
app.on('window-all-closed', () => app.quit());

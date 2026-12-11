/* 게임에 저장소 하나만 건넨다(index.html의 SVL이 window.THRONE_HOST를 찾는다) */
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('THRONE_HOST', {
  platform: 'pc',
  readSave: () => ipcRenderer.sendSync('save-read'),
  writeSave: t => ipcRenderer.sendSync('save-write', t)
});
/* F11, Alt+Enter: 전체 화면 켜고 끄기. 게임보다 먼저 받아서 게임에는 넘기지 않는다 */
window.addEventListener('keydown', e => {
  if (e.key === 'F11' || (e.altKey && e.key === 'Enter')) { e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) ipcRenderer.send('toggle-fs'); }
}, true);

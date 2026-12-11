/* 윈도 판을 만든다: node pack.js → dist/pc/ThroneSwap-win-x64.zip (저장소 맨 위의 dist/). 깃허브 액션(윈도 러너)에서도 같은 명령을 쓴다 */
const { execSync } = require('child_process');
const fs = require('fs'), path = require('path');
const { packager } = require('@electron/packager');
const OUT = path.join(__dirname, '..', '..', 'dist', 'pc');
(async () => {
  require('./prepare.js');
  const [dir] = await packager({
    dir: __dirname, name: 'ThroneSwap', executableName: 'ThroneSwap', platform: 'win32', arch: 'x64', out: OUT, overwrite: true,
    asar: true, icon: path.join(__dirname, 'icon.ico'), appCopyright: '© 2026 클로드맨',
    win32metadata: { CompanyName: '클로드맨', ProductName: '역전의 왕좌', FileDescription: '역전의 왕좌', InternalName: 'ThroneSwap', OriginalFilename: 'ThroneSwap.exe' },
    ignore: [/^\/node_modules($|\/)/, /^\/prepare\.js$/, /^\/pack\.js$/, /^\/icon\.ico$/, /^\/\.gitignore$/, /^\/test($|\/)/]
  });
  /* 언어 파일은 한국어와 영어만 남긴다(약 40MB 줄어듦) */
  const loc = path.join(dir, 'locales');
  for (const f of fs.readdirSync(loc)) if (!['ko.pak', 'en-US.pak'].includes(f)) fs.rmSync(path.join(loc, f));
  /* 게임의 라이선스 파일을 맨 위에도 둔다(Electron의 LICENSE, LICENSES.chromium.html은 이미 있다) */
  for (const f of ['LICENSE.md', 'THIRD_PARTY_NOTICES.md']) fs.copyFileSync(path.join(__dirname, 'game', f), path.join(dir, f));
  fs.copyFileSync(path.join(__dirname, 'game', 'fonts', 'OFL.txt'), path.join(dir, 'FONT_LICENSE_OFL.txt'));
  if (process.env.NO_ZIP) { console.log('만듦:', dir); return; }  /* 깃허브 액션은 폴더를 올리면 알아서 zip으로 묶는다 */
  const zip = path.join(OUT, 'ThroneSwap-win-x64.zip');
  fs.rmSync(zip, { force: true });
  if (process.platform === 'win32') execSync(`powershell -NoProfile -Command "Compress-Archive -Path '${dir}\\*' -DestinationPath '${zip}'"`, { stdio: 'inherit' });
  else execSync(`cd "${dir}" && zip -qr -9 "${zip}" .`, { stdio: 'inherit', shell: '/bin/bash' });
  console.log('만듦:', zip, (fs.statSync(zip).size / 1048576).toFixed(1) + 'MB');
})().catch(e => { console.error(e); process.exit(1); });

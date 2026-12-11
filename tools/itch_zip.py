#!/usr/bin/env python3
"""itch.io(브라우저 판)에 올릴 zip을 만든다. 한 줄로:

    python3 tools/itch_zip.py

- zip의 맨 위에 index.html. art(art/_orig 빼고)와 fonts, sw.js, manifest, favicon, 라이선스 글을 넣는다. docs·tools·.git은 넣지 않는다.
- zip 안의 index.html에서는 깃허브 주소를 지운다(그 판에서는 쓰이지도 보이지도 않는다).
- 검사: 50MB 이하, 파일 1,500개 이하, 코드 파일(html·js·css·json·webmanifest)에 바깥 주소(http://, https://)와 / 로 시작하는 경로가 없는지.
- --lang ko|en: 그 판의 처음 언어(L2). itch 판은 en이 기본.
결과: dist/throne-swap-itch.zip
"""
import argparse, io, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = ['index.html', 'sw.js', 'manifest.webmanifest', 'manifest.en.webmanifest', 'favicon.ico', 'thumb.png', 'LICENSE.md', 'THIRD_PARTY_NOTICES.md']
DIRS = ['art', 'fonts']
SKIP = re.compile(r'(^|/)(_orig|\.git|__pycache__)(/|$)|\.DS_Store$')
CODE = re.compile(r'\.(html|js|css|json|webmanifest)$')
GH = 'https://jungyeopoh.github.io/throne-swap/'


def files():
    for f in TOP:
        if os.path.isfile(os.path.join(ROOT, f)):
            yield f
    for d in DIRS:
        for base, _, names in os.walk(os.path.join(ROOT, d)):
            for n in sorted(names):
                rel = os.path.relpath(os.path.join(base, n), ROOT).replace(os.sep, '/')
                if not SKIP.search(rel):
                    yield rel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'dist', 'throne-swap-itch.zip'))
    ap.add_argument('--lang', default='en', choices=['ko', 'en'], help='처음 켤 때의 언어(기기에 고른 언어가 없을 때)')
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    bad, total, n = [], 0, 0
    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED) as z:
        for rel in files():
            data = open(os.path.join(ROOT, rel), 'rb').read()
            if rel == 'index.html':
                s = data.decode('utf-8').replace(GH, '')
                s = s.replace('<script>', f"<script>window.THRONE_BUILD={{store:'itch',lang:'{a.lang}'}};", 1)
                data = s.encode('utf-8')
            if CODE.search(rel):
                s = data.decode('utf-8', 'replace')
                for m in re.finditer(r'https?://[^\s\'"`)<>]+', s):
                    bad.append(f'{rel}: 바깥 주소 {m.group(0)[:60]}')
                for m in re.finditer(r'''(?:src|href)\s*=\s*["']/(?!/)|url\(\s*["']?/(?!/)''', s):
                    bad.append(f'{rel}: / 로 시작하는 경로 {s[m.start():m.start()+40]}')
            z.writestr(rel, data)
            total += len(data); n += 1
    size = os.path.getsize(a.out)
    if size > 50 * 1024 * 1024:
        bad.append(f'zip이 50MB를 넘는다: {size/1e6:.1f}MB')
    if n > 1500:
        bad.append(f'파일이 1,500개를 넘는다: {n}개')
    print(f'{a.out}: 파일 {n}개, 풀면 {total/1e6:.1f}MB, zip {size/1e6:.1f}MB, 처음 언어 {a.lang}')
    if bad:
        print('문제:'); [print(' -', b) for b in bad]; sys.exit(1)
    print('검사 통과: 바깥 주소 0, 상대 경로만, 50MB 이하')


if __name__ == '__main__':
    main()

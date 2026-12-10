#!/usr/bin/env python3
"""그림 확인 도구 (G-9). art/ 의 새 그림을 docs/ART_SPEC.md 규격으로 잰다.

  python3 tools/art_check.py            # 재기만 한다
  python3 tools/art_check.py --fix      # 크기·형식만 틀린 것을 고친다(원본은 art/_orig/ 에 남긴다)
  python3 tools/art_check.py --add      # 맞는 그림을 art/manifest.json 에 적는다
  python3 tools/art_check.py --fix --add

필요한 것: Python 3, Pillow (pip install pillow)
"""
import json, os, re, shutil, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'art')
MAN = os.path.join(ART, 'manifest.json')

# 게임에 넣는 초상: 화면에서 가장 크게 그려도 세로 650픽셀쯤이라 가로 512(세로 768)면 충분하다. 원본(1024×1536)은 art/_orig/에 남는다
PT_W, PT_KB = 512, 96
PT = re.compile(r'^pt_(hero_helm|lord_mask|hero_face|lord_face|mira|iris|vesper|nenia|alba|bella|kalen|nona|nomeba|nmeba)_(base|smile|shock|grim|s[1-9]\d?)\.(webp|png)$')
CG = re.compile(r'^cg_(010|020|040|050|070|080a|080b|090|100_dusk|100_lamps|100_sleep)\.(webp|png|jpg|jpeg)$')
MOB = re.compile(r'^(abyss|realm)_(?:(walker|flyer|shooter)_a(?:[2-9]|10)|(guard|burst)(?:_a(?:[2-9]|10))?)\.(png|webp)$')
mob_base = lambda m: f"{m.group(1)}_{m.group(2) or 'walker'}"  # 새 졸개(guard·burst)는 걷는 졸개 칸을 따른다
COS = re.compile(r'^(hero|lord)_c([2-9])\.(webp|png)$')
SHEET = re.compile(r'^(vesper|nenia|alba|bella|kalen|nona)\.(webp|png)$')
BG = re.compile(r'^bg_(crack|edge_far|edge_mid|edge_near)\.(webp|png)$')
EXPR = {'hero_helm': 'base grim', 'lord_mask': 'base grim', 'hero_face': 'base smile shock grim', 'lord_face': 'base smile shock grim',
        'mira': 'base smile shock grim', 'iris': 'base smile shock grim', 'vesper': 'base smile', 'nenia': 'base smile',
        'alba': 'base smile', 'bella': 'base smile', 'kalen': 'base smile', 'nona': 'base smile', 'nomeba': 'base grim', 'nmeba': 'base grim'}


def alpha_of(im):
    return im.getchannel('A') if im.mode in ('RGBA', 'LA') or 'transparency' in im.info else None


def corners_clear(a):
    w, h = a.size
    return all(a.getpixel(p) == 0 for p in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)])


def pt_clear(a):
    """초상: 무릎 위에서 잘린 그림이라 아래 가장자리는 몸이 닿아도 된다. 위 두 모서리가 비고(알파 8 이하) 그림의 10% 넘게 투명하면 투명 배경으로 본다"""
    w, h = a.size
    if any(a.getpixel(p) > 8 for p in [(0, 0), (w - 1, 0)]):
        return False
    hist = a.histogram()
    return sum(hist[:16]) / (w * h) >= 0.10


def solid_bg(im):
    """불투명한 초상의 배경이 단색인가: 가장자리 점들의 색이 서로 가까우면 그 색을 돌려준다"""
    rgb = im.convert('RGB'); w, h = rgb.size
    pts = [(x, 0) for x in range(0, w, max(1, w // 16))] + [(0, y) for y in range(0, h, max(1, h // 16))] + [(w - 1, y) for y in range(0, h, max(1, h // 16))]
    cs = [rgb.getpixel(p) for p in pts]
    mean = tuple(sum(c[i] for c in cs) / len(cs) for i in range(3))
    near = sum(1 for c in cs if sum(abs(c[i] - mean[i]) for i in range(3)) < 36)
    return tuple(round(v) for v in mean) if near >= len(cs) * 0.85 else None


def cut_bg(im, col, tol=40):
    """가장자리에서 이어진, 배경색에 가까운 곳만 투명하게 딴다(몸 안쪽의 같은 색은 남긴다). 경계는 1칸 부드럽게"""
    import numpy as np
    from PIL import ImageDraw, ImageFilter
    rgba = im.convert('RGBA'); a = np.asarray(rgba).astype(np.int16)
    d = np.abs(a[:, :, :3] - np.array(col, dtype=np.int16)).sum(axis=2)
    near = Image.fromarray(((d < tol) * 255).astype(np.uint8), 'L').copy()
    h, w = d.shape
    for x in range(0, w, 4):
        for y in (0, h - 1):
            if near.getpixel((x, y)) == 255: ImageDraw.floodfill(near, (x, y), 128)
    for y in range(0, h, 4):
        for x in (0, w - 1):
            if near.getpixel((x, y)) == 255: ImageDraw.floodfill(near, (x, y), 128)
    bg = (np.asarray(near) == 128)
    alpha = np.where(bg, 0, a[:, :, 3]).astype(np.uint8)
    am = Image.fromarray(alpha, 'L').filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    out = rgba.copy(); out.putalpha(Image.fromarray(np.minimum(np.asarray(am), alpha).astype(np.uint8), 'L'))
    return out


def segments(a, axis_len, proj):
    """불투명 칸이 이어진 구간들"""
    segs, start = [], None
    for i in range(axis_len):
        on = proj[i] > 0
        if on and start is None:
            start = i
        if not on and start is not None:
            segs.append([start, i]); start = None
    if start is not None:
        segs.append([start, axis_len])
    return segs


def frames_in_strip(im):
    a = im.getchannel('A').point(lambda v: 255 if v > 40 else 0)
    w, h = a.size
    col = [0] * w
    px = a.load()
    for x in range(w):
        for y in range(0, h, 2):
            if px[x, y]:
                col[x] = 1; break
    segs = segments(a, w, col)
    # 가까운 조각(한 몸의 떨어진 부분)은 합친다: 간격이 전체 폭의 2% 안쪽
    merged = []
    for sgm in segs:
        if merged and sgm[0] - merged[-1][1] < max(3, w * 0.02):
            merged[-1][1] = sgm[1]
        else:
            merged.append(sgm)
    merged = [m for m in merged if m[1] - m[0] > w * 0.01]
    out = []
    for x0, x1 in merged:
        box = a.crop((x0, 0, x1, h)).getbbox()
        if box:
            out.append((x0, box[1], x1, box[3]))
    return out


def load_man():
    with open(MAN, encoding='utf-8') as f:
        return json.load(f)


def base_cell(man, key):
    v = man['sprites'].get(key) or {}
    if 'fw' in v:
        return v['fw'], v['fh']
    im = Image.open(os.path.join(ART, v['src']))
    gx, gy = v.get('grid', [4, 1])
    return im.width // gx, im.height // gy


def content_h(man, key):
    v = man['sprites'][key]
    im = Image.open(os.path.join(ART, v['src'])).convert('RGBA')
    fr = frames_in_strip(im)
    return max(f[3] - f[1] for f in fr) if fr else None


def check(name, man):
    """(맞음?, 까닭 목록, 고칠 수 있는가, manifest 자리와 값)"""
    if not any(P.match(name) for P in (PT, CG, MOB, COS, SHEET, BG)):
        return None
    path = os.path.join(ART, name)
    im = Image.open(path)
    w, h = im.size
    why, fixable = [], False
    m = PT.match(name)
    if m:
        key, emo = m.group(1), m.group(2)
        if emo.startswith('s') and emo[1:].isdigit():
            if key not in ('mira', 'iris', 'vesper', 'nenia', 'alba', 'bella'):
                why.append(f'만남 그림(_sN)은 문턱지기 여섯만 가진다')
        elif emo not in EXPR[key].split():
            why.append(f'{key}에는 {emo} 표정이 없다(있는 것: {EXPR[key]})')
        a = alpha_of(im)
        if a is None or not pt_clear(a.convert('L')):
            if solid_bg(im) is not None:
                why.append('배경이 단색이다(--fix로 투명하게 딴다)'); fixable = True
            else:
                why.append('투명 배경이 아니다(배경이 단색이 아니라 도구로 딸 수 없다)')
        if abs(h / w - 1.5) > 0.08:
            why.append(f'비율이 2:3이 아니다({w}×{h})')
        if w < 512:
            why.append(f'너무 작다({w}×{h}, 1024×1536 권장)')
        if not name.endswith('.webp') or os.path.getsize(path) > PT_KB * 1024 or w > PT_W:
            why.append(f'게임용 크기가 아니다(webp, 가로 {PT_W}, {PT_KB}KB 안쪽으로 줄인다)'); fixable = True
        return not why, why, fixable, ('portraits', f'{key}_{emo}', re.sub(r'\.\w+$', '.webp', name))
    m = CG.match(name)
    if m:
        a = alpha_of(im)
        if a is not None and a.convert('L').getextrema()[0] < 250:
            why.append('투명한 곳이 있다(장면 그림은 불투명)')
        if (w, h) != (1152, 648) or not name.endswith('.webp'):
            why.append(f'{w}×{h} → 1152×648 webp로 줄여야 한다'); fixable = True
        return not why, why, fixable, ('cg', 'cg_' + m.group(1), re.sub(r'\.\w+$', '.webp', name))
    m = MOB.match(name)
    if m:
        base = mob_base(m)
        a = alpha_of(im)
        if a is None:
            why.append('투명 배경이 아니다')
            return False, why, False, None
        fr = frames_in_strip(im.convert('RGBA'))
        if len(fr) != 4:
            why.append(f'4장 띠가 아니다(찾은 장: {len(fr)})')
            return False, why, False, None
        fw, fh = base_cell(man, base)
        if (w, h) != (fw * 4, fh):
            why.append(f'칸 크기가 기본 졸개({fw}×{fh})와 다르다'); fixable = True
        else:
            for i, f in enumerate(fr):
                if f[3] < fh - 2:
                    why.append(f'{i + 1}번째 장의 발이 칸 아래에 닿지 않는다'); fixable = True; break
        return not why, why, fixable, ('sprites', name.rsplit('.', 1)[0], {'src': name if name.endswith('.png') else name, 'grid': [4, 1]})
    m = COS.match(name) or SHEET.match(name)
    if m:
        key = name.rsplit('.', 1)[0]
        basek = m.group(1) if COS.match(name) else 'mira'
        rows = 8 if basek == 'lord' else 7
        a = alpha_of(im)
        if a is None:
            why.append('투명 배경이 아니다')
            return False, why, False, None
        cw, ch = w // 6, h // rows
        if w % 6 or h % rows:
            why.append(f'{w}×{h}가 6칸×{rows}줄로 나누어떨어지지 않는다')
        bv = (man['sprites'].get(key) if SHEET.match(name) else None) or man['sprites'].get(basek, {})
        need = {}
        for an, (row, n, fps) in (bv.get('anims') or {}).items():
            need[row] = max(need.get(row, 0), n)
        A = a.convert('L').point(lambda v: 255 if v > 40 else 0)
        bad = []
        for r in range(rows):
            for c in range(need.get(r, 0)):
                box = A.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)).getbbox()
                if not box:
                    bad.append(f'{r + 1}줄 {c + 1}칸이 비었다'); continue
                if box[3] < ch * 0.88:
                    bad.append(f'{r + 1}줄 {c + 1}칸 발이 칸 아래에서 떠 있다')
                cx = (box[0] + box[2]) / 2 / cw
                if not 0.3 < cx < 0.7:
                    bad.append(f'{r + 1}줄 {c + 1}칸 몸이 가운데가 아니다')
        why += bad[:6] + ([f'…그 밖에 {len(bad) - 6}곳'] if len(bad) > 6 else [])
        val = {'src': name, 'grid': [6, rows]}
        if SHEET.match(name):
            val = None  # 지금 줄의 src가 같은 이름이면 그대로
        return not why, why, False, ('sprites', key, val)
    m = BG.match(name)
    if m:
        k = m.group(1)
        want = (1944, 648) if k in ('crack', 'edge_far') else (972, 648)
        if (w, h) != want:
            why.append(f'{w}×{h} → {want[0]}×{want[1]}'); fixable = True
        a = alpha_of(im)
        if k != 'edge_far' and a is None:
            why.append('투명 배경이 아니다(겹치는 층)')
        return not why, why, fixable, ('bg', 'crack' if k == 'crack' else 'edge', name)
    return None


def fix(name, man):
    path = os.path.join(ART, name)
    os.makedirs(os.path.join(ART, '_orig'), exist_ok=True)
    shutil.copy2(path, os.path.join(ART, '_orig', name))
    im = Image.open(path)
    if PT.match(name):
        a = alpha_of(im)
        if a is None or not pt_clear(a.convert('L')):
            col = solid_bg(im)
            if col is not None:
                im = cut_bg(im, col)
        im = im.convert('RGBA')
        if im.width > PT_W:
            im = im.resize((PT_W, round(im.height * PT_W / im.width)), Image.LANCZOS)
        out = re.sub(r'\.\w+$', '.webp', name)
        for q in (76, 70, 64, 58, 52, 46):
            im.save(os.path.join(ART, out), 'WEBP', quality=q, alpha_quality=60, method=6)
            if os.path.getsize(os.path.join(ART, out)) <= PT_KB * 1024:
                break
        if out != name:
            os.remove(path)
        return out
    if CG.match(name):
        im = im.convert('RGB')
        w, h = im.size
        if w / h > 16 / 9:
            nw = round(h * 16 / 9); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = round(w * 9 / 16); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        im = im.resize((1152, 648), Image.LANCZOS)
        out = re.sub(r'\.\w+$', '.webp', name)
        im.save(os.path.join(ART, out), 'WEBP', quality=86, method=6)
        if out != name:
            os.remove(path)
        return out
    m = MOB.match(name)
    if m:
        base = mob_base(m)
        fw, fh = base_cell(man, base)
        tgt = content_h(man, base) or round(fh * 0.8)
        im = im.convert('RGBA')
        fr = frames_in_strip(im)
        mh = max(f[3] - f[1] for f in fr)
        k = tgt / mh
        k = min(k, min((fw - 2) / (f[2] - f[0]) for f in fr))
        strip = Image.new('RGBA', (fw * 4, fh), (0, 0, 0, 0))
        for i, (x0, y0, x1, y1) in enumerate(fr):
            part = im.crop((x0, y0, x1, y1))
            nw, nh = max(1, round(part.width * k)), max(1, round(part.height * k))
            part = part.resize((nw, nh), Image.LANCZOS)
            a = part.getchannel('A').point(lambda v: 255 if v > 110 else 0)
            part.putalpha(a)
            strip.alpha_composite(part, (i * fw + (fw - nw) // 2, fh - nh))
        out = re.sub(r'\.\w+$', '.png', name)
        strip.save(os.path.join(ART, out))
        if out != name:
            os.remove(path)
        return out
    if BG.match(name):
        k = BG.match(name).group(1)
        want = (1944, 648) if k in ('crack', 'edge_far') else (972, 648)
        im.resize(want, Image.LANCZOS).save(path)
        return name
    return name


def main():
    args = set(sys.argv[1:])
    man = load_man()
    # manifest에 적혀 있는데 파일이 없는 것(콘솔 오류의 원인)
    listed = []
    for k, v in man.get('sprites', {}).items():
        listed.append(v['src'])
    for v in man.get('portraits', {}).values():
        listed.append(v)
    for v in man.get('cg', {}).values():
        listed.append(v)
    for v in man.get('bg', {}).values():
        listed += v
    for v in man.get('tiles', {}).values():
        listed += list(v.values())
    missing = [f for f in listed if not os.path.exists(os.path.join(ART, f))]
    for f in missing:
        print(f'안 맞음  manifest.json에 적혔는데 파일이 없다: {f}')
    adds, nok = [], 0
    names = sorted(n for n in os.listdir(ART) if os.path.isfile(os.path.join(ART, n)))
    for name in names:
        r = check(name, man)
        if r is None:
            continue
        ok, why, fixable, entry = r
        if not ok and fixable and '--fix' in args:
            name = fix(name, man)
            r = check(name, man)
            ok, why, fixable, entry = r
            if entry and entry[0] == 'sprites' and isinstance(entry[2], dict):
                entry[2]['src'] = name
        if ok:
            print(f'맞음    {name}')
            if entry and entry[2] is not None:
                kind, key, val = entry
                cur = man.get(kind, {}).get(key)
                if not (cur == val or (kind == 'bg' and val in (cur or [])) or (kind == 'sprites' and isinstance(cur, dict) and cur.get('src') == val.get('src'))):
                    adds.append(entry)
        else:
            nok += 1
            print(f'안 맞음  {name}: ' + ' / '.join(why) + ('  (--fix로 고칠 수 있다)' if fixable and '--fix' not in args else ''))
    if '--add' in args and adds:
        for kind, key, val in adds:
            if kind == 'bg':
                lst = man.setdefault('bg', {}).setdefault(key, [])
                if key == 'edge':
                    order = ['bg_edge_far', 'bg_edge_mid', 'bg_edge_near']
                    lst = [x for x in lst if x != val] + [val]
                    lst.sort(key=lambda x: next((i for i, o in enumerate(order) if x.startswith(o)), 9))
                    man['bg'][key] = lst
                elif val not in lst:
                    lst.append(val)
            else:
                man.setdefault(kind, {})[key] = val
        with open(MAN, 'w', encoding='utf-8') as f:
            json.dump(man, f, ensure_ascii=False, indent=1)
        print(f'manifest.json에 {len(adds)}줄을 적었다.')
    elif adds:
        print('적을 줄(--add):')
        for kind, key, val in adds:
            print(f'  {kind}: "{key}": {json.dumps(val, ensure_ascii=False)}')
    sys.exit(1 if (nok or missing) else 0)


if __name__ == '__main__':
    main()

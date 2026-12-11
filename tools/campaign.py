#!/usr/bin/env python3
"""처음부터 이어서 도는 봇 (기획서 V-3 V5).

새 세이브에서 1탄부터 시작해, 쉬운 조작으로 걷기·점프·대시만 하며 끝까지(또는 정한 탄까지) 이어서 돈다.
- 카드: 새 스킬 > 스킬 레벨 > 수치.
- 같은 탄에서 5번 쓰러지면 환생한다(이번 삶에서 번 포인트가 있을 때). 환생 포인트는 특성(공격·체력·경험치·골드)에
  가장 싼 것부터 고르게 쓴다. 굳은살(몸이 달라지는 것)은 사지 않는다.
- 50탄의 선택은 "거둔다", 100탄은 [끝]. 이야기 장면과 크레딧은 넘긴다. 대장간과 갈림길은 쓰지 않는다.
- 낭떠러지와 가시는 끈다(기본값, --cliffs로 켬). 봇이 발판 구간에서 계속 떨어지기 때문이다(V-0의 검증과 같다).

쓰는 법 (docs/BOT.md에 자세히):
    pip install playwright && python -m playwright install chromium
    python3 tools/campaign.py --runs 2 --until 101 --out tools/out/run.json

게임 시간은 1초 = 60틱. 화면을 그리지 않고 틱만 돌리므로 실제 시간보다 훨씬 빠르다.
"""
import argparse, asyncio, json, os, re, shutil, socket, statistics, sys, tempfile, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETX = ''

HOOK = r"""
window.__ev=s=>eval(s);
window.__C=(()=>{
 const C={runs:0,ticks:0,att:[],fights:[],lives:[],dead:{},cur:null,fight:null,done:false,stuck:0,sig:'',note:[],lastMode:''};
 const pl=()=>player;
 const skSum=p=>Object.values((p&&p.sk&&p.sk.lv)||{}).reduce((a,b)=>a+(+b||0),0);
 C.snap=()=>{const p=pl();if(!p)return null;const e=Object.values(run.eq||{}).filter(Boolean);return{atk:+(p.st?p.st.atk:p.bs.atk),hp:Math.round(p.max||0),sk:skSum(p),lv:p.bs.lv,batk:p.bs.atk,bhp:p.bs.hp,eatk:+e.reduce((a,i)=>a+(i.atk||0),0).toFixed(1),ehp:e.reduce((a,i)=>a+(i.hp||0),0),tr:e.map(i=>i.tr)}};
 /* 판의 시작·끝·쓰러짐을 기록한다 */
 const _sc=startCycle;startCycle=function(){const r=_sc.apply(this,arguments);if(C.pr&&C.pr.on&&!SURV&&!DAILY&&!FRIEND&&DL()>C.pr.dmax){C.pr.on=false;C.pr.dl=DL();C.pr.min=+((C.ticks-C.pr.t)/3600).toFixed(1);C.presses.push(C.pr)}if(!SURV&&!DAILY&&!FRIEND){C.cur={dl:DL(),rb:S.rb.n,past:!!PAST,scut:!!SCUT(),new:DL()>(S.dmax||0),t0:C.ticks,st:null,role}}return r};
 const _sw=doSwap;doSwap=function(){if(C.cur){C.cur.t=C.ticks-C.cur.t0;C.cur.res='clear';C.att.push(C.cur);C.cur=null}return _sw.apply(this,arguments)};
 const _die=die;die=function(again){if(!again&&C.cur&&!SURV&&!DAILY&&!FRIEND){C.cur.t=C.ticks-C.cur.t0;C.cur.res='dead';C.att.push(C.cur);C.cur=null;const k=DL();C.dead[k]=(C.dead[k]||0)+1}return _die.apply(this,arguments)};
 const _cp=restoreCP;restoreCP=function(){const r=_cp.apply(this,arguments);if(!SURV&&!DAILY&&!FRIEND){C.cur={dl:DL(),rb:S.rb.n,past:!!PAST,scut:!!SCUT(),new:DL()>(S.dmax||0),t0:C.ticks,st:null,role,cp:1}}return r};
 const _rb=doRebirth;doRebirth=function(){const before={n:S.rb.n,dl:DL(),dmax:S.dmax||0,gain:rbGain(),t:C.ticks};const r=_rb.apply(this,arguments);if(S.rb.n>before.n){C.lives.push(before);C.dead={};C.pr={rb:S.rb.n,dmax:before.dmax,cards:0,other:0,on:true,t:C.ticks}}return r};
 C.pr=null;C.presses=[];C.cnt=()=>{if(C.pr&&C.pr.on){if(mode==='lvl'||mode==='pksum')C.pr.cards++;else C.pr.other++}};
 C.click=sel=>{const b=ov.querySelector(sel);if(b&&!b.disabled){const m0=mode;C.cnt();b.click();if(m0==='pksum'&&mode==='pksum'&&C.pr&&C.pr.on)C.pr.cards--;return true}return false};
 C.pickCard=()=>{if(C.click('[data-rs]'))return;C.cnt();const c=choices||[];let i=c.findIndex(q=>q&&q.t==='new');if(i<0)i=c.findIndex(q=>q&&q.t==='lv');if(i<0)i=0;pick(i)};
 C.spend=()=>{for(let g=0;g<400;g++){const t=S.rb.t,ks=['atk','hp','xp','gold'].filter(k=>t[k]<RBT[k].max&&S.rb.pts>=t[k]+1);if(!ks.length)break;ks.sort((a,b)=>t[a]-t[b]);const b=ov.querySelector(`[data-rbt="${ks[0]}"]`);if(!b||b.disabled)break;b.click()}};
 C.fightKind=()=>{if(typeof bossOn!=='undefined'&&bossOn&&boss&&boss.hp>0)return boss.throne?'throne':'boss';if(typeof mid!=='undefined'&&mid&&!mid.dead&&mid.hp>0&&(mid.intro||0)<=0)return 'mid';if(foes.some(f=>f.kp&&!f.dead))return 'kp';return null};
 C.track=()=>{if(mode!=='play')return;if(C.cur&&!C.cur.st&&!pendingLv)C.cur.st=C.snap();const k=C.fightKind();
  if(k&&(!C.fight||C.fight.k!==k)){if(C.fight)C.endFight();C.fight={k,dl:DL(),t0:C.ticks}}else if(!k&&C.fight)C.endFight()};
 C.fdiag=()=>{const f=C.fight;if(!f)return;const d=C.ticks-f.t0;if(d>0&&d%(60*60)===0&&d>=4*3600&&C.note.length<200){const b=f.k==='boss'||f.k==='throne'?boss:f.k==='mid'?mid:foes.find(q=>q.kp&&!q.dead);if(b)C.note.push({fight:f.k,dl:DL(),min:d/3600,hp:Math.round(b.hp),max:Math.round(b.max),fT:b.fT||0,healN:b.healN||0,sh:!!b.shieldOn,crown:Math.round(b.crownHP||0),ls:b.st?b.st.ls:0,php:Math.round(player.hp),pmax:Math.round(player.max),dx:Math.round(b.x-player.x),dy:Math.round(b.y-player.y),pk:player.k,bk:b.k,inv:b.inv||0})}};
 C.endFight=()=>{const f=C.fight;f.t=C.ticks-f.t0;if(f.t>60)C.fights.push(f);C.fight=null};
 C.ctl=()=>{
  if(cin){cinTap=1}
  if(mode==='play')return false;
  if(C.fight&&mode!=='ko')C.endFight();
  if(mode==='title'){if(C.click('[data-a=start]'))return true;return C.click('[data-primary]')}
  if(mode==='lvl'){C.pickCard();return true}
  if(mode==='talk'){if(talk){talk.i=talk.lines.length-1;talk.c=1e9;talk.t0=-99;talkNext()}return true}
  if(mode==='cut'){if(cut){if(cut.cred){cut.ct=Math.max(cut.ct,120);sceneSkip()}else{cut.t0=-99;sceneSkip()}}return true}
  if(mode==='tkc'){return C.click('[data-tk]')}
  if(mode==='choice'){return C.click('[data-a=ch-spare]')||C.click('[data-primary]')}
  if(mode==='end100'){return C.click('[data-a=end100]')}
  if(mode==='smith'){try{closeSmith()}catch(e){}return true}
  if(mode==='dead'){const k=DL();if((C.dead[k]||0)>=5&&rbGain()>0){if(C.click('[data-a=rebirth-d]')){C.spend();C.click('[data-a=rb-go]');C.click('[data-a=rb-go]');return true}}return C.click('[data-a=cp]')||C.click('[data-primary]')}
  if(mode==='pause'){try{togglePause()}catch(e){}return true}
  if(mode==='ko'||mode==='swapping')return false;
  return C.click('[data-primary]')||C.click('.box button:not([disabled])')};
 C.step=(n,until)=>{for(let q=0;q<n;q++){if(DL()>=until&&mode!=='cut'&&mode!=='play'&&mode!=='ko'){C.done=true;break}
   C.ctl();if(mode==='play')__api.botStep();tick();C.ticks++;C.track();C.fdiag();
   const sig=mode+'|'+DL()+'|'+(player?Math.round(player.x/40):0)+'|'+(player?Math.round(player.hp):0);if(sig===C.sig)C.stuck++;else{C.stuck=0;C.sig=sig}
   if(C.cur&&mode==='play'&&(C.ticks-C.cur.t0)%(60*60*10)===0&&C.ticks>C.cur.t0){C.note.push({long:Math.round((C.ticks-C.cur.t0)/3600),dl:DL(),lock:lock?[Math.round(lock.lo),Math.round(lock.hi)]:null,L:Math.round(L),foes:foes.filter(f=>!f.dead).slice(0,10).map(f=>[f.k,Math.round(f.x),Math.round(f.y),Math.round(f.hp),!!f.act,f.kp||'',f.sleep?1:0]),zones:zones.filter(z=>!z.done).slice(0,4).map(z=>[z.k,Math.round(z.x)]),mid:typeof mid!=='undefined'&&mid?[mid.k,Math.round(mid.x),Math.round(mid.hp),mid.dead?1:0]:null,boss:bossOn&&boss?[boss.k,Math.round(boss.hp)]:null,px:[Math.round(player.x),Math.round(player.y),Math.round(player.hp)]})}
   if(C.stuck>60*60*4){C.note.push({stuck:sig,ov:(ov.innerText||'').slice(0,200),t:C.ticks,lock:lock?[Math.round(lock.lo),Math.round(lock.hi)]:null,foes:foes.filter(f=>!f.dead).slice(0,8).map(f=>[f.k,Math.round(f.x),Math.round(f.y),Math.round(f.hp),!!f.act,f.kp||'',f.sleep?1:0]),mid:typeof mid!=='undefined'&&mid?[mid.k,Math.round(mid.x),Math.round(mid.hp)]:null,boss:bossOn&&boss?[boss.k,Math.round(boss.hp)]:null,px:player?[Math.round(player.x),Math.round(player.y)]:null});C.stuck=0;if(mode==='play'&&player){player.hp=0;try{die()}catch(e){}}}}
  return {t:C.ticks,dl:DL(),rb:S.rb.n,mode,dmax:S.dmax||0,pts:S.rb.pts,done:C.done,mem:performance.memory?Math.round(performance.memory.usedJSHeapSize/1e6):0,n:[foes.length,shots.length,parts.length,nums.length,items.length,fx.length]}};
 return C})();
"""

BOT = r"""
window.__api={botStep:()=>{const p=player;if(mode!=='play')return;K.l=K.r=0;
  const T=(typeof autoFoes==='function'?autoFoes():[...foes.filter(f=>!f.dead&&f.act&&f.k!=='nomeba'),...bossList()]);let tg=null,bd=1e9;for(const o of T){const d=Math.abs(o.x-p.x);if(d<bd){bd=d;tg=o}}
  let dir=1;if(lock||bossOn){if(tg){const dx=tg.x-p.x;dir=Math.abs(dx)>16?sgn(dx):0;if(bossOn&&p.hp<p.max*.3&&Math.abs(dx)<60)dir=-sgn(dx)}else dir=0}
  else if(tg&&Math.abs(tg.x-p.x)<70&&Math.abs(tg.y-p.y)<34){const f0=p.face;p.face=tg.x>p.x?1:-1;const ok=hit(atkBox(p),body(tg));p.face=f0;dir=ok?0:Math.abs(tg.y-p.y)<10?sgn(tg.x-p.x):1}
  if(dir>0)K.r=1;if(dir<0)K.l=1;const d0=dir||p.face,fx=p.x+d0*18;
  {const dang=foes.filter(f=>f.kp&&!f.dead&&['tel','gtel','ftel','btel'].includes(f.ph)&&f.pt<9&&Math.abs(f.x-p.x)<170);const td=tels.some(q=>q.t<9&&Math.abs(q.x-p.x)<26);
   if((dang.length||td)&&p.dcd<=0&&p.ground){K.l=K.r=0;const away=dang.length?-(Math.sign(dang[0].x-p.x)||1):-p.face;if(away>0)K.r=1;else K.l=1;p.face=away;P.h=1}}
  const gap=!groundAt(fx,GY)&&!solids.some(s=>s.one&&fx>=s.x&&fx<=s.x+s.w&&Math.abs(s.y-p.y)<2),spk=spikes.some(z=>p.x+d0*24>z.x&&p.x+d0*8<z.x+z.w);
  if(p.ground&&(gap||spk)&&dir){P.j=1;K.j=1}else if(!p.ground){K.j=p.vy<0?1:0;if(p.vy>.5&&p.jl>0&&!groundAt(p.x+d0*30,GY)){P.j=1;K.j=1}}else K.j=0;
  if(p.k==='lord'&&!p.ground&&p.vy>-.5&&p.dcd<=0&&!groundAt(p.x+d0*20,GY))P.h=1;}};
"""


def build_page(src, dst, safe=True):
    s = open(src, encoding='utf-8').read()
    anchor = "buildBG();side=SIDE[S.role];frHash();"
    assert anchor in s, '게임의 시작 줄을 찾지 못했다'
    if safe:
        s = s.replace(" L=x;gr(L,L+ARENA+120);", " L=x;gr(L,L+ARENA+120);if(window.__safe){spikes=[];solids.push({x:-100,y:GY,w:L+ARENA+400,h:40})}", 1)
    s = s.replace(anchor, BOT + HOOK + anchor, 1)
    s = s.replace("const R=Math.random,", "const R=()=>window.__rng(),", 1)
    s = s.replace("<script>", "<script>window.__seed=1234;window.__safe=%d;window.__rng=()=>{let t=window.__seed+=0x6D2B79F5;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296};" % (1 if safe else 0), 1)
    s = re.sub(r'<link[^>]*cdn\.jsdelivr[^>]*>', '', s)
    s = s.replace("requestAnimationFrame(frame);\n}", "requestAnimationFrame(frame);\n}", 1)
    open(dst, 'w', encoding='utf-8').write(s)


def serve(d):
    sock = socket.socket(); sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]; sock.close()
    class Q(SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass
    h = partial(Q, directory=d)
    srv = ThreadingHTTPServer(('127.0.0.1', port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def summarize(r):
    """한 번의 완주 기록을 표로 줄인다."""
    att, lives, fights = r['att'], r['lives'], r['fights']
    walls = [{'rb': lv['n'], 'wall': lv['dl'], 'dmax': lv['dmax'], 'gain': lv['gain'], 'min': round(lv['t'] / 3600, 1)} for lv in lives]
    first = [a['t'] / 3600 for a in att if a['res'] == 'clear' and a['new']]
    ends = [a for a in att if a['res'] == 'clear' and a['dl'] == 100]
    t_end = None
    if ends:
        # 100탄을 깬 시점까지의 틱 = 그 판의 시작 + 걸린 틱
        e = ends[0]; t_end = round((e['t0'] + e['t']) / 3600, 1)
    deaths = sum(1 for a in att if a['res'] == 'dead')
    # 다음 삶이 앞 삶보다 앞에서 끝난 횟수(막힌 탄 기준)
    back = sum(1 for i in range(1, len(lives)) if lives[i]['dl'] < lives[i - 1]['dl'])
    long5 = [f for f in fights if f['t'] > 5 * 3600]
    # 지름길 뒤 처음 보는 탄의 세기 비교: 삶마다 처음 보는 첫 판 vs 앞 삶에서 같은 탄에 처음 섰을 때
    firstAt = {}
    weaker = []
    for a in att:
        if not a.get('st') or not a['new']:
            continue
        key = a['dl']
        if key in firstAt and firstAt[key]['rb'] < a['rb']:
            p, q = firstAt[key]['st'], a['st']
            if q['atk'] < p['atk'] * 0.999 or q['hp'] < p['hp'] * 0.999 or q['sk'] < p['sk']:
                weaker.append({'dl': key, 'rb': a['rb'], 'before': p, 'now': q})
        if key not in firstAt:
            firstAt[key] = {'rb': a['rb'], 'st': a['st']}
    # 삶마다 지름길을 다 타고 처음 보는 탄에 처음 섰을 때 vs 앞 삶에서 그 탄에 처음 섰을 때
    life_first = {}
    for a in att:
        if a.get('st') and not a['past'] and a['rb'] not in life_first:
            life_first[a['rb']] = a
    cmp = []
    for rb, a in sorted(life_first.items()):
        prev = [b for b in att if b.get('st') and b['dl'] == a['dl'] and b['rb'] < rb and b.get('role') == a.get('role')]
        if prev:
            p = prev[0]['st']; q = a['st']
            cmp.append({'rb': rb, 'dl': a['dl'], 'role': a.get('role'), 'scut': any(x['scut'] for x in att if x['rb'] == rb), 'before': p, 'now': q,
                        'ok': q['atk'] >= p['atk'] * 0.999 and q['hp'] >= p['hp'] * 0.999 and q['sk'] >= p['sk']})
    return {
        'reached': r['status']['dl'], 'rebirths': r['status']['rb'], 'end_min': t_end,
        'game_min': round(r['status']['t'] / 3600, 1), 'deaths': deaths,
        'walls': walls, 'first_clear_median_min': round(statistics.median(first), 2) if first else None,
        'first_clear_n': len(first), 'next_life_earlier': back,
        'fights_over5min': [{'k': f['k'], 'dl': f['dl'], 'min': round(f['t'] / 3600, 1), 'open': f.get('open', 0)} for f in long5],
        'fight_max_min': round(max([f['t'] for f in fights] or [0]) / 3600, 1),
        'shortcut_vs_prev': cmp, 'notes': r['notes'], 'errors': r['errors'][:5],
        # 환생부터 처음 보는 탄에 설 때까지 누른 횟수(cards: 카드·요약 화면, other: 그 밖의 버튼)
        'presses_after_rebirth': [{k: p.get(k) for k in ('rb', 'dl', 'cards', 'other', 'min')} for p in r.get('presses', [])],
    }


async def one_run(b, url, seed, until, max_min, chunk, log):
    pg = await b.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.on('console', lambda m: errs.append('console:' + m.text[:200]) if m.type == 'error' else None)
    await pg.goto(url); await pg.wait_for_timeout(300)
    await pg.evaluate("localStorage.clear();localStorage.setItem('throneSwap.ctrl','easy');localStorage.setItem('throneSwap.lang','ko')")
    await pg.reload(); await pg.wait_for_timeout(500)
    await pg.evaluate(f"window.__seed={int(seed)};window.__hold=1")
    if SETX:
        await pg.evaluate("(s)=>__ev(s)", SETX)
    t0 = time.time(); last = 0; st = None
    while True:
        st = await pg.evaluate(f"__ev('__C.step({chunk},{until})')")
        if st['done'] or st['t'] >= max_min * 3600:
            break
        if time.time() - last > 30:
            last = time.time()
            log(f"  seed {seed}: {st['t']/3600:.0f}분 · {st['dl']}탄 · 환생 {st['rb']} · 가장 깊이 {st['dmax']} · 메모리 {st.get('mem')}MB {st.get('n')} · ({time.time()-t0:.0f}초)")
    data = await pg.evaluate("__ev('(__C.fight&&__C.fights.push({...__C.fight,t:__C.ticks-__C.fight.t0,open:1}),JSON.stringify({att:__C.att,lives:__C.lives,fights:__C.fights,notes:__C.note,presses:__C.presses}))')")
    data = json.loads(data); data['status'] = st; data['errors'] = errs; data['seed'] = seed
    data['wall_s'] = round(time.time() - t0)
    await pg.close()
    return data


async def main():
    ap = argparse.ArgumentParser(description='처음부터 이어서 도는 봇')
    ap.add_argument('--page', default=os.path.join(ROOT, 'index.html'), help='게임 파일(기본: 저장소의 index.html)')
    ap.add_argument('--runs', type=int, default=1, help='완주 횟수(시드를 하나씩 바꾼다)')
    ap.add_argument('--seed', type=int, default=1, help='첫 시드')
    ap.add_argument('--until', type=int, default=101, help='이 탄에 닿으면 멈춘다(101 = 엔딩 뒤)')
    ap.add_argument('--max-min', type=float, default=1500, help='게임 시간 상한(분)')
    ap.add_argument('--chunk', type=int, default=6000, help='한 번에 돌리는 틱 수')
    ap.add_argument('--cliffs', action='store_true', help='낭떠러지와 가시를 켠다')
    ap.add_argument('--par', type=int, default=2, help='동시에 돌리는 완주 수')
    ap.add_argument('--set', default='', help='시작 전에 게임 안에서 실행할 짧은 식(손잡이 시험용), 예: "RBK=3;TRT=.1"')
    ap.add_argument('--out', default=os.path.join(ROOT, 'tools', 'out', 'campaign.json'))
    a = ap.parse_args()
    global SETX
    SETX = a.set
    from playwright.async_api import async_playwright
    d = tempfile.mkdtemp(prefix='throne-bot-')
    build_page(a.page, os.path.join(d, 'index.html'), safe=not a.cliffs)
    base = os.path.dirname(os.path.abspath(a.page))
    for nm in ('art', 'fonts', 'favicon.ico', 'sw.js'):
        src = os.path.join(base, nm)
        if not os.path.exists(src):
            src = os.path.join(ROOT, nm)
        if os.path.exists(src):
            os.symlink(src, os.path.join(d, nm))
    srv, port = serve(d)
    url = f'http://127.0.0.1:{port}/index.html'
    log = lambda m: print(m, flush=True)
    res = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        seeds = [a.seed + i for i in range(a.runs)]
        sem = asyncio.Semaphore(a.par)
        async def go(sd):
            async with sem:
                log(f'시드 {sd} 시작')
                r = await one_run(b, url, sd, a.until, a.max_min, a.chunk, log)
                log(f'시드 {sd} 끝: {r["status"]["dl"]}탄, 환생 {r["status"]["rb"]}, 게임 {r["status"]["t"]/3600:.0f}분, 실제 {r["wall_s"]}초')
                return r
        res = await asyncio.gather(*[go(sd) for sd in seeds])
        await b.close()
    srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
    out = {'runs': [summarize(r) for r in res], 'raw': res}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)
    for i, s in enumerate(out['runs']):
        print(json.dumps({k: v for k, v in s.items() if k not in ('shortcut_vs_prev',)}, ensure_ascii=False))
    print('저장:', a.out)


if __name__ == '__main__':
    asyncio.run(main())

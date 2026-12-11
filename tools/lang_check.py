"""언어 검사(L2): 정한 언어로 봇이 1탄부터 돌며 화면에 나간 글(캔버스·DOM)을 모으고 한글이 남았는지, 줄 수를 넘겨 잘린 글, DOM 칸을 넘친 글, 화면 가장자리에 걸린 글을 찾는다.
쓰는 법: python3 tools/lang_check.py index.html en 61 40   (언어 en|ko, 시드, 이 탄에서 멈춤)
끝에 타이틀의 화면들과 무한 매복·오늘의 루프·친구 보스·의뢰·보스 코드·도전·환생·언어 화면도 연다."""
import asyncio,json,sys,os,threading,http.server,functools,socket,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import campaign,tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
PAGE,LANG,SEED,UNTIL=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
TR=r"""window.__TR=new Map();window.__OFF=new Map();window.__OVF=new Map();window.__OVS=new Set();window.__TRON=0;(()=>{const add=s=>{if(!window.__TRON)return;s=String(s);__TR.set(s,(__TR.get(s)||0)+1)};
const P=CanvasRenderingContext2D.prototype;for(const f of['fillText','strokeText']){const o=P[f];P[f]=function(t,x,y,...r){if(window.__TRON){add(f[0]+':'+t);try{const w=o===o?this.measureText(String(t)).width:0,m=this.getTransform(),al=this.textAlign;let l=al==='center'?x-w/2:(al==='right'||al==='end')?x-w:x;const L=m.a*l+m.e,R=m.a*(l+w)+m.e;const cw=this.canvas&&this.canvas.width;if(this.canvas&&this.canvas.id==='cv'&&((L<-2&&R>2)||(L<cw-2&&R>cw+2))){const k=String(t)+' @'+this.font;__OFF.set(k,Math.round(Math.max(R-this.canvas.width,-L)/m.a))}}catch(e){}}return o.call(this,t,x,y,...r)}}
const d=Object.getOwnPropertyDescriptor(Element.prototype,'innerHTML');Object.defineProperty(Element.prototype,'innerHTML',{set(v){add('H:'+v);d.set.call(this,v);if(window.__TRON&&this.id==='ov'&&v&&!__OVS.has(v)&&__OVS.size<4000){__OVS.add(v);try{for(const el of this.querySelectorAll('*')){const cs=getComputedStyle(el);if(el.clientWidth>0&&el.scrollWidth>el.clientWidth+2&&cs.overflowX==='visible'&&el.children.length===0||(el.clientWidth>0&&el.scrollWidth>el.clientWidth+2&&cs.whiteSpace==='nowrap')){const k=el.tagName+'.'+el.className+': '+(el.textContent||'').slice(0,80);__OVF.set(k,el.scrollWidth-el.clientWidth)}}}catch(e){}}},get(){return d.get.call(this)},configurable:true});
const tc=Object.getOwnPropertyDescriptor(Node.prototype,'textContent');Object.defineProperty(Node.prototype,'textContent',{set(v){add('C:'+v);tc.set.call(this,v)},get(){return tc.get.call(this)},configurable:true});
const sa=Element.prototype.setAttribute;Element.prototype.setAttribute=function(k,v){if(/^(title|aria-label|placeholder|alt|content)$/.test(k))add('T:'+k+'='+v);return sa.call(this,k,v)};
})();"""
TOUR=r"""(()=>{const out=[];const SAFE=/^(set-open|ctl-open|ctl-back|sk-open|sk-inv|sk-back|inv-open|inv-close|dex|dex-back|ch-open|rebirth|rb-back|fr-open|fr-later|sv-out|sv-in|sv-undo|back|rs-back|oft-p|oft-n|pic-big|music)$/;
const snap=lab=>{try{render()}catch(e){}out.push(lab+'|'+ov.innerHTML)};
const top=()=>{try{title()}catch(e){};mode='title'};
top();snap('title');
const b1=[...ov.querySelectorAll('button')].map(b=>b.dataset.a||'').filter(a=>SAFE.test(a));
for(const a of [...new Set(b1)]){top();const b=ov.querySelector(`[data-a="${a}"]`);if(!b)continue;try{b.click()}catch(e){out.push('ERR '+a+' '+e)};snap(a);
  const subs=[...ov.querySelectorAll('button')].map((x,i)=>[x.dataset.a||'',x.dataset.tab||'',i]);
  for(const [sa,tab,i] of subs){if(!(SAFE.test(sa)&&sa!==a&&!/back|close|later/.test(sa))&&!tab)continue;
    top();const b2=ov.querySelector(`[data-a="${a}"]`);if(!b2)continue;b2.click();const x=tab?ov.querySelector(`[data-tab="${tab}"]`):ov.querySelector(`[data-a="${sa}"]`);if(!x)continue;try{x.click()}catch(e){out.push('ERR '+sa+tab+' '+e)};snap(a+'>'+(sa||'tab:'+tab));}}
top();return out})()"""
MODES=r"""(()=>{window.__TRON=1;const out={};const run=n=>{for(let i=0;i<n;i++){__C.ctl();if(mode==='play')__api.botStep();tick();if(i%6==0)try{render()}catch(e){}}};
 try{startSurv();run(9000);togglePause();try{render()}catch(e){};togglePause();player.hp=0;run(600)}catch(e){out.e1=String(e)}
 try{title();startDaily();run(9000);player.hp=0;run(600)}catch(e){out.e2=String(e)}
 try{title();const c=frMake('lord','Tester');startFriend(frRead(c));run(9000);player.hp=0;run(600)}catch(e){out.e3=String(e)}
 try{title();dailyPanel();frPanel();chPanel();rbPanel('title');langAsk();title()}catch(e){out.e4=String(e)}
 window.__TRON=0;return out})()"""
async def main():
    d=tempfile.mkdtemp(prefix='throne-lang-')
    for nm in ('art','fonts','favicon.ico','sw.js','manifest.webmanifest','manifest.en.webmanifest'):
        p=os.path.join(d,nm)
        if os.path.exists(os.path.join(ROOT,nm)) and not os.path.exists(p):os.symlink(os.path.join(ROOT,nm),p)
    campaign.build_page(PAGE,d+'/t.html')
    s=open(d+'/t.html').read().replace('<script>','<script>'+TR,1)
    a="while(acc>=1000/60){tick();acc-=1000/60}";assert a in s
    s=s.replace(a,"while(acc>=1000/60){if(!window.__hold)tick();acc-=1000/60}",1).replace("try{render();if(errT>0)","try{if(!window.__hold)render();if(errT>0)",1)
    open(d+'/t.html','w').write(s)
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a,**k):pass
    so=socket.socket();so.bind(('127.0.0.1',0));port=so.getsockname()[1];so.close()
    h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=d));threading.Thread(target=h.serve_forever,daemon=True).start()
    async with async_playwright() as pw:
        b=await pw.chromium.launch();pg=await b.new_page(viewport={'width':1280,'height':800});errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
        await pg.goto(f'http://127.0.0.1:{port}/t.html');await pg.wait_for_timeout(300)
        await pg.evaluate(f"localStorage.clear();localStorage.setItem('throneSwap.ctrl','easy');localStorage.setItem('throneSwap.lang','{LANG}')")
        await pg.reload();await pg.wait_for_timeout(800)
        await pg.evaluate(f"window.__seed={SEED};window.__hold=1")
        E=lambda s:pg.evaluate("s=>__ev(s)",s)
        await E("""window.__WR=new Map();{const ow=wrap;wrap=function(x,mw){const r=ow(x,mw);const lim=mw===142?2:mw===W-40?2:4;if(window.__TRON&&r.length>lim)__WR.set(String(x).slice(0,140),mw+'px '+r.length+'/'+lim);return r}};1""")
        await E("""window.__TRON=1;{const oc=__C.ctl;__C.ctl=()=>{try{if(mode==='talk'&&talk){for(let i=0;i<talk.lines.length;i++){talk.i=i;talk.c=1e9;render()}}if(mode==='cut'&&cut&&!cut.__r){cut.__r=1;const n=(cut.lines||[]).length||1;for(let i=0;i<n;i++){if('i' in cut)cut.i=i;cut.t0=-99;render()}}if(cut&&cut.cred){for(let k=0;k<60;k++){cut.ct=(cut.ct||0)+40;render()}}}catch(e){}return oc()}};title();window.__TRON=0;1""")
        while True:
            st=await E(f"(()=>{{window.__TRON=1;let r;for(let k=0;k<100;k++){{r=__C.step(6,{UNTIL});try{{render()}}catch(e){{}};if(r.done)break}}window.__TRON=0;return r}})()")
            if st['done'] or st['t']>3600*float(os.environ.get('MAXMIN','420')):break
        tour=await pg.evaluate("s=>{window.__TRON=1;const r=__ev(s);window.__TRON=0;return r}",TOUR)
        md=await E(MODES)
        dom=await pg.evaluate("()=>document.body.innerText+' '+document.title+' '+document.documentElement.lang")
        R=await pg.evaluate("()=>({m:[...__TR.keys()],off:[...__OFF.entries()],ovf:[...__OVF.entries()],wr:[...__WR.entries()]})")
        await b.close()
    h.shutdown()
    H=re.compile('[가-힣]');ok=('한국어','언어 · Language')
    def strip(x):
        for o in ok:x=x.replace(o,'')
        return x
    han=[k for k in R['m'] if H.search(strip(k))]
    tourH=[t[:120] for t in tour if H.search(strip(t))]
    print(json.dumps({'state':st,'errors':errs[:5],'modes':md,'texts':len(R['m']),'hangul_texts':len(han),'hangul_samples':han[:15],'tour_hangul':tourH[:5],'dom_hangul':bool(H.search(strip(dom))),'offscreen':sorted(R['off'],key=lambda x:-x[1])[:400],'offscreen_n':len(R['off']),'dom_overflow':sorted(R['ovf'],key=lambda x:-x[1])[:40],'wrap_cut':R['wr'][:40],'wrap_cut_n':len(R['wr'])},ensure_ascii=False,indent=1))
asyncio.run(main())

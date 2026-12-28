"""Bugs found on 28 December, on a small phone screen, so they stay fixed. Free: use a mock server.

  TEEKA_MOCK=1 TEEKA_PUBLIC=1 TEEKA_MOCK_SPEED=4 TEEKA_JUDGE_CODE=t TEEKA_ORIGINS=http://localhost:7874 python backend/main.py --port 7871
  VITE_HOSTED=1 VITE_API=http://localhost:7871 npx vite build --outDir DIR   then serve DIR on port 7874
  python backend/tests/browser/small_phone.py http://localhost:7874 SHOTS_DIR
"""
import asyncio, os, sys
from playwright.async_api import async_playwright
from steps import to_consent, agree, answer
BASE, SH = sys.argv[1], sys.argv[2]; os.makedirs(SH,exist_ok=True)
Q="/?judge=t"
async def page(b,size=(390,664),**k):
    c=await b.new_context(viewport={"width":size[0],"height":size[1]},**k); p=await c.new_page(); p.errs=[]
    p.on("pageerror",lambda e:p.errs.append(str(e)[:160])); return p
async def home(p,q=Q):
    await p.goto(BASE+q+"#card"); await p.wait_for_selector("input[name=scenario]")
async def overlap(b,lang,scen):
    p=await page(b); await home(p); await to_consent(p,scen,lang,english=True); await p.get_by_test_id("agree-type").click(); await p.wait_for_selector("button span.bg-calm"); await answer(p)
    await p.wait_for_selector("[data-testid=timer]",timeout=25000); bad=0; n=0; offstop=0
    for i in range(3):
        await p.wait_for_timeout(1800)
        if not await p.locator("form input").count(): break
        r=await p.evaluate("""()=>{const hit=(e)=>{const r=e.getBoundingClientRect();const h=document.elementFromPoint(r.x+20,r.y+r.height/2);return !!h&&(h===e||e.contains(h))};
          const f=document.querySelector('form'), s=[...document.querySelectorAll('button')].find(b=>b.className.includes('bg-alarm'));return [hit(f.querySelector('input')),hit(f.querySelector('button')),hit(s)]}""")
        n+=1; bad+=not(r[0] and r[1]); offstop+=not r[2]
        if i==1: await p.screenshot(path=f"{SH}/call-{scen}-{lang}.png")
        await p.locator("form input").fill("हाँ, बोलिए"); await p.locator("form input").press("Enter")
    print(f"T1 {scen} {lang}: typing box covered or off screen {bad}/{n}, stop button not reachable {offstop}/{n}",p.errs)
async def demo_language(b):
    p=await page(b); await home(p); await p.locator("select[name=language]").select_option("ta-IN"); await p.locator("input[type=checkbox]").first.set_checked(False); await p.wait_for_timeout(500)
    h=await p.inner_text("h1"); await p.locator("button.underline.min-h-11").first.click(); 
    await p.wait_for_selector("[data-testid=timer]",timeout=20000); await p.locator("button.bg-alarm").click(); await p.wait_for_selector("[data-testid=verdict]",timeout=20000)
    await p.locator("footer button").first.click(); await p.wait_for_selector("select[name=language]")
    print("T2 language after demo:",await p.locator("select[name=language]").input_value(),"(was ta-IN)",p.errs)
async def silent_mystery(b):
    for i in range(8):
        p=await page(b); got={}
        async def on(r):
            if r.url.endswith("/report") and r.ok:
                try: got.update(await r.json())
                except Exception: pass
        p.on("response",on)
        await home(p); await to_consent(p,"mystery","hi"); await p.get_by_test_id("agree-type").click(); await p.wait_for_selector("button span.bg-calm"); await answer(p)
        await p.wait_for_selector("[data-testid=timer]",timeout=25000); await p.locator("button.bg-alarm").click(); await p.wait_for_timeout(6000)
        if got.get("scenario")=="honest_bank":
            print("T3 silent honest mystery: screen text:",repr((await p.inner_text("body"))[:150]),p.errs); await p.screenshot(path=f"{SH}/mystery.png"); return
        await p.context.close()
    print("T3 no honest call drawn")
async def retry_limit(b):
    p=await page(b); await home(p); await to_consent(p,"digital_arrest","en"); await agree(p,"compliant"); await answer(p)
    await p.wait_for_selector("[data-testid=moment]",timeout=70000)
    await p.route("**/consent",lambda r:r.fulfill(status=429,json={"detail":"limit"},headers={"access-control-allow-origin":"*"}))
    await p.locator("[data-testid=moment] button").first.click(); await p.wait_for_timeout(1500)
    a=p.locator("[role=alert]"); n=await a.count()
    inview=await a.first.evaluate("e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}") if n else None
    print("T4 retry over the limit: message:",[await a.first.inner_text()] if n else None,"on screen:",inview,p.errs)
async def no_mic(b):
    p=await page(b); ws=[]
    p.on("websocket",lambda w:(ws.append(["open"]),w.on("close",lambda *_:ws.append(["closed"]))))
    await p.add_init_script("navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('no','NotAllowedError'))")
    await home(p); await to_consent(p,"digital_arrest","en"); await agree(p,"compliant"); await answer(p); await p.wait_for_timeout(9000)
    print("T5 mic refused:",repr((await p.inner_text("main"))[:200]),"sockets",ws,p.errs); await p.screenshot(path=f"{SH}/nomic.png")
async def anchor(b):
    out=[]
    for size in ((390,664),(1280,800)):
        p=await page(b,size); await p.goto(BASE+"/#parents"); await p.wait_for_timeout(2000); out.append(round((await p.locator("#parents").bounding_box())["y"]))
    print("T6 #parents top on screen at",out)
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(channel="chrome",args=["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream","--autoplay-policy=no-user-gesture-required","--mute-audio"])
        async def safe(n,c):
            try: await asyncio.wait_for(c,100)
            except Exception as e: print(n,"FAILED",type(e).__name__,str(e)[:250])
        await asyncio.gather(safe("T1a",overlap(b,"hi","wrong_payment")),safe("T1b",overlap(b,"ml","digital_arrest")),safe("T1c",overlap(b,"ta","bank_kyc")),safe("T2",demo_language(b)),safe("T6",anchor(b)))
        await asyncio.gather(safe("T3",silent_mystery(b)),safe("T4",retry_limit(b)),safe("T5",no_mic(b)))
        await b.close()
asyncio.run(main())

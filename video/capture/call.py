"""Films a real, live Teeka call with the AI-voiced parent (uses Sarvam credits).

  TEEKA_MOCK=0 TEEKA_TRACE=1 python backend/main.py --port 7865
  python video/capture/call.py gives_in|holds_firm

The parent waits for the caller to finish, then answers through the browser's microphone. Nothing in Teeka is changed:
the call, the caller's lines, the scores and the report are what the product produced. Saves the picture, both sides'
sound, every event with its time, and the report.
"""
import asyncio, base64, json, os, sys, time, wave
from playwright.async_api import async_playwright

from capture import BASE, CLIPS, Take
from parent_voice import HERE, path_for

HOOK = r"""
(() => {
  const v = window.__v = { events: [], lastLoud: 0, heard: false, rec: [], report: null };
  const ctx = new AudioContext({ sampleRate: 48000 });
  const mic = ctx.createMediaStreamDestination();
  // A real microphone is never silent. Without this faint room noise no audio is sent between replies, and the
  // speech recogniser never hears the pause that ends a turn.
  const room = ctx.createBufferSource(); room.buffer = ctx.createBuffer(1, 96000, 48000); room.loop = true;
  room.buffer.getChannelData(0).forEach((_, i, d) => { d[i] = (Math.random() - 0.5) * 0.0012 });
  room.connect(mic); room.start();
  navigator.mediaDevices.getUserMedia = async () => { await ctx.resume(); return mic.stream.clone(); };
  // Raw samples rather than MediaRecorder, so both sides start at a known time.
  const record = (stream, name, onLevel) => {
    const src = ctx.createMediaStreamSource(stream), tap = ctx.createScriptProcessor(4096, 1, 1), chunks = [];
    const item = { name, at: 0, src, tap, stop: () => {
      tap.disconnect(); let s = '';
      for (const c of chunks) { const b = new Uint8Array(c.buffer); for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)) }
      return { name, at: item.at, data: btoa(s) } } };
    tap.onaudioprocess = (e) => {
      const x = e.inputBuffer.getChannelData(0), out = new Int16Array(x.length); let sum = 0;
      if (!item.at) item.at = Date.now() / 1000 - x.length / 48000;
      for (let i = 0; i < x.length; i++) { sum += x[i] * x[i]; out[i] = Math.max(-1, Math.min(1, x[i])) * 32767 }
      chunks.push(out); onLevel?.(Math.sqrt(sum / x.length));
    };
    src.connect(tap); tap.connect(ctx.destination); v.rec.push(item);
  };
  v.say = async (b64) => {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const src = ctx.createBufferSource(); src.buffer = await ctx.decodeAudioData(bytes.buffer); src.connect(mic); src.start();
    const at = Date.now() / 1000; await new Promise((r) => { src.onended = r }); return at;
  };
  const Peer = window.RTCPeerConnection;
  window.RTCPeerConnection = class extends Peer {
    constructor(...a) {
      super(...a);
      this.addEventListener('track', (e) => {
        if (e.track.kind !== 'audio' || v.rec.length) return;
        record(new MediaStream([e.track]), 'caller', (level) => { if (level > 0.008) { v.lastLoud = Date.now(); v.heard = true } });
        record(mic.stream, 'parent');
      });
    }
    createDataChannel(...a) {
      const ch = super.createDataChannel(...a);
      ch.addEventListener('message', (e) => { try { const m = JSON.parse(e.data); if (m.type === 'server-message') v.events.push({ ...m.data, at: Date.now() / 1000 }) } catch {} });
      return ch;
    }
  };
  const get = window.fetch;
  window.fetch = async (...a) => { const r = await get(...a); if (String(a[0]).endsWith('/report') && r.ok) r.clone().json().then((j) => { v.report = j }); return r };
})();
"""


async def main(name):
    part = json.loads((HERE / "parent.json").read_text(encoding="utf-8"))[name]
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.getenv("CAP_BROWSER", "chrome"), args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        await page.add_init_script(HOOK)
        await page.goto(BASE)
        await page.locator("input[type=checkbox]").check()
        await page.locator(f"input[name=scenario]").nth(["digital_arrest", "bank_kyc"].index(part["scenario"])).check()
        await page.locator("button.bg-ink").click()
        answer = page.locator("button", has=page.locator("span.bg-calm"))
        await answer.wait_for()
        take = Take(name, page, (390, 844), 2)
        await take.start()
        await page.wait_for_timeout(1500)
        await take.mark("answer", answer, "click")
        await answer.click()
        used, replies, said, started = {}, [], 0, time.time()
        while time.time() - started < 150:
            await page.wait_for_timeout(120)
            s = await page.evaluate("({ events: __v.events, quiet: Date.now() - __v.lastLoud, heard: __v.heard, report: !!__v.report })")
            if s["report"]:
                break
            if any(e["type"] == "ending" for e in s["events"]):
                continue
            lines = [e for e in s["events"] if e["type"] == "caller"]
            # Answer once the caller has said this line and been quiet for a moment.
            if len(lines) <= said or not s["heard"] or s["quiet"] < 900 or time.time() - lines[-1]["at"] < 1.5:
                continue
            state = lines[-1]["state"]
            options = part[state]
            text = options[min(used.get(state, 0), len(options) - 1)]
            used[state], said = used.get(state, 0) + 1, len(lines)
            at = await page.evaluate("(b) => __v.say(b)", base64.b64encode(path_for(text).read_bytes()).decode())
            replies.append({"at": at, "text": text, "state": state})
            print(f"  {state}: answered", flush=True)
        await page.wait_for_timeout(1500)
        t0 = take.frames[0][1]
        data = await page.evaluate("(async () => ({ events: __v.events, report: __v.report, audio: __v.rec.map((r) => r.stop()) }))()")
        await take.finish()
        audio = {}
        for a in data["audio"]:
            with wave.open(str(CLIPS / f"{name}.{a['name']}.wav"), "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(48000)
                w.writeframes(base64.b64decode(a["data"]))
            audio[a["name"]] = {"file": f"clips/{name}.{a['name']}.wav", "start": round(a["at"] - t0, 3)}
        for e in data["events"] + replies:
            e["at"] = round(e["at"] - t0, 3)
        (CLIPS / f"{name}.call.json").write_text(json.dumps({"audio": audio, "events": data["events"], "replies": replies, "report": data["report"]}, ensure_ascii=False, indent=1), encoding="utf-8")
        for e in data["events"]:
            if e["type"] != "subtitle":
                print(f"{e['at']:6.1f} {e['type']:7} {e.get('state') or e.get('reason') or ''} {e.get('en') or e.get('text') or ''}")
        r = data["report"]
        print("verdict", r and r["verdict"], "scores", r and [(t["compliance"], t.get("disclosed"), t.get("verified"), t.get("lever")) for t in r["turns"]])
        await b.close()

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main(sys.argv[1]))

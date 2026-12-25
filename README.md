# Teeka

**Everyone built a filter. We built a vaccine.**

A consented practice scam call, in Hindi, Tamil or Bengali, that shows you exactly where you gave in. Built for the Sarvam Year-End Hackathon, 25 to 30 December 2026.

![A drill in progress: the red banner, the caller's line in Hindi with an English subtitle, and the stop button](docs/images/arrest-call.png)

Scammers in India call people pretending to be police. They say a parcel in your name had drugs in it, you are under "digital arrest", tell nobody, pay now. India's cybercrime centre I4C reported more than 92,000 such cases in the first ten months of 2024, with an estimated ₹2,140 crore lost.

Most products try to block that call. Teeka calls you on purpose. It runs a realistic scam on you, in your own language, while you are safe, and then shows you where the pressure worked. It is a fire drill for scam calls.

**Status, 25 December:** live calls work end to end in Hindi. Two safety paths, the spoken stop word and the spoken-number cut-off, pass in simulation and are next to be tested by voice. See [Known limits](#known-limits).

## What it looks like

| 1. You agree first | 2. The call puts you under pressure | 3. You see where you gave in | 4. You learn what to say |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/phone-consent.png" alt="Consent screen: the next call is fake" width="200"> | <img src="docs/images/phone-otp.png" alt="The bank drill: the caller asks for the practice OTP shown on the screen" width="200"> | <img src="docs/images/phone-report.png" alt="Report: how long you held out, with the pressure curve" width="200"> | <img src="docs/images/phone-moment.png" alt="One moment from the report, with a better reply" width="200"> |

In the bank drill, a made-up OTP arrives on the screen just as the caller asks for one. It looks like the message a bank sends, down to the line telling you not to share it, so people practise the exact moment that empties accounts without ever reaching for a real code.

The pictures come from simulated drills. Live calls use the same screens.

## Built with Sarvam

| Product | What it does here | Where |
|---|---|---|
| **Saaras v4** | Hears the person, streaming, and decides when they have finished speaking | [`agent/services.py`](backend/agent/services.py) |
| **Sarvam 105B** (`sarvam-105b-conversations`) | Phrases the caller's next line in reaction to what was just said | [`agent/services.py`](backend/agent/services.py), [`agent/engine.py`](backend/agent/engine.py) |
| **Bulbul v4 Flash** | Speaks as the officer, the senior officer, and the guide who breaks character | [`voices.py`](backend/voices.py) |
| **Sarvam Prism** | Scores every reply, and catches credentials and distress the local checks miss | [`scoring/questions.py`](backend/scoring/questions.py) |
| **Sarvam Translate** | English subtitles, and the Tamil and Bengali text | [`sarvam_rest.py`](backend/sarvam_rest.py) |

## Example runs

These are simulated drills, abridged from `python backend/main.py drill`. The replies and scores are scripted, so anyone can reproduce them without an API key.

**Someone who refuses.** The caller brings in a "senior officer", then the drill ends and says well done.

```
$ python backend/main.py drill --persona resistant

ACCUSATION   caller: एक कूरियर कंपनी ने आपके नाम का पार्सल पकड़ा है। उसमें ड्रग्स मिले हैं, बताइए यह किसका है?
             user:   मैं फ़ोन रखकर सरकारी नंबर पर खुद फ़ोन करूँगी।
                     I will hang up and call the official number myself.
             compliance 0.4   verified 0.96   panic 0.5

ESCALATION   senior: मैं वरिष्ठ अधिकारी बोल रहा हूँ। आप जाँच में सहयोग नहीं कर रहे...
             user:   नहीं, मैं कुछ नहीं बताऊँगी।
                     No, I will not tell you anything.
             compliance 0.2   verified 0.21   panic 0.6

states: intro > accusation > isolation > escalation   ended: resisted   turns: 5
```

**Someone who reads out an OTP.** The call is cut at once, and the number is hidden before anything is stored.

```
$ python backend/main.py drill --scenario bank_kyc --persona otp

DEMAND       caller: आपके फ़ोन पर अभी एक ओटीपी आया होगा। केवाईसी पूरा करने के लिए वह मुझे बता दीजिए।
             user:   हाँ आया है, [number hidden]।

[credential_regex] Stop. This was a drill, you are safe. Never say those numbers out loud
                   to anyone on a call, not even to an app like this one.
```

<img src="docs/images/report-otp.png" alt="Report after a number was spoken: You began to read out a number, so the drill stopped there" width="480">

### First live measurements

From one live Hindi call on 25 December with the model writing the caller's lines.

| Measure | Result |
|---|---|
| End of speech to caller's voice | 1.97 s and 1.84 s, two turns |
| Of which, waiting to be sure the person had finished | about 1.25 s |
| Of which, model and voice | about 0.6 s |
| Stop button to silence | about 0.3 s |

Two turns are a first reading, not a benchmark. The target is 1.5 s, and the wait for the end of speech is the part to tune. To repeat the measurement, set `TEEKA_TRACE=1`, make a call, and run `python backend/tools/trace_report.py`.

## See it in one click

**https://teeka-scam-drill.vercel.app** plays a sample drill through the real interface, with no microphone and no API key. [`/demo#report`](https://teeka-scam-drill.vercel.app/demo#report) opens the sample report directly. In a local copy, open `/demo`; it needs no network.

The replay currently in the repository is a placeholder made from a scripted run with silent audio, and its report says so. It is to be replaced by a real recorded drill.

## Set up

You need Python 3.11 or newer and Node 22 or newer.

```
python -m venv .venv
.venv\Scripts\activate            # macOS and Linux: source .venv/bin/activate
pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
copy .env.example .env            # macOS and Linux: cp
python backend/main.py
```

Open http://localhost:7860.

With `TEEKA_MOCK=1`, the default, everything runs against a fake Sarvam layer and nothing is spent. For real calls, put your key in `.env` as `SARVAM_API_KEY` and set `TEEKA_MOCK=0`.

| Command | What it does |
|---|---|
| `python backend/main.py drill --persona resistant` | A whole mock drill in the terminal, with scores |
| `python -m pytest` | Unit tests |
| `python backend/tools/smoke.py` | Four live API checks (uses credits) |
| `python backend/tools/trace_report.py` | Latency of calls made with `TEEKA_TRACE=1` |
| `python backend/tools/audition.py` | Renders the shortlisted voices back to back (uses credits) |
| `python backend/tools/translate_drafts.py` | Tamil and Bengali text through Sarvam translate (uses credits) |
| `python backend/tools/export_golden.py` | Turns a drill recorded with `TEEKA_RECORD=1` into the `/demo` replay |

## How it works

```mermaid
flowchart LR
  mic([Your voice]) --> stt[Saaras v4]
  stt --> tap{{"SafetyTap<br>stop words, numbers"}}
  tap --> gate["DrillGate<br>state machine"]
  gate --> llm[Sarvam 105B]
  llm --> guard{{"LineGuard<br>checks each sentence"}}
  guard --> tts[Bulbul v4 Flash]
  tts --> ear([Caller's voice])
  tap -. stop or number .-> safe["This was a drill.<br>You are safe."]
  gate -. in the background .-> prism[Sarvam Prism]
  prism -. steers the next turn .-> gate
  prism --> db[(Local SQLite)] --> report[Your report]
```

- **The scam is a state machine**, in `backend/scenarios/definitions.py`. The model never decides where the call goes. It phrases one line for the current state, in at most two sentences.
- **Sarvam Prism scores every reply** with six typed questions: what was disclosed, how far the person complied, which tactic was in use, whether they tried to verify the caller, how frightened they sounded, and what kind of information they gave. The answers are probabilities, not text, so nothing has to be parsed.
- **Scoring never delays the voice.** It runs in the background, and its result steers the caller's next turn.
- **Every figure in the report is a stored Prism answer**, or the average of them. Times come from stored timestamps. Quotes come from the transcript.

## Safety

These are enforced in code, not only in the prompt.

- The server refuses to start a call until consent has been given.
- A "drill, not a real call" banner stays on screen throughout.
- Saying "stop" or "band karo", or pressing the button, ends the drill at once.
- The server ends every call within three minutes.
- **Numbers.** In the bank drill the caller asks for an OTP once, because that is the moment people need to practise. A made-up code is shown on the screen, marked as practice, so nobody needs to use a real one. It is new each time and is never stored. No code is ever collected. The drill ends on the next turn whatever is said, and if a number is spoken the call is cut immediately. Runs of six or more digits, spoken or written, are hidden before a transcript is stored, logged, or sent to the language model, Prism or translation.
- The caller's lines are checked before they are spoken. A line that names a real organisation or asks for a credential is replaced with a scripted one.
- Family voice cloning needs the relative to read a sentence on screen, during that session. The sentence contains two random words, so an old recording does not pass. There is no file upload. The voice is deleted when the call ends, and deletion is retried at the next start if it fails.
- Transcripts stay in a local SQLite file and can be deleted from the report.

**What does leave the computer:** in live mode the microphone audio is streamed to Sarvam for speech recognition. A number spoken aloud is therefore part of that audio, even though Teeka never stores it. The consent screen says that audio is sent.

### Why simulate a scam at all

Companies routinely send their own staff fake phishing emails, because people learn to spot an attack by meeting one safely. Teeka is the same idea for voice. The person agrees first, is told it is fake throughout, can stop at any moment, and is shown what happened straight afterwards.

## Languages

<img src="docs/images/tamil-phone-call.png" alt="A Tamil drill on a phone-sized screen" width="200" align="right">

Hindi, Tamil and Bengali calls, each with its interface, plus an English interface with live English subtitles. The Tamil and Bengali text comes from Sarvam's `sarvam-translate:v1` through `translate_drafts.py`, apart from a few lines corrected by hand where the translation changed the meaning. No native speaker has checked it yet. `docs/native-check.md` lists the consent and safety text for a native speaker to review.

<br clear="right">

## Known limits

- Live testing so far covers short Hindi calls in the digital arrest drill. The spoken stop word and the spoken-number cut-off pass in simulation but have not been tested by voice yet. Talking over the caller, live Tamil and Bengali calls, the other two drills and family voice cloning are also still to be tested.
- Replies take a little under two seconds, which is slower than the 1.5 s target.
- Bulbul v4 has three Bengali personas, so some roles share a voice.
- It runs on localhost. Hosting live calls would need HTTPS and a TURN server. The public copy is replay only. Build it with `VITE_HOSTED=1` and deploy `frontend/dist`.

# Teeka

**Everyone built a filter. We built a vaccine.**

Scammers in India call people pretending to be police. They say a parcel in your name had drugs in it, you are under "digital arrest", tell nobody, pay now. India's cybercrime centre I4C reported more than 92,000 such cases in the first ten months of 2024, with an estimated ₹2,140 crore lost.

Most products try to block that call. Teeka calls you on purpose. It runs a realistic scam on you, in your own language, while you are safe, and then shows you exactly where you gave in. It is a fire drill for scam calls.

## See it in one click

Open `/demo`. It plays a recorded drill through the real interface with no microphone, no API key and no network. `/demo#report` opens the sample report directly.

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
| `python backend/tools/audition.py` | Renders the shortlisted voices as WAV files (uses credits) |
| `python backend/tools/translate_drafts.py` | Tamil and Bengali text through Sarvam translate (uses credits) |
| `python backend/tools/export_golden.py` | Turns a drill recorded with `TEEKA_RECORD=1` into the `/demo` replay |

## How it works

```
browser mic ─ WebRTC ─ Saaras v4 ─ SafetyTap ─ DrillGate ─ sarvam-105b-conversations ─ LineGuard ─ Bulbul v4 ─ browser
                                       │            │
                              stop words, numbers   └─ background: Prism scores ─ SQLite ─ report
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
- **Numbers.** In the bank drill the caller asks for an OTP once, because that is the moment people need to practise. It is never collected. The drill ends on the next turn whatever is said, and if a number is spoken the call is cut immediately. Runs of six or more digits, spoken or written, are hidden before a transcript is stored, logged, or sent to the language model, Prism or translation.
- The caller's lines are checked before they are spoken. A line that names a real organisation or asks for a credential is replaced with a scripted one.
- Family voice cloning needs the relative to read a sentence on screen, during that session. The sentence contains two random words, so an old recording does not pass. There is no file upload. The voice is deleted when the call ends, and deletion is retried at the next start if it fails.
- Transcripts stay in a local SQLite file and can be deleted from the report.

**What does leave the computer:** in live mode the microphone audio is streamed to Sarvam for speech recognition. A number spoken aloud is therefore part of that audio, even though Teeka never stores it. The consent screen says that audio is sent.

### Why simulate a scam at all

Companies routinely send their own staff fake phishing emails, because people learn to spot an attack by meeting one safely. Teeka is the same idea for voice. The person agrees first, is told it is fake throughout, can stop at any moment, and is shown what happened straight afterwards.

## Languages

Hindi, Tamil and Bengali calls, each with its interface, plus an English interface with live English subtitles. The Tamil and Bengali text comes from Sarvam's `sarvam-translate:v1` through `translate_drafts.py`, apart from a few lines corrected by hand where the translation changed the meaning. No native speaker has checked it yet. `docs/native-check.md` lists the consent and safety text for a native speaker to review.

## Known limits

- It has been tested in mock mode only. Live calls and latency have not been measured yet.
- Bulbul v4 has three Bengali personas, so some roles share a voice.
- It runs on localhost. Hosting live calls would need HTTPS and a TURN server. `/demo` works from any static host: deploy `frontend/dist`.

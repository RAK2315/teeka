"""Both sides of each filmed call, levelled to the narration and lined up with the picture, plus their loudness per frame."""
import json, wave
import numpy as np
from capture import CLIPS

RATE, FPS = 48000, 30
for name in ("gives_in", "holds_firm"):
    call = json.loads((CLIPS / f"{name}.call.json").read_text(encoding="utf-8"))
    stems, loud = {}, {}
    for who, a in call["audio"].items():
        with wave.open(str(CLIPS.parent / a["file"])) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        x = np.concatenate([np.zeros(int(a["start"] * RATE)), x])
        blocks = np.sqrt(np.mean(x[: len(x) // 2400 * 2400].reshape(-1, 2400) ** 2, axis=1))
        speech = np.sqrt(np.mean(blocks[blocks > 0.01] ** 2))
        x = np.clip(x * 10 ** (-19 / 20) / speech, -0.84, 0.84)
        stems[who] = x
        n = RATE // FPS
        loud[who] = [round(float(v), 3) for v in np.sqrt(np.mean(x[: len(x) // n * n].reshape(-1, n) ** 2, axis=1))]
    size = max(map(len, stems.values()))
    mix = sum(np.pad(x, (0, size - len(x))) for x in stems.values())
    with wave.open(str(CLIPS / f"{name}.mix.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((np.clip(mix, -0.9, 0.9) * 32767).astype("<i2").tobytes())
    (CLIPS / f"{name}.loud.json").write_text(json.dumps(loud))
    print(name, f"{size / RATE:.1f}s")

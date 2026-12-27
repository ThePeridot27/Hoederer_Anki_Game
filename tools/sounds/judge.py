"""What would somebody take these sounds for? A second opinion for whoever can't hear them.

    python tools/sounds/judge.py FILE.ogg ...

Prints the likeliest of AudioSet's 527 names for each sound, how soon it begins, how bright it is before and after half a second
(right should not fall, wrong should), and the Japanese that a speech recogniser understands in it, if any.

Needs pip install sherpa-onnx, and in SAMPLES/tools two models from the releases of k2-fsa/sherpa-onnx:
    audio-tagging-models/sherpa-onnx-zipformer-small-audio-tagging-2024-04-15
    asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17
"""
import glob
import os
import subprocess
import sys

import numpy as np
import sherpa_onnx as so

SR = 16000
AT = os.path.join(os.environ.get("SAMPLES", "/home/claude/samples"), "tools", "")
TAGS, WORDS = AT + "sherpa-onnx-zipformer-small-audio-tagging-2024-04-15/", AT + "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/"


def pcm(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)


def bright(x):
    if len(x) < 400:
        return 0
    p, f = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2, np.fft.rfftfreq(len(x), 1 / SR)
    return int((p * f).sum() / (p.sum() + 1e-12))


def main(files):
    tagger = so.AudioTagging(so.AudioTaggingConfig(model=so.AudioTaggingModelConfig(zipformer=so.OfflineZipformerAudioTaggingModelConfig(model=TAGS + "model.onnx"), num_threads=2), labels=TAGS + "class_labels_indices.csv", top_k=6))
    ear = so.OfflineRecognizer.from_sense_voice(model=glob.glob(WORDS + "model*.onnx")[0], tokens=WORDS + "tokens.txt", language="ja", use_itn=False) if os.path.isdir(WORDS) else None
    for f in files:
        x = pcm(f)
        top = np.abs(x).max() + 1e-9
        s = tagger.create_stream()
        s.accept_waveform(SR, np.pad(x, (0, max(0, SR - len(x)))) / top * .7)
        names = [(e.name, e.prob) for e in tagger.compute(s) if e.name != "Sound effect"]
        said = ""
        if ear and dict(names).get("Speech", 0) > .3:
            s = ear.create_stream()
            s.accept_waveform(SR, x)
            ear.decode_stream(s)
            said = "  「" + s.result.text + "」"
        print(f"{os.path.basename(f)[:-4]:22s} {len(x) / SR:4.1f} s, from {np.argmax(np.abs(x) > .12 * top) / SR:.2f}  {bright(x[800:SR // 2]):5d} > {bright(x[SR // 2:int(1.3 * SR)]):5d} Hz  " + ", ".join(f"{n} {p:.2f}" for n, p in names[:4]) + said)


if __name__ == "__main__":
    main(sys.argv[1:])

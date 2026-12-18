# -*- coding: utf-8 -*-
"""
Awaaz Studio - Free Text to Audio (Text-to-Speech) Software
- 70+ languages (Urdu, Hindi, English, Arabic, Pashto, Punjabi*, Bengali, Persian, Turkish ...)
- Natural male/female neural voices (Microsoft Edge voices via edge-tts, free, internet needed)
- Offline mode (Windows built-in voices via Windows SAPI, no internet)
- Speed / Pitch / Volume control
- Play inside app, save MP3, save SRT subtitles (for YouTube)
"""
import asyncio
import os
import sys
import threading
import time
import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Awaaz Studio"
APP_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Awaaz Studio Output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

import subprocess
import base64
import tempfile
import importlib

IS_WIN = sys.platform.startswith("win")
NO_WINDOW = 0x08000000 if IS_WIN else 0

try:
    import edge_tts
    HAS_EDGE = True
except Exception:
    edge_tts = None
    HAS_EDGE = False


def python_console_exe():
    """python.exe next to pythonw.exe (pip needs the console one)."""
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        cand = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.exists(cand):
            return cand
    return exe


def install_edge_tts():
    """Install edge-tts into the SAME Python that runs this app."""
    global edge_tts, HAS_EDGE
    if getattr(sys, "frozen", False):
        return False
    cmd = [python_console_exe(), "-m", "pip", "install", "--user", "--disable-pip-version-check", "edge-tts"]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=NO_WINDOW)
    if r.returncode != 0:
        cmd.remove("--user")
        r = subprocess.run(cmd, capture_output=True, text=True, creationflags=NO_WINDOW)
    importlib.invalidate_caches()
    try:
        import site
        p = site.getusersitepackages()
        if p not in sys.path:
            sys.path.append(p)
    except Exception:
        pass
    try:
        edge_tts = importlib.import_module("edge_tts")
        HAS_EDGE = True
    except Exception:
        HAS_EDGE = False
    return HAS_EDGE


# ==== EMBEDDED VOICE CLONE (generated) ====
import types as _types
import traceback as _tb
VC_SOURCE = r'''# -*- coding: utf-8 -*-
"""Voice clone ("My Voice") backend for Awaaz Studio (no UI here)."""
import array
import os
import re
import shutil
import subprocess
import sys
import time
import wave

IS_WIN = sys.platform.startswith("win")
NO_WINDOW = 0x08000000 if IS_WIN else 0
BASE = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "AwaazStudio")
ENV_DIR = os.path.join(BASE, "voice_engine")
ENV_PY = os.path.join(ENV_DIR, "Scripts" if IS_WIN else "bin", "python.exe" if IS_WIN else "python")
WORKER = os.path.join(BASE, "vc_worker.py")
VOICES_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Awaaz Studio Output", "My Voices")
_OLD_VOICES = os.path.join(os.path.dirname(VOICES_DIR), "Meri Awaazen")
if os.path.isdir(_OLD_VOICES) and not os.path.exists(VOICES_DIR):
    try:
        os.rename(_OLD_VOICES, VOICES_DIR)   # old folder name -> English
    except Exception:
        VOICES_DIR = _OLD_VOICES
os.makedirs(VOICES_DIR, exist_ok=True)
READY_FLAG = os.path.join(ENV_DIR, "ready.txt")
AUDIO_EXT = (".wav", ".mp3", ".m4a", ".ogg", ".flac")

SAMPLE_SCRIPT = ("السلام علیکم، میرا نام ... ہے۔ میں یہ آواز اپنی مرضی سے ریکارڈ کر رہا ہوں۔ "
                 "آج موسم بہت اچھا ہے اور میں اپنے کام کے بارے میں بات کرنا چاہتا ہوں۔ "
                 "ہم سب مل کر محنت کریں گے تو کامیابی ضرور ملے گی۔")


class Cancelled(Exception):
    pass


def ensure_worker():
    os.makedirs(BASE, exist_ok=True)
    try:
        with open(WORKER, encoding="utf-8") as f:
            if f.read() == WORKER_SOURCE:  # noqa: F821  (injected by the main app)
                return
    except Exception:
        pass
    with open(WORKER, "w", encoding="utf-8") as f:
        f.write(WORKER_SOURCE)  # noqa: F821


def engine_ready():
    return os.path.exists(ENV_PY) and os.path.exists(READY_FLAG)


def has_nvidia():
    return shutil.which("nvidia-smi") is not None


def setup_engine(base_python, on_line):
    """Create a private venv and install Chatterbox there. Streams output to on_line."""
    ensure_worker()

    def run(cmd):
        on_line("> " + " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd)))
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        for line in p.stdout:
            line = line.rstrip()
            if line:
                on_line(line)
        if p.wait() != 0:
            raise RuntimeError("Command failed: " + " ".join(cmd[-3:]))

    if not os.path.exists(ENV_PY):
        run([base_python, "-m", "venv", ENV_DIR])
    pip = [ENV_PY, "-m", "pip", "install", "--disable-pip-version-check"]
    run(pip + ["--upgrade", "pip"])
    idx = "https://download.pytorch.org/whl/cu124" if has_nvidia() else "https://download.pytorch.org/whl/cpu"
    on_line("GPU: " + ("NVIDIA found - fast mode" if has_nvidia() else "not found - CPU mode (a bit slow)"))
    run(pip + ["torch==2.6.0", "torchaudio==2.6.0", "--index-url", idx])
    run(pip + ["chatterbox-tts", "lameenc", "soundfile"])
    out = subprocess.run([ENV_PY, WORKER, "check"], capture_output=True, text=True, creationflags=NO_WINDOW)
    on_line(out.stdout.strip() or out.stderr.strip()[-800:])
    if "OK" not in out.stdout:
        raise RuntimeError("Engine check failed.")
    with open(READY_FLAG, "w") as f:
        f.write(time.ctime())


def split_text(text, limit=280):
    """Split into sentence groups so each piece converts well."""
    parts = re.split(r"(?<=[۔\.\!\?؟\n])\s*", text.strip())
    chunks, cur = [], ""
    for s in parts:
        s = s.strip()
        if not s:
            continue
        if len(cur) + len(s) + 1 <= limit:
            cur = (cur + " " + s).strip()
        else:
            if cur:
                chunks.append(cur)
            while len(s) > limit:
                cut = s.rfind(" ", 0, limit)
                cut = cut if cut > 50 else limit
                chunks.append(s[:cut])
                s = s[cut:].strip()
            cur = s
    if cur:
        chunks.append(cur)
    return chunks


def convert(ref_wav, inputs, out_path, on_line, steps=10, job=None):
    """Run worker; returns final file path. job (dict) gets 'proc' so the UI can cancel."""
    ensure_worker()
    p = subprocess.Popen([ENV_PY, WORKER, "convert", "--ref", ref_wav, "--out", out_path,
                          "--steps", str(steps)] + inputs,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    if job is not None:
        job["proc"] = p
    final, tail = None, []
    for line in p.stdout:
        line = line.rstrip()
        tail = (tail + [line])[-15:]
        if line.startswith("DONE "):
            final = line[5:].strip()
        on_line(line)
    p.wait()
    if job is not None and job.get("cancel"):
        raise Cancelled()
    if not final:
        raise RuntimeError("\n".join(tail[-6:]) or "Voice conversion failed.")
    return final


def run_story(jobfile, on_line, job=None):
    """Run the multi-voice story job; returns final file path."""
    ensure_worker()
    py = ENV_PY if os.path.exists(ENV_PY) else None
    if not py:
        raise RuntimeError("Voice Engine is not installed.")
    p = subprocess.Popen([py, WORKER, "story", jobfile], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    if job is not None:
        job["proc"] = p
    final, tail = None, []
    for line in p.stdout:
        line = line.rstrip()
        tail = (tail + [line])[-15:]
        if line.startswith("DONE "):
            final = line[5:].strip()
        on_line(line)
    p.wait()
    if job is not None and job.get("cancel"):
        raise Cancelled()
    if not final:
        raise RuntimeError("\n".join(tail[-6:]) or "Story audio could not be created.")
    return final


def rename_voice(old, new):
    src = real_voice_file(old)
    if not src:
        return
    dst = os.path.join(VOICES_DIR, new + os.path.splitext(src)[1])
    if os.path.exists(dst):
        raise RuntimeError(f"'{new}' already exists.")
    os.rename(src, dst)


# --------------------------------------------------------------------------- music (ACE-Step 1.5)
ACE_ZIP = "https://github.com/ACE-Step/ACE-Step-1.5/archive/refs/heads/main.zip"
MUSIC_PKGS = ["safetensors==0.7.0", "transformers>=4.51.0,<4.58.0", "diffusers", "accelerate>=1.12.0", "scipy",
              "soundfile", "loguru", "einops", "numba", "vector-quantize-pytorch>=1.27.15",
              "torchao>=0.16.0,<0.17.0", "toml", "diskcache", "python-dotenv", "huggingface_hub", "peft",
              "pytorch-wavelets", "pywavelets", "pyyaml", "pydantic", "tqdm", "typer-slim", "setuptools<72",
              "lameenc", "hf_xet"]


def default_music_base():
    for d in ("E:\\", "D:\\"):
        if os.path.isdir(d):
            return os.path.join(d, "AwaazStudio")
    return os.path.join(BASE, "music")


def music_paths(base):
    env = os.path.join(base, "music_env")
    return {"base": base, "repo": os.path.join(base, "ACE-Step-1.5"), "env": env,
            "py": os.path.join(env, "Scripts" if IS_WIN else "bin", "python.exe" if IS_WIN else "python"),
            "worker": os.path.join(base, "music_worker.py"), "flag": os.path.join(base, "music_ready.txt"),
            "tmp": os.path.join(base, "tmp"), "hf": os.path.join(base, "hf_cache")}


def music_ready(base):
    p = music_paths(base)
    return os.path.exists(p["flag"]) and os.path.exists(p["py"])


def music_env(base):
    p = music_paths(base)
    e = dict(os.environ)
    e.update(ACESTEP_REPO=p["repo"], ACESTEP_CHECKPOINTS_DIR=os.path.join(p["repo"], "checkpoints"),
             HF_HOME=p["hf"], TEMP=p["tmp"], TMP=p["tmp"], PIP_NO_CACHE_DIR="1", PYTHONIOENCODING="utf-8",
             ACESTEP_GENERATION_TIMEOUT="14400")  # CPU songs can take far longer than the 10-min default
    return e


def ensure_music_worker(base):
    p = music_paths(base)
    os.makedirs(base, exist_ok=True)
    with open(p["worker"], "w", encoding="utf-8") as f:
        f.write(MUSIC_WORKER_SOURCE)  # noqa: F821


def setup_music(base, base_python, on_line, job=None):
    """Download ACE-Step 1.5 + a private Python env onto the chosen drive."""
    import urllib.request
    import zipfile
    p = music_paths(base)
    for d in (base, p["tmp"], p["hf"]):
        os.makedirs(d, exist_ok=True)
    free = shutil.disk_usage(base).free / 1e9
    on_line(f"Location: {base}  ({free:.0f} GB free)")
    if free < 12:
        raise RuntimeError(f"At least 12 GB of free space is needed, only {free:.0f} GB available.")
    ver = subprocess.run([base_python, "-c", "import sys;print(sys.version_info[:2])"], capture_output=True,
                         text=True, creationflags=NO_WINDOW).stdout.strip()
    on_line("Python: " + ver)
    if ver not in ("(3, 11)", "(3, 12)"):
        raise RuntimeError("The song engine needs Python 3.11 or 3.12 (you have: %s)." % ver)
    env = music_env(base)

    def run(cmd):
        if job and job.get("cancel"):
            raise Cancelled()
        on_line("> " + " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd))[:200])
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env,
                              encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        if job is not None:
            job["proc"] = pr
        for line in pr.stdout:
            line = line.rstrip()
            if line:
                on_line(line[:300])
        if pr.wait() != 0:
            if job and job.get("cancel"):
                raise Cancelled()
            raise RuntimeError("Command failed: " + " ".join(cmd[-3:]))

    if not os.path.isdir(os.path.join(p["repo"], "acestep")):
        zp = os.path.join(p["tmp"], "ace.zip")
        on_line("Downloading ACE-Step 1.5 code from GitHub...")
        last = [0]

        def hook(n, bs, total):
            got = n * bs
            if got - last[0] > 2_000_000:
                last[0] = got
                on_line(f"  {got / 1e6:.0f} MB")
            if job and job.get("cancel"):
                raise Cancelled()
        urllib.request.urlretrieve(ACE_ZIP, zp, hook)
        with zipfile.ZipFile(zp) as z:
            top = z.namelist()[0].split("/")[0]
            z.extractall(base)
        if os.path.isdir(p["repo"]):
            shutil.rmtree(p["repo"], ignore_errors=True)
        os.rename(os.path.join(base, top), p["repo"])
        os.remove(zp)
        on_line("✔ Code ready")
    if not os.path.exists(p["py"]):
        run([base_python, "-m", "venv", p["env"]])
    pip = [p["py"], "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir"]
    run(pip + ["--upgrade", "pip"])
    torch_pk = ["torch==2.7.1", "torchaudio==2.7.1", "torchvision==0.22.1"]
    if has_nvidia():
        run(pip + torch_pk + ["--index-url", "https://download.pytorch.org/whl/cu128"])
    else:
        run(pip + torch_pk)   # on Windows the normal PyPI build is the CPU build
    run(pip + MUSIC_PKGS)
    ensure_music_worker(base)
    out = subprocess.run([p["py"], p["worker"], "check"], capture_output=True, text=True, env=env,
                         encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    on_line((out.stdout.strip() or "")[-500:] or out.stderr.strip()[-1500:])
    if "OK" not in out.stdout:
        raise RuntimeError("Engine check failed (see the log above).")
    with open(p["flag"], "w") as f:
        f.write(time.ctime())


def run_music(base, jobfile, on_line, job=None):
    p = music_paths(base)
    ensure_music_worker(base)
    os.makedirs(p["tmp"], exist_ok=True)
    pr = subprocess.Popen([p["py"], p["worker"], "generate", "--job", jobfile], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, env=music_env(base), encoding="utf-8",
                          errors="replace", creationflags=NO_WINDOW)
    if job is not None:
        job["proc"] = pr
    final, tail = None, []
    for line in pr.stdout:
        line = line.rstrip()
        tail = (tail + [line])[-25:]
        if line.startswith("DONE "):
            final = line[5:].strip()
        on_line(line)
    pr.wait()
    if job is not None and job.get("cancel"):
        raise Cancelled()
    if not final:
        raise RuntimeError("\n".join(t for t in tail if t.strip())[-900:] or "Song could not be created.")
    return final


def list_voices():
    return sorted({os.path.splitext(f)[0] for f in os.listdir(VOICES_DIR)
                   if f.lower().endswith(AUDIO_EXT) and not f.startswith("_")})


def real_voice_file(name):
    for ext in AUDIO_EXT:
        p = os.path.join(VOICES_DIR, name + ext)
        if os.path.exists(p):
            return p
    return None


def delete_voice(name):
    for f in os.listdir(VOICES_DIR):
        if os.path.splitext(f)[0] == name:
            os.remove(os.path.join(VOICES_DIR, f))


def check_and_fix_recording(src, dst):
    """Trim silence, boost a quiet recording. Returns (seconds, problems:list[str]).
    The AI only uses the first ~10 s of speech, so that part must be clean speech."""
    with wave.open(src, "rb") as w:
        ch, width, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if width != 2:
        shutil.copy(src, dst)
        return n / float(sr or 1), []
    s = array.array("h", raw)
    if ch == 2:
        s = array.array("h", [(s[i] + s[i + 1]) // 2 for i in range(0, len(s) - 1, 2)])
    win = max(1, sr // 50)  # 20 ms
    levels = [max(abs(x) for x in s[i:i + win]) if s[i:i + win] else 0 for i in range(0, len(s), win)]
    peak = max(levels) if levels else 0
    problems = []
    if peak < 300:
        return 0.0, ["The recording is silent. Check the microphone."]
    thr = max(250, peak * 0.08)
    first = next(i for i, v in enumerate(levels) if v >= thr)
    last = len(levels) - 1 - next(i for i, v in enumerate(reversed(levels)) if v >= thr)
    start = max(0, (first - 10) * win)
    end = min(len(s), (last + 15) * win)
    s = s[start:end]
    secs = len(s) / float(sr)
    speech_frames = sum(1 for v in levels[first:last + 1] if v >= thr)
    speech_secs = speech_frames * win / float(sr)
    gain = 1.0
    if peak < 9000:
        gain = min(12.0, 26000.0 / peak)
        problems.append(f"The voice was quiet - boosted {gain:.1f}x. Keep the mic closer next time.")
        s = array.array("h", [max(-32767, min(32767, int(x * gain))) for x in s])
    if speech_secs < 8:
        problems.append(f"Only ~{speech_secs:.0f} seconds of speech. 10-15 seconds is better.")
    with wave.open(dst, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(s.tobytes())
    return secs, problems


class Recorder:
    """Records from the default mic with Windows MCI (no packages)."""
    alias = "awaazrec"

    def __init__(self):
        import ctypes
        self.ctypes = ctypes
        self.mci = ctypes.windll.winmm.mciSendStringW

    def _c(self, cmd):
        buf = self.ctypes.create_unicode_buffer(256)
        err = self.mci(cmd, buf, 255, 0)
        if err:
            ebuf = self.ctypes.create_unicode_buffer(256)
            self.ctypes.windll.winmm.mciGetErrorStringW(err, ebuf, 255)
            raise RuntimeError(ebuf.value)
        return buf.value

    def start(self):
        try:
            self._c(f"close {self.alias}")
        except Exception:
            pass
        self._c(f"open new type waveaudio alias {self.alias}")
        self._c(f"set {self.alias} bitspersample 16 channels 1 samplespersec 44100 bytespersec 88200 alignment 2")
        self._c(f"record {self.alias}")

    def stop(self, path):
        self._c(f"stop {self.alias}")
        self._c(f'save {self.alias} "{path}"')
        self._c(f"close {self.alias}")
'''
WORKER_SOURCE = r'''# -*- coding: utf-8 -*-
"""
Awaaz Studio - Voice Clone worker.
Runs inside its own Python environment (so the big AI packages don't touch
your other projects). Converts generated speech into the chosen person's voice
using Chatterbox VC (Resemble AI, MIT license).

  python vc_worker.py check
  python vc_worker.py convert --ref my_voice.wav --out result.mp3 [--steps 5] part1.mp3 part2.mp3 ...
"""
import argparse
import os
import sys
import time
import warnings

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
warnings.filterwarnings("ignore")


def say(msg):
    print(msg, flush=True)


def check():
    import torch  # noqa
    from chatterbox.vc import ChatterboxVC  # noqa
    say("OK cuda=%s" % torch.cuda.is_available())


def save_audio(audio, sr, out):
    import numpy as np
    import soundfile as sf
    peak = float(np.max(np.abs(audio))) or 1.0
    audio = (audio / peak * 0.95).astype("float32")
    if out.lower().endswith(".mp3"):
        try:
            import lameenc
            enc = lameenc.Encoder()
            enc.set_bit_rate(192)
            enc.set_in_sample_rate(sr)
            enc.set_channels(1)
            enc.set_quality(2)
            pcm = (audio * 32767).astype("<i2").tobytes()
            with open(out, "wb") as f:
                f.write(enc.encode(pcm) + enc.flush())
            return out
        except Exception as e:
            say("WARN mp3 encoder missing (%s), saving WAV" % e)
            out = os.path.splitext(out)[0] + ".wav"
    sf.write(out, audio, sr)
    return out


def generate(model, path, steps):
    import librosa
    import torch
    from chatterbox.models.s3tokenizer import S3_SR
    with torch.inference_mode():
        a, _ = librosa.load(path, sr=S3_SR)
        a = torch.from_numpy(a).float().to(model.device)[None, ]
        tokens, _ = model.s3gen.tokenizer(a)
        wav, _ = model.s3gen.inference(speech_tokens=tokens, ref_dict=model.ref_dict, n_cfm_timesteps=steps)
        wav = wav.squeeze(0).detach().cpu().numpy()
        try:
            wav = model.watermarker.apply_watermark(wav, sample_rate=model.sr)
        except Exception:
            pass
    return wav


def convert(ref, out, inputs, steps):
    import numpy as np
    import torch
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    from chatterbox.vc import ChatterboxVC

    device = "cuda" if torch.cuda.is_available() else "cpu"
    say("STAGE Loading model (%s)..." % device.upper())
    model = ChatterboxVC.from_pretrained(device)
    say("STAGE Learning the voice...")
    model.set_target_voice(ref)
    pieces = []
    gap = np.zeros(int(0.22 * model.sr), dtype="float32")
    for i, f in enumerate(inputs, 1):
        t = time.time()
        wav = generate(model, f, steps)
        pieces.append(np.asarray(wav, dtype="float32").reshape(-1))
        pieces.append(gap)
        say("PROGRESS %d/%d %.1f" % (i, len(inputs), time.time() - t))
    final = save_audio(np.concatenate(pieces), model.sr, out)
    say("DONE " + final)


def _level(w):
    """Bring every piece to a similar loudness so voices match in volume."""
    import numpy as np
    w = np.asarray(w, dtype="float32").reshape(-1)
    rms = float(np.sqrt(np.mean(w ** 2))) if w.size else 0.0
    if rms > 1e-5:
        w = w * min(8.0, 0.075 / rms)
    peak = float(np.max(np.abs(w))) if w.size else 0.0
    if peak > 0.97:
        w = w * (0.97 / peak)
    return w


def story(jobfile):
    """Multi-voice story: some pieces converted to a recorded voice, others used as-is."""
    import json
    import numpy as np
    with open(jobfile, encoding="utf-8") as f:
        job = json.load(f)
    segs = job["segments"]
    steps = int(job.get("steps", 10))
    model, sr = None, 24000
    if any(s.get("ref") for s in segs):
        import torch
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        from chatterbox.vc import ChatterboxVC
        device = "cuda" if torch.cuda.is_available() else "cpu"
        say("STAGE Loading model (%s)..." % device.upper())
        model = ChatterboxVC.from_pretrained(device)
        sr = model.sr
    import librosa
    cache, current = {}, None
    pieces = []
    for i, s in enumerate(segs, 1):
        t = time.time()
        ref = s.get("ref")
        if ref:
            if ref != current:
                if ref not in cache:
                    say("STAGE Learning voice: " + os.path.basename(ref))
                    model.set_target_voice(ref)
                    cache[ref] = model.ref_dict
                model.ref_dict = cache[ref]
                current = ref
            wav = generate(model, s["file"], steps)
        else:
            wav, _ = librosa.load(s["file"], sr=sr)
        pieces.append(_level(wav))
        pieces.append(np.zeros(int(float(s.get("gap", 0.3)) * sr), dtype="float32"))
        say("PROGRESS %d/%d %.1f" % (i, len(segs), time.time() - t))
    final = save_audio(np.concatenate(pieces), sr, job["out"])
    say("DONE " + final)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("check")
    c = sub.add_parser("convert")
    c.add_argument("--ref", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--steps", type=int, default=10)
    c.add_argument("inputs", nargs="+")
    st = sub.add_parser("story")
    st.add_argument("jobfile")
    a = p.parse_args()
    try:
        if a.cmd == "check":
            check()
        elif a.cmd == "convert":
            convert(a.ref, a.out, a.inputs, a.steps)
        elif a.cmd == "story":
            story(a.jobfile)
        else:
            p.print_help()
    except Exception as e:
        import traceback
        traceback.print_exc()
        say("ERROR %s" % e)
        sys.exit(1)


if __name__ == "__main__":
    main()
'''
MUSIC_WORKER_SOURCE = r'''# -*- coding: utf-8 -*-
"""
Awaaz Studio - Song (Gaana) worker, powered by ACE-Step 1.5 (MIT license, open source).
Runs inside its own environment on the drive the user chose.

  python music_worker.py check
  python music_worker.py generate --job job.json
"""
import argparse
import json
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")
REPO = os.environ.get("ACESTEP_REPO", "")
if REPO:
    sys.path.insert(0, REPO)
    os.environ.setdefault("ACESTEP_CHECKPOINTS_DIR", os.path.join(REPO, "checkpoints"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("ACESTEP_INIT_LLM", "false")

NEEDED = ["acestep-v15-turbo", "vae", "Qwen3-Embedding-0.6B"]  # the 1.7B LM is skipped (not used on CPU)


def say(m):
    print(m, flush=True)


def ram_gb():
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                        ("avail", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong),
                        ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong)]
        m = MS()
        m.l = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.total / 1e9, m.avail / 1e9
    except Exception:
        return 0.0, 0.0


def ckpt_dir():
    return os.environ["ACESTEP_CHECKPOINTS_DIR"]


def have_models():
    from pathlib import Path
    for c in NEEDED:
        p = Path(ckpt_dir()) / c
        if not p.is_dir() or not any(p.glob("*.safetensors")) and not any(p.glob("*.bin")) and not any(p.glob("*.pt")):
            return False
    return True


def download_models():
    if have_models():
        return
    from huggingface_hub import snapshot_download
    say("STAGE Downloading the song model (~6.5 GB, first time only)...")
    snapshot_download("ACE-Step/Ace-Step1.5", local_dir=ckpt_dir(),
                      allow_patterns=[c + "/*" for c in NEEDED] + ["config.json"])
    if not have_models():
        raise RuntimeError("Model download did not finish.")


def patch_downloader():
    """Tell ACE-Step that the main model is present without the (unused) 1.7B LM."""
    try:
        import acestep.core.generation.handler.init_service_downloads as d
        d.check_main_model_exists = lambda *_a, **_k: have_models()
    except Exception as e:
        say("WARN patch: %s" % e)


def check():
    import torch  # noqa
    import acestep.handler  # noqa
    from acestep.inference import GenerationParams  # noqa
    tot, av = ram_gb()
    say("OK torch=%s ram=%.1fGB models=%s" % (torch.__version__, tot, have_models()))


def to_mp3(wav_path, mp3_path):
    import numpy as np
    import soundfile as sf
    import lameenc
    data, sr = sf.read(wav_path, dtype="float32", always_2d=True)
    peak = float(np.max(np.abs(data))) or 1.0
    if peak > 0.99:
        data = data / peak * 0.98
    ch = min(2, data.shape[1])
    pcm = (data[:, :ch] * 32767).astype("<i2").tobytes()
    enc = lameenc.Encoder()
    enc.set_bit_rate(256)
    enc.set_in_sample_rate(sr)
    enc.set_channels(ch)
    enc.set_quality(2)
    with open(mp3_path, "wb") as f:
        f.write(enc.encode(pcm) + enc.flush())
    return mp3_path


def generate(jobfile):
    with open(jobfile, encoding="utf-8") as f:
        job = json.load(f)
    import torch
    torch.set_num_threads(max(1, os.cpu_count() or 1))
    download_models()
    patch_downloader()
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationParams, GenerationConfig, generate_music

    tot, av = ram_gb()
    low_mem = job.get("low_mem")
    if low_mem is None:
        low_mem = 0 < tot < 15
    device = "cuda" if torch.cuda.is_available() else "cpu"
    say("STAGE Loading model (%s, RAM %.0f GB%s)..." % (device.upper(), tot, ", low-memory" if low_mem else ""))
    h = AceStepHandler()
    if low_mem and device == "cpu":
        orig = h._validate_quantization_setup

        def patched(*a, **k):
            h.dtype = torch.bfloat16   # half the RAM of float32
            return orig(*a, **k)
        h._validate_quantization_setup = patched
    status, ok = h.initialize_service(project_root=REPO, config_path="acestep-v15-turbo", device=device)
    if not ok:
        raise RuntimeError(str(status)[-600:])

    lyrics = job.get("lyrics", "").strip()
    instrumental = bool(job.get("instrumental")) or not lyrics
    params = GenerationParams(
        caption=job.get("style", "")[:500],
        lyrics="[Instrumental]" if instrumental else lyrics,
        instrumental=instrumental,
        vocal_language=job.get("lang", "unknown"),
        duration=float(job.get("duration", 60)),
        inference_steps=int(job.get("steps", 8)),
        shift=3.0,
        seed=int(job.get("seed", -1)),
        thinking=False,
        use_cot_metas=False,
        use_cot_caption=False,
        use_cot_language=False,
        bpm=job.get("bpm") or None,
        keyscale=job.get("key", "") or "",
    )
    count = max(1, min(2, int(job.get("count", 1))))
    config = GenerationConfig(batch_size=count, audio_format="wav", use_random_seed=int(job.get("seed", -1)) < 0)
    say("STAGE Generating song (%d seconds)..." % int(params.duration))
    t = time.time()
    outdir = os.path.dirname(job["out"])
    res = generate_music(h, None, params, config, save_dir=outdir)
    if not getattr(res, "success", False) or not res.audios:
        raise RuntimeError(getattr(res, "error", None) or "Song could not be created.")
    say("STAGE Saving MP3...")
    say("TIME %.1f" % (time.time() - t))
    outs = []
    base, ext = os.path.splitext(job["out"])
    for i, a in enumerate(res.audios[:count]):
        out = job["out"] if i == 0 else "%s (v%d)%s" % (base, i + 1, ext)
        outs.append(to_mp3(a["path"], out))
        try:
            os.remove(a["path"])
        except Exception:
            pass
    for o in outs[1:]:
        say("EXTRA " + o)
    say("DONE " + outs[0])


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("check")
    sub.add_parser("download")
    g = sub.add_parser("generate")
    g.add_argument("--job", required=True)
    a = p.parse_args()
    try:
        if a.cmd == "check":
            check()
        elif a.cmd == "download":
            download_models()
            say("OK models")
        elif a.cmd == "generate":
            generate(a.job)
        else:
            p.print_help()
    except Exception as e:
        import traceback
        traceback.print_exc()
        say("ERROR %s" % e)
        sys.exit(1)


if __name__ == "__main__":
    main()
'''
VC_ERROR = None
try:
    vc = _types.ModuleType('voice_clone')
    vc.__file__ = os.path.abspath(sys.argv[0])
    vc.WORKER_SOURCE = WORKER_SOURCE
    vc.MUSIC_WORKER_SOURCE = MUSIC_WORKER_SOURCE
    exec(compile(VC_SOURCE, 'voice_clone', 'exec'), vc.__dict__)
except Exception:
    vc = None
    VC_ERROR = _tb.format_exc()
# ==== END EMBEDDED ====


def tts_save(text, voice, path, rate, pitch, volume, status=None, job=None):
    """edge-tts -> mp3 file with automatic retries (server sometimes busy)."""
    job_ctl = job

    async def job(r, p, v):
        com = edge_tts.Communicate(text, voice, rate=f"{r:+d}%", pitch=f"{p:+d}Hz", volume=f"{v:+d}%")
        await com.save(path)
    safe = (max(-50, min(50, rate)), max(-50, min(50, pitch)), min(50, volume))
    attempts = [(rate, pitch, volume)] * 3 + [safe] * 2
    err = None
    for i, (r, p, v) in enumerate(attempts):
        if job_ctl is not None and job_ctl.get("cancel"):
            raise JobCancelled()
        try:
            run_async(job(r, p, v))
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return path
            err = RuntimeError("Received empty audio.")
        except Exception as ex:
            err = ex
        log(f"  tts retry {i + 1} failed: {err}")
        if status:
            status(f"Server busy, retrying ({i + 2}/{len(attempts)})...")
        time.sleep(1.5 + i * 2)
    raise err


class JobCancelled(Exception):
    pass


def tts_many(chunks, voice, folder, rate, pitch, volume, job, on_progress, workers=3):
    """Make many mp3 parts in parallel (faster). Returns list of paths in order."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    paths = [os.path.join(folder, f"part_{i:03d}.mp3") for i in range(1, len(chunks) + 1)]
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(tts_save, ch, voice, p, rate, pitch, volume, None, job): p
                for ch, p in zip(chunks, paths)}
        for f in as_completed(futs):
            f.result()
            done += 1
            on_progress(done, len(chunks))
    return paths


class Player:
    """Plays MP3/WAV with Windows' built-in MCI (no extra package)."""
    alias = "awaazplayer"

    def __init__(self):
        self.mci = None
        self.path = None
        self.paused = False
        if IS_WIN:
            try:
                import ctypes
                self.mci = ctypes.windll.winmm.mciSendStringW
            except Exception:
                self.mci = None

    def _cmd(self, c):
        if self.mci:
            import ctypes
            buf = ctypes.create_unicode_buffer(256)
            err = self.mci(c, buf, 255, 0)
            self._last = buf.value
            return err
        return 1

    def play(self, path, start_ms=0):
        self.stop()
        if self.mci:
            kind = "waveaudio" if path.lower().endswith(".wav") else "mpegvideo"
            if self._cmd(f'open "{path}" type {kind} alias {self.alias}') == 0:
                self._cmd(f"set {self.alias} time format milliseconds")
                cmd = f"play {self.alias}" + (f" from {int(start_ms)}" if start_ms else "")
                if self._cmd(cmd) == 0:
                    self.path = path
                    self.paused = False
                    return
        try:
            os.startfile(path)
        except Exception:
            subprocess.Popen(["xdg-open", path])

    def stop(self):
        if self.mci:
            self._cmd(f"stop {self.alias}")
            self._cmd(f"close {self.alias}")
        self.path = None
        self.paused = False

    def toggle_pause(self):
        if not self.path:
            return
        if self.paused:
            self._cmd(f"resume {self.alias}") and self._cmd(f"play {self.alias}")
            self.paused = False
        else:
            self._cmd(f"pause {self.alias}")
            self.paused = True

    def _num(self, what):
        if not self.path or self._cmd(f"status {self.alias} {what}") != 0:
            return 0
        try:
            return int(self._last)
        except Exception:
            return 0

    def position(self):
        return self._num("position")

    def length(self):
        return self._num("length")

    def playing(self):
        if not self.path or self._cmd(f"status {self.alias} mode") != 0:
            return False
        return self._last in ("playing", "paused")

    def seek(self, ms):
        if self.path:
            self._cmd(f"play {self.alias} from {int(ms)}")
            self.paused = False


def powershell(script):
    enc = base64.b64encode(script.encode("utf-16-le")).decode()
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          creationflags=NO_WINDOW)


def sapi_voices():
    r = powershell("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Add-Type -AssemblyName System.Speech; "
                   "(New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | "
                   "% { $_.VoiceInfo.Name + '|' + $_.VoiceInfo.Culture.Name + '|' + $_.VoiceInfo.Gender }")
    out = []
    for line in r.stdout.splitlines():
        parts = line.strip().split("|")
        if len(parts) == 3:
            out.append((parts[0], f"{parts[0]}  ({parts[1]}, {parts[2]})"))
    return out


def sapi_save(text, voice, path, rate, volume):
    tmp = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    tmp.write(text)
    tmp.close()
    v = voice.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SelectVoice('{v}'); $s.Rate = {max(-10, min(10, round(rate / 10)))}; "
        f"$s.Volume = {max(0, min(100, 100 + volume))}; "
        f"$s.SetOutputToWaveFile('{path.replace(chr(39), chr(39) * 2)}'); "
        f"$s.Speak([IO.File]::ReadAllText('{tmp.name}', [Text.Encoding]::UTF8)); $s.Dispose()"
    )
    try:
        r = powershell(script)
        if not os.path.exists(path) or os.path.getsize(path) < 100:
            raise RuntimeError(r.stderr.strip() or "Windows voice could not create audio.")
    finally:
        os.remove(tmp.name)

# ---------------------------------------------------------------------------
# Built-in voice list (used if the full online list can't be loaded)
# ---------------------------------------------------------------------------
BUILTIN_VOICES = {
    "Urdu (Pakistan)": [("ur-PK-UzmaNeural", "Female - Uzma"), ("ur-PK-AsadNeural", "Male - Asad")],
    "Urdu (India)": [("ur-IN-GulNeural", "Female - Gul"), ("ur-IN-SalmanNeural", "Male - Salman")],
    "Hindi": [("hi-IN-SwaraNeural", "Female - Swara"), ("hi-IN-MadhurNeural", "Male - Madhur")],
    "English (US)": [("en-US-JennyNeural", "Female - Jenny"), ("en-US-AriaNeural", "Female - Aria"),
                     ("en-US-GuyNeural", "Male - Guy"), ("en-US-ChristopherNeural", "Male - Christopher")],
    "English (UK)": [("en-GB-SoniaNeural", "Female - Sonia"), ("en-GB-RyanNeural", "Male - Ryan")],
    "English (India)": [("en-IN-NeerjaNeural", "Female - Neerja"), ("en-IN-PrabhatNeural", "Male - Prabhat")],
    "Multilingual (any language)": [("en-US-EmmaMultilingualNeural", "Female - Emma"),
                                    ("en-US-AndrewMultilingualNeural", "Male - Andrew")],
    "Arabic (Saudi)": [("ar-SA-ZariyahNeural", "Female - Zariyah"), ("ar-SA-HamedNeural", "Male - Hamed")],
    "Pashto": [("ps-AF-LatifaNeural", "Female - Latifa"), ("ps-AF-GulNawazNeural", "Male - GulNawaz")],
    "Persian (Farsi)": [("fa-IR-DilaraNeural", "Female - Dilara"), ("fa-IR-FaridNeural", "Male - Farid")],
    "Bengali": [("bn-IN-TanishaaNeural", "Female - Tanishaa"), ("bn-IN-BashkarNeural", "Male - Bashkar")],
    "Tamil": [("ta-IN-PallaviNeural", "Female - Pallavi"), ("ta-IN-ValluvarNeural", "Male - Valluvar")],
    "Marathi": [("mr-IN-AarohiNeural", "Female - Aarohi"), ("mr-IN-ManoharNeural", "Male - Manohar")],
    "Gujarati": [("gu-IN-DhwaniNeural", "Female - Dhwani"), ("gu-IN-NiranjanNeural", "Male - Niranjan")],
    "Turkish": [("tr-TR-EmelNeural", "Female - Emel"), ("tr-TR-AhmetNeural", "Male - Ahmet")],
    "Chinese (Mandarin)": [("zh-CN-XiaoxiaoNeural", "Female - Xiaoxiao"), ("zh-CN-YunxiNeural", "Male - Yunxi")],
    "Spanish": [("es-ES-ElviraNeural", "Female - Elvira"), ("es-ES-AlvaroNeural", "Male - Alvaro")],
    "French": [("fr-FR-DeniseNeural", "Female - Denise"), ("fr-FR-HenriNeural", "Male - Henri")],
    "German": [("de-DE-KatjaNeural", "Female - Katja"), ("de-DE-ConradNeural", "Male - Conrad")],
    "Russian": [("ru-RU-SvetlanaNeural", "Female - Svetlana"), ("ru-RU-DmitryNeural", "Male - Dmitry")],
    "Japanese": [("ja-JP-NanamiNeural", "Female - Nanami"), ("ja-JP-KeitaNeural", "Male - Keita")],
    "Korean": [("ko-KR-SunHiNeural", "Female - SunHi"), ("ko-KR-InJoonNeural", "Male - InJoon")],
    "Indonesian": [("id-ID-GadisNeural", "Female - Gadis"), ("id-ID-ArdiNeural", "Male - Ardi")],
    "Malay": [("ms-MY-YasminNeural", "Female - Yasmin"), ("ms-MY-OsmanNeural", "Male - Osman")],
    "Italian": [("it-IT-ElsaNeural", "Female - Elsa"), ("it-IT-DiegoNeural", "Male - Diego")],
    "Portuguese (Brazil)": [("pt-BR-FranciscaNeural", "Female - Francisca"), ("pt-BR-AntonioNeural", "Male - Antonio")],
}
PRIORITY = ["Urdu (Pakistan)", "Urdu (India)", "Hindi", "English (US)", "English (UK)", "English (India)",
            "Multilingual (any language)", "Arabic (Saudi)", "Pashto", "Persian (Farsi)"]

# Character presets: (gender, rate %, pitch Hz, volume %)
CHARACTERS = {
    "Normal Man":          ("Male",   0,   0,  20),
    "Normal Woman":        ("Female", 0,   0,  20),
    "Boy":                 ("Male",   6,  28,  25),
    "Girl":                ("Female", 6,  22,  25),
    "Child":        ("Female", 10, 45,  30),
    "Old Man":      ("Male",  -20, -22, 25),
    "Old Woman":    ("Female", -18, -18, 25),
    "Powerful Narrator":  ("Male",  -10, -15, 50),
    "Strong Woman": ("Female", -5, -6, 50),
    "Custom (use sliders)": (None, None, None, None),
}

SAMPLE_TEXT = {
    "ur": "السلام علیکم! یہ آواز اسٹوڈیو ہے۔ یہاں آپ کوئی بھی تحریر لکھ کر اسے آواز میں بدل سکتے ہیں۔",
    "hi": "नमस्ते! यह आवाज़ स्टूडियो है। यहाँ आप कोई भी टेक्स्ट लिखकर उसे आवाज़ में बदल सकते हैं।",
    "ar": "السلام عليكم! هذا استوديو الصوت.",
    "en": "Hello! This is Awaaz Studio. Type any text here and turn it into natural audio.",
}


def language_name_from_locale(locale, friendly=""):
    """Make a readable language name from a locale like ur-PK."""
    for name, voices in BUILTIN_VOICES.items():
        if voices and voices[0][0].startswith(locale + "-"):
            return name
    # FriendlyName looks like: "Microsoft Uzma Online (Natural) - Urdu (Pakistan)"
    if " - " in friendly:
        return friendly.split(" - ", 1)[1].strip()
    return locale


LOG_FILE = os.path.join(OUTPUT_DIR, "awaaz_log.txt")


def log(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}\n")
    except Exception:
        pass


def run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()



# ==== Urdu -> Devanagari transliteration ====
import re


CONS = {
    "ب": "ब", "پ": "प", "ت": "त", "ٹ": "ट", "ث": "स", "ج": "ज", "چ": "च", "ح": "ह", "خ": "ख़", "د": "द",
    "ڈ": "ड", "ذ": "ज़", "ر": "र", "ڑ": "ड़", "ز": "ज़", "ژ": "झ़", "س": "स", "ش": "श", "ص": "स", "ض": "ज़",
    "ط": "त", "ظ": "ज़", "غ": "ग़", "ف": "फ़", "ق": "क़", "ک": "क", "ك": "क", "گ": "ग", "ل": "ल", "م": "म",
    "ن": "न", "ہ": "ह", "ه": "ह", "ۃ": "त", "ة": "त",
}
ASP = {"ب": "भ", "پ": "फ", "ت": "थ", "ٹ": "ठ", "ج": "झ", "چ": "छ", "د": "ध", "ڈ": "ढ", "ک": "ख", "ك": "ख",
       "گ": "घ", "ڑ": "ढ़", "ر": "र्ह", "ل": "ल्ह", "م": "म्ह", "ن": "न्ह"}
# whole-word exceptions (very common words whose spelling does not show the vowels)
WORDS = {
    "اور": "और", "میں": "में", "ہیں": "हैं", "ہے": "है", "ہوں": "हूँ", "کہ": "कि", "یہ": "ये", "وہ": "वो",
    "کیا": "क्या", "کیوں": "क्यों", "نہیں": "नहीं", "نہ": "ना", "تھا": "था", "تھی": "थी", "تھے": "थे",
    "کو": "को", "سے": "से", "پر": "पर", "بھی": "भी", "ہی": "ही", "تو": "तो", "جو": "जो", "سب": "सब",
    "ایک": "एक", "اب": "अब", "جب": "जब", "تب": "तब", "کب": "कब", "یہاں": "यहाँ", "وہاں": "वहाँ",
    "کہاں": "कहाँ", "جہاں": "जहाँ", "میرا": "मेरा", "میری": "मेरी", "میرے": "मेरे", "تیرا": "तेरा",
    "تیری": "तेरी", "تیرے": "तेरे", "دل": "दिल", "دلوں": "दिलों", "پیار": "प्यार", 
      "خدا": "ख़ुदा", "خود": "ख़ुद", "خون": "ख़ून", "خوشی": "ख़ुशी", "خوشبو": "ख़ुशबू", "خاب": "ख़ाब", "خابوں": "ख़ाबों", "خاہش": "ख़ाहिश", "خاہشیں": "ख़ाहिशें", "خاجہ": "ख़ाजा", "محبت": "मोहब्बत", "عشق": "इश्क़",
    "زندگی": "ज़िंदगी", "دنیا": "दुनिया", "آنکھیں": "आँखें", "آنکھوں": "आँखों", "رات": "रात",
    "راتوں": "रातों", "دن": "दिन", "ساتھ": "साथ", "بات": "बात", "یاد": "याद", "تم": "तुम", "ہم": "हम",
    "آپ": "आप", "اپنا": "अपना", "اپنی": "अपनी", "اپنے": "अपने", "کوئی": "कोई", "کچھ": "कुछ", "ہر": "हर",
    "چاند": "चाँद", "آسمان": "आसमान", "ہوا": "हवा", "روشنی": "रोशनी", "دھڑکن": "धड़कन", "نام": "नाम",
    "سنا": "सुना", "بنا": "बिना", "سونا": "सूना", "سفر": "सफ़र", "نگر": "नगर", "تجھ": "तुझ", "تجھے": "तुझे",
    "مجھ": "मुझ", "مجھے": "मुझे", "لکھا": "लिखा", "آ": "आ", "جا": "जा", "رے": "रे", "کی": "की", "کا": "का",
    "کے": "के", "وفا": "वफ़ा", "جان": "जान", "صنم": "सनम", "غم": "ग़म", "آنسو": "आँसू", "بارش": "बारिश",
    "پھول": "फूल", "خوشبو": "ख़ुशबू", "منزل": "मंज़िल", "راستہ": "रास्ता", "راہوں": "राहों", "چلو": "चलो",
    "اللہ": "अल्लाह", "پاکستان": "पाकिस्तान", "ملے": "मिले", "ملا": "मिला", "مل": "मिल", "ملی": "मिली",
    "ملیں": "मिलें", "ملو": "मिलो", "کیسے": "कैसे", "کیسا": "कैसा", "کیسی": "कैसी", "کریں": "करें",
    "کرے": "करे", "کر": "कर", "کرو": "करो", "گے": "गे", "گی": "गी", "گا": "गा", "ہو": "हो", "ہوئے": "हुए",
    "ہوئی": "हुई", "ہوا،": "हुआ", "محنت": "मेहनत", "ضرور": "ज़रूर", "فاطمہ": "फ़ातिमा", "علی": "अली",
    "احمد": "अहमद", "پارک": "पार्क", "بھائی": "भाई", "بہن": "बहन", "ماں": "माँ", "باپ": "बाप", "دوست": "दोस्त",
    "کامیابی": "कामयाबी", "شکریہ": "शुक्रिया", "سلام": "सलाम", "السلام": "अस्सलाम", "علیکم": "अलैकुम",
    "وعلیکم": "वालैकुम", "خوش": "ख़ुश", "خوشی": "ख़ुशी", "غم": "ग़म", "دعا": "दुआ", "نور": "नूर",
    "کہانی": "कहानी", "گانا": "गाना", "گیت": "गीत", "لب": "लब", "ہونٹ": "होंठ", "چہرہ": "चेहरा",
    "سورج": "सूरज", "ستارے": "सितारे", "تارے": "तारे", "پھر": "फिर", "صبح": "सुबह", "شام": "शाम",
    "دور": "दूर", "پاس": "पास", "ہمیشہ": "हमेशा", "کبھی": "कभी", "سدا": "सदा", "جیسے": "जैसे",
    "ایسے": "ऐसे", "ویسے": "वैसे", "لیکن": "लेकिन", "مگر": "मगर", "اگر": "अगर", "کیونکہ": "क्योंकि",
    "ہوں": "हूँ", "رہا": "रहा", "رہی": "रही", "رہے": "रहे", "گیا": "गया", "گئی": "गई", "گئے": "गए",
    "دیا": "दिया", "لیا": "लिया", "کیا،": "किया", "سکتا": "सकता", "چاہیے": "चाहिए", "چاہتا": "चाहता",
    "انتظار": "इंतज़ार", "اظہار": "इज़हार", "حال": "हाल", "خیال": "ख़याल", "سوال": "सवाल", "جواب": "जवाब",
    "مسکان": "मुस्कान", "بوندیں": "बूँदें", "بوند": "बूँद", "پرندے": "परिंदे", "پرندہ": "परिंदा",
    "اڑتے": "उड़ते", "اڑنا": "उड़ना", "قسمت": "क़िस्मत", "عید": "ईद", "مبارک": "मुबारक", "مسافر": "मुसाफ़िर",
    "محفل": "महफ़िल", "شہر": "शहर", "گلی": "गली", "دیوانہ": "दीवाना", "دیوانی": "दीवानी", "مستانہ": "मस्ताना",
    "ترانہ": "तराना", "زمانہ": "ज़माना", "فسانہ": "फ़साना", "نشہ": "नशा", "جنون": "जुनून", "سکون": "सुकून",
    "قرار": "क़रार", "بے": "बे", "کون": "कौन", "جس": "जिस", "اس": "उस", "ان": "उन", "انہیں": "उन्हें",
    "جنہیں": "जिन्हें", "کسی": "किसी", "کسے": "किसे", "سنو": "सुनो", "سن": "सुन", "دیکھو": "देखो",
    "دیکھا": "देखा", "رو": "रो", "رونا": "रोना", "ہنسی": "हँसी", "مسکرا": "मुस्कुरा", "گلاب": "गुलाब", "دھوپ": "धूप", "بادل": "बादल", "ساون": "सावन", "گلشن": "गुलशन", "بلبل": "बुलबुल",
}

LEX_TEXT = """# ---- function words / pronouns / particles
اور=और میں=में ہیں=हैं ہے=है ہوں=हूँ کہ=कि یہ=ये وہ=वो کیا=क्या کیوں=क्यों نہیں=नहीं نہ=ना
تھا=था تھی=थी تھے=थे تھیں=थीं کو=को سے=से پر=पर پہ=पे بھی=भी ہی=ही تو=तो جو=जो سب=सब
ایک=एक اب=अब جب=जब تب=तब کب=कब یہاں=यहाँ وہاں=वहाँ کہاں=कहाँ جہاں=जहाँ یوں=यूँ کیوں=क्यों
میرا=मेरा تیرا=तेरा تمہارا=तुम्हारा ہمارا=हमारा آپکا=आपका اپنا=अपना سارا=सारा کیسا=कैसा ایسا=ऐसा
ویسا=वैसा جیسا=जैसा کتنا=कितना اتنا=इतना جتنا=जितना کون=कौन جس=जिस اس=उस ان=उन انہیں=उन्हें
جنہیں=जिन्हें انہوں=उन्हों جنہوں=जिन्हों اسے=उसे جسے=जिसे کسی=किसी کسے=किसे کس=किस
تم=तुम ہم=हम آپ=आप میں=में مجھ=मुझ مجھے=मुझे تجھ=तुझ تجھے=तुझे ہمیں=हमें تمہیں=तुम्हें
کوئی=कोई کچھ=कुछ ہر=हर پھر=फिर کبھی=कभी سدا=सदा ہمیشہ=हमेशा آج=आज کل=कल ابھی=अभी
تبھی=तभी جبھی=जभी یونہی=यूँही لیکن=लेकिन مگر=मगर اگر=अगर کیونکہ=क्योंकि تاکہ=ताकि
بلکہ=बल्कि یعنی=यानी شاید=शायद ضرور=ज़रूर بس=बस صرف=सिर्फ़ بہت=बहुत زیادہ=ज़्यादा کم=कम
بغیر=बग़ैर بنا=बिना ساتھ=साथ پاس=पास دور=दूर اندر=अंदर باہر=बाहर اوپر=ऊपर نیچے=नीचे
آگے=आगे پیچھے=पीछे بیچ=बीच قریب=क़रीब جیسے=जैसे ایسے=ऐसे ویسے=वैसे کیسے=कैसे
کی=की کا=का کے=के گے=गे گی=गी گا=गा رے=रे او=ओ اے=ऐ ہائے=हाए واہ=वाह آہ=आह
ہاں=हाँ جی=जी اچھا=अच्छा بالکل=बिल्कुल فی=फ़ी الحال=अल-हाल یا=या نا=ना
خود=ख़ुद سب=सब ساری=सारी سارے=सारे خدارا=ख़ुदारा تلک=तलक تک=तक لئے=लिए لیے=लिए
والا=वाला والی=वाली والے=वाले سوا=सिवा علاوہ=अलावा ورنہ=वरना چاہے=चाहे

# ---- religion / greetings
اللہ=अल्लाह خدا=ख़ुदा رب=रब مولا=मौला نبی=नबी رسول=रसूल محمد=मुहम्मद مصطفیٰ=मुस्तफ़ा
مصطفی=मुस्तफ़ा حسین=हुसैन علی=अली فاطمہ=फ़ातिमा احمد=अहमद عید=ईद مبارک=मुबारक دعا=दुआ
نماز=नमाज़ سجدہ=सजदा قرآن=क़ुरआन ایمان=ईमान کرم=करम رحمت=रहमत نور=नूर جنت=जन्नत
عرش=अर्श فرش=फ़र्श مدینہ=मदीना مکہ=मक्का کعبہ=काबा سلام=सलाम السلام=अस्सलाम
علیکم=अलैकुम وعلیکم=व-अलैकुम شکریہ=शुक्रिया انشاءاللہ=इंशाअल्लाह ماشاءاللہ=माशाअल्लाह
سبحان=सुब्हान الحمدللہ=अल्हम्दुलिल्लाह بسم=बिस्म قلندر=क़लंदर درویش=दरवेश فقیر=फ़क़ीर
پیر=पीर مرشد=मुर्शिद صوفی=सूफ़ी ولی=वली حمد=हम्द نعت=नात منقبت=मनक़बत

# ---- love / poetry vocabulary
دل=दिल جان=जान جاں=जाँ پیار=प्यार محبت=मोहब्बत عشق=इश्क़ الفت=उल्फ़त چاہت=चाहत
وفا=वफ़ा بےوفا=बेवफ़ा جفا=जफ़ा صنم=सनम ساجن=साजन سجن=सजन سجنا=सजना ساجنا=साजना
محبوب=महबूब دلبر=दिलबर دلدار=दिलदार جاناں=जानाँ جانم=जानम ہمدم=हमदम ہمسفر=हमसफ़र
دلربا=दिलरुबा یار=यार یارا=यारा ماہی=माही پیا=पिया سیاں=सैयाँ بالم=बालम
غم=ग़म درد=दर्द دکھ=दुख سکھ=सुख آنسو=आँसू اشک=अश्क آہیں=आहें تنہا=तन्हा تنہائی=तन्हाई
جدائی=जुदाई ملن=मिलन وصل=वस्ल ہجر=हिज्र فراق=फ़िराक़ انتظار=इंतज़ार اظہار=इज़हार
اقرار=इक़रार انکار=इनकार قرار=क़रार بےقرار=बेक़रार بےقراری=बेक़रारी سکون=सुकून چین=चैन
جنون=जुनून دیوانہ=दीवाना دیوانی=दीवानी دیوانگی=दीवानगी پاگل=पागल مستانہ=मस्ताना مستی=मस्ती
نشہ=नशा خمار=ख़ुमार جام=जाम ساقی=साक़ी میخانہ=मैख़ाना مے=मै پیمانہ=पैमाना ساغر=साग़र
شراب=शराब محفل=महफ़िल بزم=बज़्म شمع=शमा پروانہ=परवाना چراغ=चिराग़ دیا=दिया
ارمان=अरमान آرزو=आरज़ू تمنا=तमन्ना حسرت=हसरत خواب=ख़ाब خاب=ख़ाब خواہش=ख़ाहिश خاہش=ख़ाहिश
امید=उम्मीद یاد=याद یادیں=यादें خیال=ख़याल خیالات=ख़यालात دھیان=ध्यान سوچ=सोच
وعدہ=वादा قسم=क़सम عہد=अहद بھروسہ=भरोसा یقین=यक़ीन اعتبار=ऐतबार شک=शक گمان=गुमान
حسن=हुस्न جمال=जमाल ادا=अदा ناز=नाज़ نخرہ=नख़रा شرم=शर्म حیا=हया پردہ=पर्दा گھونگھٹ=घूँघट
زلف=ज़ुल्फ़ زلفیں=ज़ुल्फ़ें آنکھ=आँख آنکھیں=आँखें آنکھوں=आँखों نین=नैन نینا=नैना نظر=नज़र
نگاہ=निगाह نظریں=नज़रें چہرہ=चेहरा مکھڑا=मुखड़ा لب=लब ہونٹ=होंठ مسکان=मुस्कान مسکراہٹ=मुस्कुराहट
ہنسی=हँसी آواز=आवाज़ صدا=सदा لہجہ=लहजा بات=बात باتیں=बातें کہانی=कहानी داستان=दास्तान
فسانہ=फ़साना افسانہ=अफ़साना قصہ=क़िस्सा گیت=गीत گانا=गाना نغمہ=नग़मा ترانہ=तराना غزل=ग़ज़ल
شعر=शेर شاعر=शायर شاعری=शायरी نظم=नज़्म سر=सुर تال=ताल ساز=साज़ راگ=राग سرگم=सरगम
قسمت=क़िस्मत تقدیر=तक़दीर نصیب=नसीब مقدر=मुक़द्दर زندگی=ज़िंदगी موت=मौत عمر=उम्र
لمحہ=लम्हा لمحے=लम्हे پل=पल گھڑی=घड़ी وقت=वक़्त زمانہ=ज़माना صدی=सदी
دنیا=दुनिया جہاں=जहाँ جہان=जहान عالم=आलम دیس=देस وطن=वतन پردیس=परदेस گھر=घर آنگن=आँगन
شہر=शहर گاؤں=गाँव گلی=गली راستہ=रास्ता راستے=रास्ते راہ=राह راہیں=राहें راہوں=राहों منزل=मंज़िल
سفر=सफ़र مسافر=मुसाफ़िर قافلہ=क़ाफ़िला کارواں=कारवाँ ساحل=साहिल کنارہ=किनारा کنارے=किनारे
دریا=दरिया سمندر=समंदर ندی=नदी لہر=लहर لہریں=लहरें موج=मौज طوفان=तूफ़ान کشتی=कश्ती
آسمان=आसमान زمین=ज़मीन چاند=चाँद سورج=सूरज ستارہ=सितारा ستارے=सितारे تارا=तारा تارے=तारे
روشنی=रोशनी اجالا=उजाला اندھیرا=अँधेरा اندھیرے=अँधेरे سایہ=साया سائے=साए دھوپ=धूप چھاؤں=छाँव
بادل=बादल بارش=बारिश برسات=बरसात ساون=सावन بوند=बूँद بوندیں=बूँदें ہوا=हवा ہوائیں=हवाएँ
پون=पवन بہار=बहार خزاں=ख़िज़ाँ موسم=मौसम سردی=सर्दी گرمی=गर्मी صبح=सुबह سحر=सहर شام=शाम
رات=रात راتیں=रातें راتوں=रातों دن=दिन شب=शब دوپہر=दोपहर چاندنی=चाँदनी کہکشاں=कहकशाँ
پھول=फूल پھولوں=फूलों گلاب=गुलाब کلی=कली کلیاں=कलियाँ گلشن=गुलशन چمن=चमन باغ=बाग़
گل=गुल بلبل=बुलबुल کوئل=कोयल پرندہ=परिंदा پرندے=परिंदे پنچھی=पंछी تتلی=तितली خوشبو=ख़ुशबू
مٹی=मिट्टी پہاڑ=पहाड़ پربت=पर्वत وادی=वादी جنگل=जंगल صحرا=सहरा ریت=रेत پانی=पानी آگ=आग
دھواں=धुआँ شعلہ=शोला چنگاری=चिंगारी برف=बर्फ़ شبنم=शबनम ماں=माँ باپ=बाप بابا=बाबा
ابو=अब्बू امی=अम्मी بیٹا=बेटा بیٹی=बेटी بھائی=भाई بہن=बहन دوست=दोस्त دوستی=दोस्ती
دشمن=दुश्मन رشتہ=रिश्ता رشتے=रिश्ते اپنے=अपने پرائے=पराए لوگ=लोग انسان=इंसान آدمی=आदमी
بچہ=बच्चा بچے=बच्चे لڑکا=लड़का لڑکی=लड़की دلہن=दुल्हन دولہا=दूल्हा شادی=शादी مہندی=मेहंदी
دلہا=दूल्हा بارات=बारात ڈولی=डोली رخصتی=रुख़सती سہرا=सेहरा کنگن=कंगन چوڑی=चूड़ी پائل=पायल
بندیا=बिंदिया کاجل=काजल دوپٹہ=दुपट्टा آنچل=आँचल چنری=चुनरी
دھڑکن=धड़कन دھڑکنیں=धड़कनें سانس=साँस سانسیں=साँसें سینہ=सीना روح=रूह جسم=जिस्म خون=ख़ून
زخم=ज़ख़्म مرہم=मरहम دوا=दवा شفا=शिफ़ा درماں=दरमाँ تڑپ=तड़प آہ=आह فریاد=फ़रियाद
شکوہ=शिकवा گلہ=गिला شکایت=शिकायत معاف=माफ़ معافی=माफ़ी توبہ=तौबा عذاب=अज़ाब سزا=सज़ा
خطا=ख़ता گناہ=गुनाह قصور=क़ुसूर حق=हक़ سچ=सच جھوٹ=झूठ سچائی=सच्चाई حقیقت=हक़ीक़त
خوشی=ख़ुशी خوشیاں=ख़ुशियाँ خوش=ख़ुश اداس=उदास اداسی=उदासी غمگین=ग़मगीन ویران=वीरान
سونا=सूना سنسان=सुनसान خاموش=ख़ामोश خاموشی=ख़ामोशी شور=शोर سکوت=सुकूत
نیند=नींद خوابوں=ख़ाबों سپنا=सपना سپنے=सपने حسین=हसीन خوبصورت=ख़ूबसूरत پیارا=प्यारा
میٹھا=मीठा کڑوا=कड़वा نیا=नया نئی=नई نئے=नए پرانا=पुराना اچھی=अच्छी برا=बुरा
بڑا=बड़ा چھوٹا=छोटा لمبا=लंबा گہرا=गहरा اونچا=ऊँचा سچا=सच्चा جھوٹا=झूठा
اکیلا=अकेला تنہا=तन्हा بیگانہ=बेगाना انجانا=अनजाना انجان=अनजान اجنبی=अजनबी
آزاد=आज़ाद آزادی=आज़ादी قید=क़ैद پنجرہ=पिंजरा زنجیر=ज़ंजीर دیوار=दीवार در=दर دروازہ=दरवाज़ा
کھڑکی=खिड़की آئینہ=आईना تصویر=तस्वीर چوکھٹ=चौखट مکان=मकान محل=महल
قلب=क़ल्ब ذکر=ज़िक्र فکر=फ़िक्र شکر=शुक्र صبر=सब्र جذبہ=जज़्बा جذبات=जज़्बात احساس=एहसास
لذت=लज़्ज़त نعمت=नेमत عزت=इज़्ज़त ذلت=ज़िल्लत شہرت=शोहरत دولت=दौलत غربت=ग़ुरबत امیر=अमीर غریب=ग़रीब
بادشاہ=बादशाह شہزادی=शहज़ादी شہزادہ=शहज़ादा رانی=रानी راجہ=राजा ملکہ=मलिका
مہک=महक چمک=चमक جھلک=झलक پلک=पलक پلکیں=पलकें آہٹ=आहट
وجہ=वजह مطلب=मतलब معنی=मानी بعد=बाद پہلے=पहले پہلا=पहला آخر=आख़िर آخری=आख़िरी
شروع=शुरू ختم=ख़त्म مشکل=मुश्किल آسان=आसान ممکن=मुमकिन ناممکن=नामुमकिन
ضرورت=ज़रूरत کمی=कमी خالی=ख़ाली پورا=पूरा ادھورا=अधूरा تھوڑا=थोड़ा ذرا=ज़रा
شعور=शऊर علم=इल्म عقل=अक़्ल ہوش=होश بیہوش=बेहोश مدہوش=मदहोश
محنت=मेहनत کامیابی=कामयाबी ہمت=हिम्मत حوصلہ=हौसला طاقت=ताक़त جیت=जीत ہار=हार
پاکستان=पाकिस्तान کراچی=कराची لاہور=लाहौर اسلام=इस्लाम قوم=क़ौम ملت=मिल्लत پرچم=परचम
سپاہی=सिपाही شہید=शहीद غازی=ग़ाज़ी جھنڈا=झंडा ترانے=तराने
پارک=पार्क بازار=बाज़ार اسکول=स्कूल کتاب=किताब قلم=क़लम خط=ख़त پیغام=पैग़ाम
نام=नाम چیز=चीज़ کام=काम بات=बात حال=हाल سوال=सवाल جواب=जवाब حساب=हिसाब
جیون=जीवन سنسار=संसार من=मन تن=तन دھن=धन پریم=प्रेम پریتم=प्रीतम ساتھی=साथी سجنی=सजनी
گوری=गोरी کالی=काली رنگ=रंग رنگین=रंगीन سنہرا=सुनहरा سنہری=सुनहरी چاندی=चाँदी سونے=सोने
نیلا=नीला ہرا=हरा لال=लाल سرخ=सुर्ख़ سفید=सफ़ेद کالا=काला گلابی=गुलाबी
شکل=शक्ल صورت=सूरत سیرت=सीरत کردار=किरदार انداز=अंदाज़ طریقہ=तरीक़ा
چائے=चाय کھانا=खाना روٹی=रोटी
تیز=तेज़ آہستہ=आहिस्ता دھیرے=धीरे جلدی=जल्दी
ماحول=माहौल منظر=मंज़र نظارہ=नज़ारा جلوہ=जलवा رونق=रौनक़
اشارہ=इशारा اشارے=इशारे پہیلی=पहेली راز=राज़ رازدار=राज़दार
قدم=क़दम قدموں=क़दमों ہاتھ=हाथ ہاتھوں=हाथों سر=सर پاؤں=पाँव کاندھا=काँधा کندھا=कंधा
دامن=दामन آغوش=आग़ोश بانہیں=बाँहें باہیں=बाँहें بانہوں=बाँहों باہوں=बाँहों
مزار=मज़ार قبر=क़ब्र کفن=कफ़न جنازہ=जनाज़ा
حبیب=हबीब رقیب=रक़ीब عاشق=आशिक़ معشوق=माशूक़ عاشقی=आशिक़ी
ستم=सितम ستمگر=सितमगर ظالم=ज़ालिम ظلم=ज़ुल्म قاتل=क़ातिल
غرور=ग़ुरूर تکبر=तकब्बुर عاجزی=आजिज़ी

# ---- numbers
دو=दो تین=तीन چار=चार پانچ=पाँच چھ=छह سات=सात آٹھ=आठ نو=नौ دس=दस سو=सो ہزار=हज़ार لاکھ=लाख

# ---- batch 2: words whose short vowels the script hides
غالب=ग़ालिब نکما=निकम्मा امتحان=इम्तिहान امتحاں=इम्तिहाँ خودی=ख़ुदी بلند=बुलंद خدایا=ख़ुदाया بوٹا=बूटा
وصال=विसाल مرے=मेरे مری=मेरी مرا=मेरा کرن=किरन ٹھکانہ=ठिकाना ٹھکانا=ठिकाना طبیعت=तबीयत معلوم=मालूम
دھن=धुन رضا=रज़ा سبب=सबब کاروبار=कारोबार گواہ=गवाह بندہ=बंदा بندے=बंदे محسوس=महसूस مسئلہ=मसला
مسلسل=मुसलसल مقام=मुक़ाम مکمل=मुकम्मल مجبور=मजबूर مجبوری=मजबूरी مشہور=मशहूर مہربان=मेहरबान
مہربانی=मेहरबानी مشعل=मशअल مہتاب=महताब ماہتاب=माहताब آفتاب=आफ़ताब گلزار=गुलज़ार گلستاں=गुलिस्ताँ
گلستان=गुलिस्तान جگنو=जुगनू جھیل=झील جھرنا=झरना کنول=कँवल کمال=कमाल جوانی=जवानी جوان=जवान
بچپن=बचपन بڑھاپا=बुढ़ापा سہارا=सहारा کنارا=किनारा لمس=लम्स بوسہ=बोसा سرور=सुरूर حضور=हुज़ूर
سرکار=सरकार دربار=दरबार مستقبل=मुस्तक़बिल ماضی=माज़ी تاریخ=तारीख़ لفظ=लफ़्ज़ الفاظ=अल्फ़ाज़ حرف=हर्फ़
سبق=सबक़ استاد=उस्ताद شاگرد=शागिर्द ہنر=हुनर فن=फ़न تحفہ=तोहफ़ा خزانہ=ख़ज़ाना ہیرا=हीरा موتی=मोती
گوہر=गौहर زیور=ज़ेवर شہنائی=शहनाई ڈھول=ढोल ڈھولک=ढोलक بانسری=बाँसुरी ستار=सितार طبلہ=तबला
دھنک=धनक گھٹا=घटा بجلی=बिजली پروائی=पुरवाई ٹھنڈا=ठंडा ٹھنڈی=ठंडी گرم=गर्म نرم=नर्म سخت=सख़्त
کمزور=कमज़ोर مضبوط=मज़बूत بہادر=बहादुर دلیر=दिलेर شیر=शेर عقاب=उक़ाब شاہین=शाहीन پرواز=परवाज़
اڑان=उड़ान بلندی=बुलंदी عروج=उरूज زوال=ज़वाल کوشش=कोशिश محنتی=मेहनती کدھر=किधर ادھر=इधर
جدھر=जिधर کہیں=कहीं یہیں=यहीं وہیں=वहीं سبھی=सभी ہرگز=हरगिज़ فقط=फ़क़त محض=महज़ البتہ=अलबत्ता
گویا=गोया حالانکہ=हालाँकि خیر=ख़ैर خبر=ख़बर سنگ=संग سنگدل=संगदिल پتھر=पत्थर شیشہ=शीशा
دھاگا=धागा دھاگہ=धागा ریشم=रेशम مخمل=मख़मल چادر=चादर بستر=बिस्तर کمرہ=कमरा چھت=छत
پگلی=पगली سہیلی=सहेली سکھی=सखी ہمجولی=हमजोली پیاس=प्यास پیاسا=प्यासा بھوک=भूख مزدور=मज़दूर
کسان=किसान کھیت=खेत فصل=फ़स्ल سرسوں=सरसों سمروں=सुमिरूँ مالا=माला پی=पी بندگی=बंदगी
مسکراتے=मुस्कुराते گنگناتے=गुनगुनाते تمہارے=तुम्हारे ہمارے=हमारे بیچارہ=बेचारा بیچاری=बेचारी
ضد=ज़िद ضدی=ज़िद्दी غصہ=ग़ुस्सा پیارے=प्यारे پیاری=प्यारी ماحول=माहौल جستجو=जुस्तजू
گفتگو=गुफ़्तगू آبرو=आबरू روبرو=रूबरू خوشبو=ख़ुशबू 
تصور=तसव्वुर تبسم=तबस्सुम ترنم=तरन्नुम تعلق=तअल्लुक़ تکلف=तकल्लुफ़ تقاضا=तक़ाज़ा تماشا=तमाशा
مقدس=मुक़द्दस معصوم=मासूम معصومیت=मासूमियत مشغلہ=मशग़ला مسرت=मसर्रत محترم=मोहतरम محفوظ=महफ़ूज़
مخلص=मुख़्लिस مصروف=मसरूफ़ مطمئن=मुतमइन ملاقات=मुलाक़ात مقابلہ=मुक़ाबला مسلمان=मुसलमान
عادت=आदत عبادت=इबादत عنایت=इनायत عداوت=अदावत علامت=अलामत عزیز=अज़ीज़ عجیب=अजीब عظیم=अज़ीम
عام=आम عاشقانہ=आशिक़ाना عقیدت=अक़ीदत عرض=अर्ज़ عذر=उज़्र عیش=ऐश عین=ऐन عکس=अक्स
شعلے=शोले شعور=शऊर بعد=बाद بعض=बाज़ جعل=जअल معاملہ=मामला معمول=मामूल
اسیر=असीर اثر=असर اکثر=अक्सर اکیلی=अकेली انمول=अनमोल انوکھا=अनोखा اجڑا=उजड़ा اجڑی=उजड़ी
اداسیاں=उदासियाँ اجالے=उजाले امنگ=उमंग انگلی=उँगली اونچی=ऊँची اڑنے=उड़ने
دیں=दें لیں=लें جیوے=जीवे زندہ=ज़िंदा پائندہ=पाइंदा مست=मस्त نمبر=नंबर کجا=कुजा دما=दमा
آباد=आबाद سوہنی=सोहनी دھرتی=धरती جھولی=झोली کمند=कमंद فاصلہ=फ़ासला لوری=लोरी جگ=जग
ادھار=उधार ارماں=अरमाँ رشک=रश्क رنجش=रंजिश سکردو=स्कर्दू سہانا=सुहाना سہانی=सुहानी شرابی=शराबी
قمر=क़मर مزا=मज़ा مزہ=मज़ा پردیسی=परदेसी پہلو=पहलू چپکے=चुपके چپکے=चुपके گلگت=गिलगित ہنزہ=हुंज़ा
بلتستان=बल्तिस्तान اسکردو=स्कर्दू شگر=शिगर دیوسائی=देवसाई قراقرم=क़राक़ोरम ہمالیہ=हिमालय
گلیشیئر=ग्लेशियर پشاور=पेशावर کوئٹہ=क्वेटा سندھ=सिंध پنجاب=पंजाब
اسلام‌آباد=इस्लामाबाद
"""
ROOTS_TEXT = """کہ=कह سن=सुन دیکھ=देख چل=चल جل=जल مل=मिल لکھ=लिख پڑھ=पढ़ رو=रो ہنس=हँस گا=गा آ=आ جا=जा
کر=कर ہو=हो رہ=रह بیت=बीत ٹوٹ=टूट توڑ=तोड़ چھوڑ=छोड़ بول=बोल سوچ=सोच جی=जी مر=मर ڈر=डर بن=बन
بدل=बदल سمجھ=समझ پکار=पुकार بلا=बुला ملا=मिला سجا=सजा بسا=बसा بھول=भूल رک=रुक کھو=खो پا=पा
دے=दे لے=ले سو=सो جاگ=जाग بیٹھ=बैठ اٹھ=उठ گر=गिर اڑ=उड़ ڈھونڈ=ढूँढ تڑپ=तड़प ترس=तरस
برس=बरस بہ=बह کھل=खिल مسکرا=मुस्कुरा گنگنا=गुनगुना چمک=चमक مہک=महक دھڑک=धड़क سہ=सह
کٹ=कट گزر=गुज़र ٹھہر=ठहर لوٹ=लौट چاہ=चाह مان=मान جان=जान پہچان=पहचान سنبھل=सँभल
سنبھال=सँभाल بچھڑ=बिछड़ بکھر=बिखर نکھر=निखर سنور=सँवर ڈوب=डूब بھیگ=भीग روک=रोक مٹ=मिट
مٹا=मिटा لگ=लग لگا=लगा دکھ=दिख دکھا=दिखा سکھا=सिखा سیکھ=सीख کھیل=खेल کھا=खा پی=पी رکھ=रख
پوچھ=पूछ بتا=बता سنا=सुना بجا=बजा نبھا=निभा چھپ=छुप چھپا=छुपा کھول=खोल جیت=जीत ہار=हार
ڈال=डाल اتر=उतर چڑھ=चढ़ بھاگ=भाग دوڑ=दौड़ مچل=मचल تھام=थाम سلگ=सुलग جھوم=झूम ناچ=नाच
پھیل=फैल سمٹ=सिमट ابھر=उभर نکل=निकल ڈھل=ढल کھلا=खिला جلا=जला بجھ=बुझ بجھا=बुझा تھک=थक
سمجھا=समझा گھوم=घूम چھو=छू ٹھکرا=ठुकरा تڑپا=तड़पा رلا=रुला ہنسا=हँसा بہلا=बहला سلا=सुला
جگا=जगा بھر=भर بیچ=बेच خرید=ख़रीद مانگ=माँग بانٹ=बाँट پہنچ=पहुँच چن=चुन بچ=बच بچا=बचा
سنبھلا=सँभला اپنا=अपना گھبرا=घबरा شرما=शरमा لہرا=लहरा بلک=बिलख سسک=सिसक
بہا=बहा سک=सक دکھا=दिखा سنبھل=सँभल
"""


def _load(txt):
    d = {}
    for line in txt.splitlines():
        if line.strip().startswith("#"):
            continue
        for tok in line.split():
            if "=" in tok:
                a, b = tok.split("=", 1)
                d[a] = b
    return d


WORDS.update(_load(LEX_TEXT))
ROOTS = _load(ROOTS_TEXT)
DIAC = {"َ": "", "ِ": "ि", "ُ": "ु", "ٰ": "ा", "ْ": "्", "ً": "न"}
MATRA = {"ा": "आ", "ि": "इ", "ी": "ई", "ु": "उ", "ू": "ऊ", "े": "ए", "ै": "ऐ", "ो": "ओ", "ौ": "औ"}
PUNCT = {"،": ",", "۔": ".", "؟": "?", "؛": ";", "٪": "%"}
ARABIC = re.compile("[\u0621-\u065F\u0670-\u06D3\u06D5]+")


def _word(w):
    plain = re.sub("[ً-ْٰ]", "", w)   # without diacritics
    if plain in WORDS:
        return WORDS[plain]
    out = []
    prev_cons = False          # last emitted thing was a consonant (can take a matra)
    i, n = 0, len(w)
    while i < n:
        ch = w[i]
        nxt = w[i + 1] if i + 1 < n else ""
        pdia = w[i - 1] if i > 0 and w[i - 1] in DIAC else ""
        at_start = not out
        if ch in DIAC:
            m = DIAC[ch]
            if m and prev_cons:
                out.append(m)
                if m != "्":
                    prev_cons = False
            i += 1
            continue
        if ch == "ّ":                      # shadda: double the last consonant
            if out:
                last = out[-1]
                out[-1] = last + "्" + last
            i += 1
            continue
        if ch == "آ":
            out.append("आ")
            prev_cons = False
        elif ch in "اع":
            if at_start:
                # initial alif + vowel letter = a single independent vowel
                if nxt == "ی" or nxt == "ي":
                    out.append("ए")
                    i += 2
                    prev_cons = False
                    continue
                if nxt == "و":
                    out.append("औ" if w[i + 2:i + 3] == "ر" else "ओ")
                    i += 2
                    prev_cons = False
                    continue
                if nxt in DIAC:
                    out.append({"ِ": "इ", "ُ": "उ"}.get(nxt, "अ"))
                    i += 2
                    prev_cons = False
                    continue
                out.append("अ")
                prev_cons = False
            elif ch == "ع":
                pass                        # usually silent inside a word
            elif prev_cons:
                out.append("ा")
                prev_cons = False
            else:
                out.append("आ")
        elif ch == "و":
            if at_start or nxt in ("ا", "ی", "ے", "ِ", "َ"):
                out.append("व")
                prev_cons = True
            elif prev_cons:
                out.append("ू" if pdia == "ُ" else "ो")
                prev_cons = False
            elif out and out[-1] == "ु":
                out[-1] = "ू"
            else:
                out.append("ऊ" if pdia == "ُ" else "ओ")
                prev_cons = False
        elif ch in ("ی", "ي", "ى"):
            final = (i == n - 1) or (nxt == "ں" and i == n - 2)
            if at_start or nxt in ("ا", "و", "ے"):
                out.append("य")
                prev_cons = True
            elif prev_cons:
                if final:
                    out.append("ी")
                elif pdia == "ِ":
                    out.append("ी")
                elif pdia == "َ":
                    out.append("ै")
                else:
                    out.append("े")
                prev_cons = False
            else:
                out.append("ई" if final else "ए")
                prev_cons = False
        elif ch == "ے":
            out.append("े" if prev_cons else "ए")
            prev_cons = False
        elif ch in ("ئ", "ؤ", "ء", "أ"):
            if nxt == "ے":
                out.append("ए")
                i += 2
                prev_cons = False
                continue
            if nxt in ("ی", "ي"):
                out.append("ई")
                i += 2
                prev_cons = False
                continue
            out.append("इ" if ch != "ؤ" else "ओ")
            prev_cons = False
        elif ch == "ں":
            out.append("ँ" if out and out[-1] in ("ा", "ू", "आ", "ऊ") else "ं")
        elif ch == "ھ":
            pass                            # handled with the consonant before it
        elif ch in CONS:
            j = i + 1
            while j < n and w[j] in DIAC:
                j += 1
            if j < n and w[j] == "ھ" and ch in ASP:
                out.append(ASP[ch])
                i = j + 1
                prev_cons = True
                continue
            if ch in ("ہ", "ه") and i == n - 1 and prev_cons and n > 2:
                out.append("ा")            # word-final silent he usually sounds like 'a'
                prev_cons = False
            else:
                if ch == "ن" and nxt and not at_start and (nxt in "بپ" or (nxt in CONS and nxt not in "ہھ")):
                    out.append("ं")         # n before b/p, or after a long vowel before a consonant
                    prev_cons = False
                else:
                    out.append(CONS[ch])
                    prev_cons = True
        else:
            out.append(ch)
            prev_cons = False
        i += 1
    s = "".join(out)
    # a matra at the very start has no consonant to sit on -> independent vowel
    if s and s[0] in MATRA:
        s = MATRA[s[0]] + s[1:]
    return s


NOUN_ENDS = [  # (written ending, stem ending to try, needed dev ending, replacement)
    ("یوں", "ی", "ी", "ियों"), ("یاں", "ی", "ी", "ियाँ"), ("وں", "", "", "ों"), ("وں", "ہ", "ा", "ों"),
    ("وں", "ا", "ा", "ों"), ("وں", "ی", "ी", "ियों"), ("یں", "", "", "ें"), ("ئیں", "", "ा", "ाएँ"),
    ("ئیں", "", "ू", "ूएँ"),
    ("ؤں", "", "ू", "ुओं"), ("ؤں", "", "ा", "ाओं"), ("ے", "ہ", "ा", "े"), ("ے", "ا", "ा", "े"), ("ی", "ا", "ा", "ी"),
]
VERB_ENDS = [("تیں", "तीं"), ("تا", "ता"), ("تی", "ती"), ("تے", "ते"), ("نا", "ना"), ("نی", "नी"),
             ("نے", "ने"), ("ؤں", "ऊँ"), ("ئیں", "एँ"), ("ئے", "ए"), ("ئی", "ई"), ("ؤ", "ओ"), ("یا", "या"),
             ("وں", "ूँ"), ("یں", "ें"), ("ے", "े"), ("ی", "ी"), ("ا", "ा"), ("و", "ो")]
PREFIX = [("بے", "बे"), ("بد", "बद"), ("لا", "ला"), ("نا", "ना"), ("ہم", "हम"), ("دل", "दिल")]


def _norm(w):
    w = w.replace("ي", "ی").replace("ك", "ک").replace("ى", "ی").replace("ه", "ہ").replace("ۀ", "ۂ")
    return w


def _verb(p):
    for end, rep in VERB_ENDS:                       # verb forms from roots
        if p.endswith(end) and len(p) > len(end):
            root = p[: -len(end)]
            v = ROOTS.get(root)
            if v:
                vowel_root = v[-1] in "ाोीूेआओईऊए"
                if end in ("ؤں", "ئیں", "ئے", "ئی", "ؤ", "یا") and not vowel_root:
                    continue
                if vowel_root and end == "وں":
                    rep = "ऊँ"
                if vowel_root and end == "یں":
                    rep = "एँ"
                return v + rep
    return None


def _lookup(p, depth=0):
    """Dictionary + grammar lookup for a word without diacritics. None if unknown."""
    if p in WORDS:
        return WORDS[p]
    if p.startswith("خوا") and len(p) > 3:          # silent waw: خواب = khaab
        p2 = "خا" + p[3:]
        return _lookup(p2, depth) or _word(p2)
    for end, add, need, rep in NOUN_ENDS:           # plurals / oblique / feminine
        if p.endswith(end) and len(p) > len(end):
            if end in ("وں", "یں") and p[: -len(end)] in ROOTS:
                continue                             # کروں / چلیں are verbs
            stem = p[: -len(end)] + add
            v = WORDS.get(stem)
            if v and end == "ئیں" and v[-1] in "आऊ":       # دعائیں -> दुआएँ
                return v + "एँ"
            if v and end == "ؤں" and v[-1] in "आऊ":        # دعاؤں -> दुआओं
                return v + "ओं"
            if v and v.endswith(need):
                return (v[: -len(need)] if need else v) + rep
    v = _verb(p)
    if v:
        return v
    if p in ROOTS:
        return ROOTS[p]
    if depth == 0:
        for pre, dev in PREFIX:                      # بے وفا, بد نصیب, نا ممکن ...
            if p.startswith(pre) and len(p) - len(pre) >= 2:
                r = _lookup(p[len(pre):], 1)
                if r:
                    return dev + r
    return None


def _convert_word(w, custom):
    w = _norm(w)
    plain = re.sub("[ً-ْٰٔ]", "", w).replace("ہہ", "ہ")
    izafat = w.endswith("ِ") or plain.endswith("ۂ")
    if plain.endswith("ۂ"):
        plain = plain[:-1] + "ہ"
    if plain.endswith("یٰ") or w.endswith("ىٰ"):
        pass
    for key in (w, plain):
        if key in custom:
            return custom[key]
    r = _lookup(plain)
    if r is None:
        core = w[:-1] if w.endswith("ِ") else w
        if core.endswith("ۂ"):
            core = core[:-1] + "ہ"
        if core.startswith("خوا"):
            core = "خا" + core[3:]
        if core.endswith("یٰ"):
            core = core[:-2] + "ا"
        r = _word(core)
    if izafat and not r.endswith("-ए"):
        r += "-ए"
    return r


OBJ_PRON = {"مجھے", "تجھے", "اسے", "ہمیں", "تمہیں", "انہیں", "آپ", "جسے", "کسے", "کسی"}
AFTER_HUA = {"کیا", "ہے", "تھا", "ہوں", "ہیں", "تھے", "تھی", "جاتا", "یوں", "نہیں", "کہ", "جو"}
NO_JOIN = {"से", "के", "है", "हैं", "को", "ने", "में", "मैं", "पे", "ये", "वो", "तो", "जो", "हो", "दो", "सो", "रे", "ओ"}
SENT_END = set(".!?،۔؟,;:\n") | {"]"}


def _ctx_word(p, prev, nxt, line_start):
    """Words whose sound depends on the words around them."""
    if nxt in ("گے", "گی", "گا") and p not in ("ہم", "تم"):   # future tense: کہیں گے = kahenge
        v = _verb(p)
        if v:
            return v
    if p == "میں":                                   # میں = "main" (I) or "mein" (in)
        if line_start or nxt in ("نے", "ہوں", "تھا", "تھی") or prev in ("اور", "کہ", "جب", "تو", "مگر", "لیکن", "پر", "اب", "آج", "بس"):
            return "मैं"
        return "में"
    if p == "ہوا":                                   # ہوا = "hawa" (wind) or "hua" (happened)
        if prev in OBJ_PRON or nxt in AFTER_HUA or prev in ("کیا", "پیدا", "ختم", "شروع", "معلوم", "پورا", "ایسا", "کیسا", "جدا", "فدا"):
            return "हुआ"
        return "हवा"
    if p == "کیا":                                   # کیا = "kya" or "kiya" (did)
        if nxt in ("کرتے", "کرتا", "کرتی", "کریں", "کرو", "گیا", "جاتا", "جائے", "تھا", "تھی", "تھے") and prev not in ("", "تو", "اور", "یہ", "وہ", "تم", "ہم", "میں", "آپ"):
            return "किया"
        if prev in ("نے", "یاد", "پیار", "کام", "وعدہ", "معاف", "سلام", "انتظار", "اقرار", "انکار", "ختم", "شروع", "اظہار", "بیاں") :
            return "किया"
        return "क्या"
    if p == "سونا":
        return "सोना" if nxt in ("چاندی", "جیسا") or prev in ("کا", "جیسا", "سا", "چاندی") else "सूना"
    if p == "بن":                                    # تیرے بن = "bin" (without)
        return "बिन" if prev in ("تیرے", "میرے", "تمہارے", "ہمارے", "کے", "آپ", "اس", "جس") else "बन"
    if p == "تو":                                    # تو = "tu" (you) or "to" (then)
        if nxt == "نے":
            return "तू"
        if (line_start or prev in ("اے", "او", "کہ", "جو", "اور", "ہے", "بس")) and nxt in (
                "ہی", "نے", "میری", "میرا", "میرے", "ہے", "کہاں", "جو", "بھی", "کیا", "کون", "مجھے", "سن", "آ", "جا"):
            return "तू"
        return "तो"
    if p == "بنا":
        return "बना" if nxt in ("ہے", "ہوں", "تھا", "دیا", "لیا", "کر", "دو", "ڈالا") or prev in ("بھی", "نے") else "बिना"
    return None


def urdu_to_devanagari(text, custom=None):
    """Convert every Urdu-script word, keep [verse] tags, English and punctuation."""
    custom = {_norm(k): v for k, v in (custom or {}).items()}
    words = list(ARABIC.finditer(text))
    plains = [re.sub("[ً-ْٰٔ]", "", _norm(m.group(0))).replace("ہہ", "ہ") for m in words]
    out, last = [], 0
    for i, m in enumerate(words):
        gap = text[last:m.start()]
        line_start = i == 0 or any(c in SENT_END for c in gap)
        w = m.group(0)
        prev = plains[i - 1] if i > 0 and not line_start else ""
        nxt = plains[i + 1] if i + 1 < len(words) and not any(
            c in SENT_END for c in text[m.end():words[i + 1].start()]) else ""
        r = None
        if w not in custom and plains[i] not in custom:
            r = _ctx_word(plains[i], prev, nxt, line_start)
        out.append(gap)
        out.append(r if r else _convert_word(w, custom))
        last = m.end()
    out.append(text[last:])
    res = "".join(out)
    # future tense is one word in Hindi script: करें गे -> करेंगे
    res = re.sub(r"([\u0900-\u097F]+) (ग[ेीा])(?![\u0900-\u097F])",
                 lambda m: m.group(1) + m.group(2) if m.group(1)[-1] in "ेोएँंओ" and m.group(1) not in NO_JOIN
                 else m.group(0), res)
    for a, b in PUNCT.items():
        res = res.replace(a, b)
    return res


def urdu_to_roman(text, custom=None):
    """Roman Urdu (Latin letters) - used only if the user picks it."""
    dev = urdu_to_devanagari(text, custom)
    V = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au"}
    M = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "े": "e", "ै": "ai", "ो": "o", "ौ": "au"}
    K = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ट": "t",
         "ठ": "th", "ड": "d", "ढ": "dh", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p",
         "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "w", "श": "sh",
         "स": "s", "ह": "h"}
    NUK = {"ख": "kh", "ग": "gh", "ज": "z", "फ": "f", "क": "q", "ड": "r", "ढ": "rh", "झ": "zh"}
    out, i = [], 0
    while i < len(dev):
        ch = dev[i]
        if ch in K:
            c = K[ch]
            if i + 1 < len(dev) and dev[i + 1] == "़":
                c = NUK.get(ch, c)
                i += 1
            nx = dev[i + 1] if i + 1 < len(dev) else ""
            if nx in M:
                out.append(c + M[nx])
                i += 2
                continue
            if nx == "्":
                out.append(c)
                i += 2
                continue
            end = not nx or not ("\u0900" <= nx <= "\u097F")
            out.append(c if end else c + "a")
        elif ch in V:
            out.append(V[ch])
        elif ch in "ंँ":
            out.append("n")
        else:
            out.append(ch)
        i += 1
    return "".join(out)

# ===========================================================================
#                                USER INTERFACE
# ===========================================================================
import json as _json
import shutil as _shutil
import re as _re

APP_VERSION = "2.1"
SETTINGS_FILE = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "AwaazStudio", "settings.json")

C = {  # colour palette
    "bg": "#0b1120", "side": "#0a0f1c", "card": "#111a2e", "card2": "#16213a", "input": "#0b1324",
    "line": "#22304d", "text": "#e6eaf2", "muted": "#8b98b3", "accent": "#6366f1", "accent2": "#4f46e5",
    "green": "#22c55e", "red": "#ef4444", "amber": "#f59e0b", "sel": "#1e2a47",
}
FONT = "Segoe UI"


OLD_NAMES = {"Normal Aadmi (Man)": "Normal Man", "Normal Aurat (Woman)": "Normal Woman", "Larka (Boy)": "Boy",
             "Larki (Girl)": "Girl", "Bacha (Baby / Child)": "Child", "Boorha Aadmi (Old Man)": "Old Man",
             "Boorhi Aurat (Old Woman)": "Old Woman", "Dabang Narrator (Powerful)": "Powerful Narrator",
             "Josheeli Aurat (Strong Woman)": "Strong Woman", "Custom (khud sliders set karein)": "Custom (use sliders)"}
OLD_PREFIX = (("awaaz_gaana_", "song_"), ("awaaz_kahani_", "story_"), ("awaaz_clone_", "clone_"), ("awaaz_2", "audio_2"))


def migrate_outputs(settings):
    """One-time: English file names for older outputs + new character names in saved settings."""
    if settings.get("migrated_v2"):
        return
    moved = {}
    try:
        for f in os.listdir(OUTPUT_DIR):
            for a, b in OLD_PREFIX:
                if f.startswith(a) and f.lower().endswith((".mp3", ".wav", ".srt")):
                    new = b + f[len(a):]
                    try:
                        os.rename(os.path.join(OUTPUT_DIR, f), os.path.join(OUTPUT_DIR, new))
                        moved[os.path.join(OUTPUT_DIR, f)] = os.path.join(OUTPUT_DIR, new)
                    except Exception:
                        pass
                    break
        old_db, new_db = os.path.join(OUTPUT_DIR, "gaane.json"), os.path.join(OUTPUT_DIR, "songs.json")
        if os.path.exists(old_db) and not os.path.exists(new_db):
            os.rename(old_db, new_db)
        if os.path.exists(new_db):
            with open(new_db, encoding="utf-8") as fh:
                db = _json.load(fh)
            for d in db:
                d["file"] = moved.get(d.get("file"), d.get("file"))
            with open(new_db, "w", encoding="utf-8") as fh:
                _json.dump(db, fh, ensure_ascii=False, indent=1)
    except Exception:
        pass
    if settings.get("char") in OLD_NAMES:
        settings["char"] = OLD_NAMES[settings["char"]]
    for c in settings.get("cast", {}).values():
        if c.get("preset") in OLD_NAMES:
            c["preset"] = OLD_NAMES[c["preset"]]
    settings["migrated_v2"] = True
    save_settings(settings)


def fmt_time(sec):
    sec = max(0, int(sec))
    return f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            return _json.load(f)
    except Exception:
        return {}


def save_settings(d):
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            _json.dump(d, f, ensure_ascii=False, indent=1)
    except Exception:
        pass



FEMALE_NAMES = {"fatima", "ayesha", "aisha", "zainab", "sara", "sarah", "maryam", "amna", "hina", "sadaf", "sana",
                "zara", "noor", "khadija", "rabia", "iqra", "mehwish", "nadia", "saima", "farah", "sobia", "asma",
                "ammi", "maa", "amma", "nani", "dadi", "khala", "phuppo", "baji", "apa", "behan", "larki", "rani",
                "فاطمہ", "عائشہ", "زینب", "سارہ", "مریم", "آمنہ", "حنا", "صدف", "ثنا", "نور", "خدیجہ", "امی", "ماں",
                "نانی", "دادی", "خالہ", "باجی", "آپا", "بہن", "رانی"}
NARRATOR_WORDS = {"narrator", "kahani", "kahanigo", "راوی", "کہانی"}
SPEAKER_RE = _re.compile(r"^\s*[\[\(]?\s*([^\s:：\[\]\(\)،,.۔]{1,20}(?:\s[^\s:：\[\]\(\)،,.۔]{1,20})?)\s*[\]\)]?\s*[:：]\s*(.*)$")
EXAMPLE_STORY = """Narrator: ایک دن علی، احمد اور فاطمہ پارک میں ملے۔
Ali: السلام علیکم! آج موسم کتنا اچھا ہے۔
Ahmad: وعلیکم السلام علی بھائی! چلو کرکٹ کھیلتے ہیں۔
Fatima: میں بھی کھیلوں گی، لیکن پہلے آئس کریم!
Narrator: اور سب ہنستے ہوئے آئس کریم والے کی طرف چل پڑے۔"""


def guess_female(name):
    n = name.strip().lower()
    return n in FEMALE_NAMES or (n.endswith(("a", "ah", "ہ")) and n not in {"ahmad", "raza", "mustafa", "musa",
                                                                           "hamza", "taha", "yahya"})


def parse_story(text):
    """'Ali: ...' lines -> [(speaker or None, text)], merging lines of the same speaker."""
    segs = []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = SPEAKER_RE.match(line)
        if m and m.group(2).strip():
            spk, body = m.group(1).strip(), m.group(2).strip()
        else:
            spk, body = None, line.strip()
        if spk and spk.lower() in NARRATOR_WORDS:
            spk = None
        if segs and segs[-1][0] == spk and spk is not None:
            segs[-1] = (spk, segs[-1][1] + " " + body)
        else:
            segs.append((spk, body))
    return segs


def tts_items(items, folder, job, on_progress, workers=3):
    """items: [(text, voice, rate, pitch, volume)] -> mp3 paths (parallel)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    paths = [os.path.join(folder, f"seg_{i:03d}.mp3") for i in range(1, len(items) + 1)]
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(tts_save, t, v, p, r, pi, vo, None, job) for (t, v, r, pi, vo), p in zip(items, paths)]
        for f in as_completed(futs):
            f.result()
            done += 1
            on_progress(done, len(items))
    return paths



URDU_ACCENT_TAGS = "Urdu vocals, Pakistani singer, native Urdu pronunciation, clear Hindustani diction"
PRON_MODES = ["Urdu → Hindi letters (best)", "Urdu → Roman Urdu", "As written (no change)"]
SONG_LANGS = [("Urdu", "ur"), ("Hindi", "hi"), ("Punjabi", "pa"), ("English", "en"), ("Arabic", "ar"),
              ("Persian", "fa"), ("Bengali", "bn"), ("Turkish", "tr"), ("Auto detect", "unknown")]
SONG_STYLES = {
    "Sad Ghazal": "slow emotional ghazal, harmonium, tabla, soft strings, male vocals, deep and soulful",
    "Qawwali": "sufi qawwali, harmonium, tabla, dholak, hand claps, powerful group chorus, rising energy",
    "Pakistani Pop": "modern pakistani pop, acoustic guitar, light drums, catchy melody, warm male vocals",
    "Romantic": "romantic bollywood style ballad, piano, strings, soft female vocals, dreamy",
    "Lullaby (Kids)": "gentle lullaby for children, music box, soft piano, calm female vocals",
    "Kids Cartoon": "happy kids song, ukulele, glockenspiel, bouncy rhythm, cheerful children's choir",
    "Rap / Hip-hop": "desi hip hop, heavy 808 bass, trap drums, confident male rap vocals",
    "Bhangra": "punjabi bhangra, dhol, tumbi, energetic beat, festive male vocals",
    "Lo-fi": "lofi chill beat, soft piano, vinyl crackle, relaxed mood",
}
STYLE_TAGS = {
    "Genre": ["ghazal", "qawwali", "sufi", "pop", "rock", "hip hop", "lofi", "bhangra", "folk", "ballad", "edm", "nursery rhyme"],
    "Instruments": ["harmonium", "tabla", "sitar", "flute", "rabab", "dhol", "piano", "acoustic guitar", "strings", "808 bass", "ukulele"],
    "Mood": ["sad", "romantic", "happy", "energetic", "calm", "spiritual", "dreamy", "dark", "cheerful", "nostalgic"],
    "Vocals": ["male vocals", "female vocals", "duet", "children's choir", "deep voice", "soft voice", "powerful vocals", "group chorus", "Pakistani accent", "clear Urdu diction"],
    "Tempo": ["slow tempo", "mid tempo", "fast tempo", "70 bpm", "100 bpm", "128 bpm"],
}
EXAMPLE_SONG = """[verse]
راتوں کی خاموشی میں تیرا خیال آتا ہے
دل کے ہر کونے میں تیرا نام گاتا ہے

[chorus]
چلو ساتھ چلیں ہم، ان راہوں میں
خوابوں کے سائے، تیری باہوں میں

[verse]
چاند بھی رکا ہے سننے کو یہ صدا
ہر سانس کہتی ہے بس تیرا پتہ"""

class AwaazStudio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME}  •  Professional Text to Speech")
        self.configure(bg=C["bg"])
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = max(1000, min(1500, int(sw * 0.62))), min(900, int(sh * 0.88))
        self.geometry(f"{w}x{h}+8+8")
        self.minsize(980, 620)
        self.player = Player()
        self.base_python = python_console_exe()
        self.settings = load_settings()
        migrate_outputs(self.settings)
        self.voices = {k: list(v) for k, v in BUILTIN_VOICES.items()}
        self.offline_voices = []
        self.last_file = None
        self.busy = False
        self.job = None
        self.job_t0 = 0
        self.job_frac = None
        self.job_eta = None
        self.scales = {}
        self.pages = {}
        self._qrec = None
        self._style()
        self._build()
        self._restore_settings()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(400, lambda: threading.Thread(target=self._startup, daemon=True).start())
        self.after(500, self._tick)

    # ================================================================ style
    def _style(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except Exception:
            pass
        s.configure(".", background=C["bg"], foreground=C["text"], font=(FONT, 10), borderwidth=0)
        for name, bg in (("TFrame", C["bg"]), ("Side.TFrame", C["side"]), ("Card.TFrame", C["card"]),
                         ("Card2.TFrame", C["card2"])):
            s.configure(name, background=bg)
        s.configure("TLabel", background=C["bg"], foreground=C["text"])
        s.configure("Side.TLabel", background=C["side"], foreground=C["text"])
        s.configure("SideMuted.TLabel", background=C["side"], foreground=C["muted"], font=(FONT, 9))
        s.configure("Card.TLabel", background=C["card"], foreground=C["text"])
        s.configure("Muted.TLabel", background=C["card"], foreground=C["muted"], font=(FONT, 9))
        s.configure("Card2.TLabel", background=C["card2"], foreground=C["text"])
        s.configure("Card2Muted.TLabel", background=C["card2"], foreground=C["muted"], font=(FONT, 9))
        s.configure("H1.TLabel", background=C["bg"], foreground="#ffffff", font=(FONT, 18, "bold"))
        s.configure("Sub.TLabel", background=C["bg"], foreground=C["muted"], font=(FONT, 10))
        s.configure("CardTitle.TLabel", background=C["card"], foreground="#ffffff", font=(FONT, 11, "bold"))
        s.configure("Field.TLabel", background=C["card"], foreground=C["muted"], font=(FONT, 9, "bold"))
        s.configure("Timer.TLabel", background=C["card"], foreground="#ffffff", font=("Consolas", 15, "bold"))
        s.configure("Logo.TLabel", background=C["side"], foreground="#ffffff", font=(FONT, 13, "bold"))

        # buttons
        def btn(name, bg, hover, fg="#ffffff", font=(FONT, 10), pad=(12, 7)):
            s.configure(name, background=bg, foreground=fg, font=font, padding=pad, borderwidth=0,
                        focuscolor=bg, relief="flat")
            s.map(name, background=[("disabled", "#1c2540"), ("pressed", hover), ("active", hover)],
                  foreground=[("disabled", "#55617d")])
        btn("TButton", C["card2"], "#22304f")
        btn("Tool.TButton", C["card2"], "#22304f", font=(FONT, 9), pad=(10, 5))
        btn("Accent.TButton", C["accent"], C["accent2"], font=(FONT, 12, "bold"), pad=(18, 11))
        btn("Danger.TButton", "#3a1720", C["red"], fg="#fecaca", font=(FONT, 10, "bold"), pad=(14, 11))
        btn("Green.TButton", "#14532d", C["green"], font=(FONT, 10, "bold"))
        btn("Rec.TButton", "#7f1d1d", C["red"], font=(FONT, 11, "bold"), pad=(16, 10))
        btn("Nav.TButton", C["side"], "#151f36", fg=C["muted"], font=(FONT, 11), pad=(18, 11))
        s.configure("Nav.TButton", anchor="w")
        btn("NavOn.TButton", "#1b2547", "#1b2547", fg="#ffffff", font=(FONT, 11, "bold"), pad=(18, 11))
        s.configure("NavOn.TButton", anchor="w")

        s.configure("TCheckbutton", background=C["card"], foreground=C["text"], indicatorbackground=C["input"],
                    indicatorforeground=C["accent"])
        s.map("TCheckbutton", background=[("active", C["card"])],
              indicatorbackground=[("selected", C["accent"])], indicatorforeground=[("selected", "#ffffff")])
        s.configure("TCombobox", fieldbackground=C["input"], background=C["card2"], foreground=C["text"],
                    arrowcolor=C["text"], bordercolor=C["line"], lightcolor=C["line"], darkcolor=C["line"],
                    padding=5)
        s.map("TCombobox", fieldbackground=[("readonly", C["input"])], foreground=[("readonly", C["text"])],
              selectbackground=[("readonly", C["input"])], selectforeground=[("readonly", C["text"])])
        s.configure("TEntry", fieldbackground=C["input"], foreground=C["text"], insertcolor=C["text"],
                    bordercolor=C["line"], lightcolor=C["line"], darkcolor=C["line"], padding=6)
        self.option_add("*TCombobox*Listbox.background", C["input"])
        self.option_add("*TCombobox*Listbox.foreground", C["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", C["accent"])
        self.option_add("*TCombobox*Listbox.font", (FONT, 10))
        s.configure("Horizontal.TScale", background=C["card"], troughcolor=C["input"], sliderlength=16)
        s.configure("Job.Horizontal.TProgressbar", background=C["accent"], troughcolor=C["input"],
                    bordercolor=C["input"], lightcolor=C["accent"], darkcolor=C["accent"], thickness=10)
        s.configure("Treeview", background=C["input"], fieldbackground=C["input"], foreground=C["text"],
                    rowheight=30, borderwidth=0, font=(FONT, 10))
        s.map("Treeview", background=[("selected", C["accent"])])
        s.configure("Treeview.Heading", background=C["card2"], foreground=C["muted"], font=(FONT, 9, "bold"),
                    relief="flat", padding=6)
        s.configure("Vertical.TScrollbar", background=C["card2"], troughcolor=C["input"], arrowcolor=C["muted"],
                    bordercolor=C["input"])

    # ================================================================ layout
    def _build(self):
        side = ttk.Frame(self, style="Side.TFrame", width=240)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ttk.Label(side, text="🎙  Awaaz Studio", style="Logo.TLabel").pack(anchor="w", padx=18, pady=(20, 0))
        ttk.Label(side, text=f"Version {APP_VERSION}  •  Free", style="SideMuted.TLabel").pack(anchor="w", padx=20, pady=(0, 18))
        self.nav = {}
        for key, label in (("studio", "🎧   Studio"), ("voice", "🎤   My Voice"), ("story", "🎭   Story (Cast)"),
                           ("song", "🎵   Song Studio"),
                           ("history", "🗂   History"),
                           ("settings", "⚙   Settings"), ("help", "❔   Help")):
            b = ttk.Button(side, text=label, style="Nav.TButton", command=lambda k=key: self.show(k))
            b.pack(fill="x", padx=10, pady=2)
            self.nav[key] = b
        stat = ttk.Frame(side, style="Side.TFrame")
        stat.pack(side="bottom", fill="x", padx=18, pady=16)
        self.dot_online = ttk.Label(stat, text="●  Online voices: checking...", style="SideMuted.TLabel")
        self.dot_online.pack(anchor="w")
        self.dot_engine = ttk.Label(stat, text="●  Clone engine: checking...", style="SideMuted.TLabel")
        self.dot_engine.pack(anchor="w", pady=(3, 0))
        self.dot_clock = ttk.Label(stat, text="", style="SideMuted.TLabel")
        self.dot_clock.pack(anchor="w", pady=(10, 0))

        self.content = ttk.Frame(self)
        self.content.pack(side="left", fill="both", expand=True)
        self._build_jobbar()
        self.stack = ttk.Frame(self.content)
        self.stack.pack(fill="both", expand=True)
        self.stack.rowconfigure(0, weight=1)
        self.stack.columnconfigure(0, weight=1)
        for key, fn in (("studio", self._page_studio), ("voice", self._page_voice), ("story", self._page_story),
                        ("song", self._page_song),
                        ("history", self._page_history),
                        ("settings", self._page_settings), ("help", self._page_help)):
            f = ttk.Frame(self.stack)
            f.grid(row=0, column=0, sticky="nsew")
            fn(f)
            self.pages[key] = f
        self.show("studio")

    def show(self, key):
        self.current_page = key
        self.pages[key].tkraise()
        try:
            self.gen_btn.config(text="🎵   Create Song" if key == "song" else "▶   Generate Audio")
        except Exception:
            pass
        for k, b in self.nav.items():
            b.configure(style="NavOn.TButton" if k == key else "Nav.TButton")
        if key == "history":
            self.refresh_history()
        if key == "voice":
            self.refresh_voice_page()
        if key == "story":
            self.refresh_cast()
        if key == "song":
            self.refresh_song_engine()

    def _header(self, parent, title, sub):
        h = ttk.Frame(parent)
        h.pack(fill="x", padx=22, pady=(12, 6))
        ttk.Label(h, text=title, style="H1.TLabel").pack(side="left")
        ttk.Label(h, text="   " + sub, style="Sub.TLabel").pack(side="left", pady=(7, 0))
        return h

    def _card(self, parent, title=None, **pack):
        f = ttk.Frame(parent, style="Card.TFrame", padding=14)
        if pack:
            f.pack(**pack)
        if title:
            ttk.Label(f, text=title, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 8))
        return f

    # ---------------------------------------------------------------- job bar (bottom, all pages)
    def _build_jobbar(self):
        bar = ttk.Frame(self.content, style="Card.TFrame", padding=(16, 10))
        bar.pack(side="bottom", fill="x", padx=16, pady=(6, 14))
        # row 1: live timer + progress
        top = ttk.Frame(bar, style="Card.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="⏱", style="Card.TLabel", font=(FONT, 13)).pack(side="left")
        self.timer_lbl = ttk.Label(top, text="00:00", style="Timer.TLabel")
        self.timer_lbl.pack(side="left", padx=(4, 0))
        self.eta_lbl = ttk.Label(top, text="  elapsed", style="Muted.TLabel")
        self.eta_lbl.pack(side="left", pady=(5, 0))
        self.pct_lbl = ttk.Label(top, text="", style="CardTitle.TLabel")
        self.pct_lbl.pack(side="right")
        self.progress = ttk.Progressbar(bar, style="Job.Horizontal.TProgressbar", mode="determinate", maximum=1000)
        self.progress.pack(fill="x", pady=(6, 2))
        self.status_lbl = ttk.Label(bar, text="Ready", style="Muted.TLabel")
        self.status_lbl.pack(anchor="w", pady=(0, 8))
        # row 2: buttons
        btns = ttk.Frame(bar, style="Card.TFrame")
        btns.pack(fill="x")
        self.gen_btn = ttk.Button(btns, text="▶   Generate Audio", style="Accent.TButton", command=self.generate)
        self.gen_btn.pack(side="left")
        self.cancel_btn = ttk.Button(btns, text="✕  Cancel", style="Danger.TButton", command=self.cancel_job,
                                     state="disabled")
        self.cancel_btn.pack(side="left", padx=(8, 14))
        for txt, cmd in (("▶ Play", self.replay), ("■ Stop", self.stop), ("💾 Save As", self.save_as),
                         ("📂 Folder", self.open_folder)):
            ttk.Button(btns, text=txt, command=cmd).pack(side="left", padx=3)

    # ---------------------------------------------------------------- STUDIO page
    def _page_studio(self, p):
        h = self._header(p, "Studio", "Write a script  →  pick a voice  →  Generate")
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 4))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=0, minsize=330)
        body.rowconfigure(0, weight=1)

        # ---- script card
        sc = ttk.Frame(body, style="Card.TFrame", padding=14)
        sc.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tb = ttk.Frame(sc, style="Card.TFrame")
        tb.pack(fill="x")
        ttk.Label(tb, text="📝  Script", style="CardTitle.TLabel").pack(side="left")
        for txt, cmd in (("🗑", lambda: self.text.delete("1.0", "end")),
                         ("↷", lambda: self._safe(self.text.edit_redo)),
                         ("↶", lambda: self._safe(self.text.edit_undo)),
                         ("📋 Paste", self._paste), ("📂 Open", self._open_txt)):
            ttk.Button(tb, text=txt, style="Tool.TButton", command=cmd).pack(side="right", padx=2)

        foot = ttk.Frame(sc, style="Card.TFrame")
        foot.pack(side="bottom", fill="x", pady=(8, 0))
        self.count_lbl = ttk.Label(foot, text="", style="Muted.TLabel")
        self.count_lbl.pack(side="right")
        self.rtl_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(foot, text="Right-to-left (Urdu)", variable=self.rtl_var, command=self._apply_rtl).pack(side="left")
        self.clone_hint = ttk.Label(foot, text="", style="Muted.TLabel")
        self.clone_hint.pack(side="left", padx=10)

        wrap = tk.Frame(sc, bg=C["line"], bd=0)
        wrap.pack(fill="both", expand=True, pady=(10, 0))
        self.text = tk.Text(wrap, wrap="word", undo=True, bg=C["input"], fg="#f8fafc", insertbackground="#f8fafc",
                            relief="flat", font=(FONT, 14), padx=16, pady=12, spacing1=5, spacing3=5,
                            selectbackground=C["accent"], bd=0, highlightthickness=0)
        ys = ttk.Scrollbar(wrap, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True, padx=1, pady=1)
        self.text.tag_configure("rtl", justify="right")
        self.text.bind("<<Modified>>", self._on_text_change)

        # ---- settings card (scrollable column)
        rc = ttk.Frame(body, style="Card.TFrame", padding=(14, 12))
        rc.grid(row=0, column=1, sticky="nsew")
        ttk.Label(rc, text="🔊  Voice Settings", style="CardTitle.TLabel").pack(anchor="w")

        def field(t):
            ttk.Label(rc, text=t.upper(), style="Field.TLabel").pack(anchor="w", pady=(6, 2))

        field("Language")
        self.lang_cb = ttk.Combobox(rc, state="readonly", height=25)
        self.lang_cb.pack(fill="x")
        self.lang_cb.bind("<<ComboboxSelected>>", lambda e: self._fill_voices())
        field("Voice")
        self.voice_cb = ttk.Combobox(rc, state="readonly", height=20)
        self.voice_cb.pack(fill="x")
        field("Character")
        self.char_cb = ttk.Combobox(rc, state="readonly", height=12, values=list(CHARACTERS))
        self.char_cb.current(1)
        self.char_cb.pack(fill="x")
        self.char_cb.bind("<<ComboboxSelected>>", lambda e: self._apply_character())
        self.rate = self._slider(rc, "Speed", -50, 100, 0, "%")
        self.pitch = self._slider(rc, "Pitch", -100, 100, 0, "Hz")
        self.volume = self._slider(rc, "Volume", -50, 100, 20, "%")
        opts = ttk.Frame(rc, style="Card.TFrame")
        opts.pack(fill="x", pady=(6, 0))
        self.power_var = tk.BooleanVar(value=True)
        self.srt_var = tk.BooleanVar(value=False)
        self.offline_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(opts, text="💪 Power Boost", variable=self.power_var).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(opts, text="Subtitles (.srt)", variable=self.srt_var).grid(row=0, column=1, sticky="w", padx=8)
        ttk.Checkbutton(opts, text="Offline (Windows voices)", variable=self.offline_var,
                        command=self._toggle_offline).grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))

        # clone box
        cb = ttk.Frame(rc, style="Card2.TFrame", padding=8)
        cb.pack(fill="x", pady=(8, 0))
        self.clone_var = tk.BooleanVar(value=False)
        s = ttk.Style(self)
        s.configure("C2.TCheckbutton", background=C["card2"], foreground=C["text"], font=(FONT, 10, "bold"),
                    indicatorbackground=C["input"])
        s.map("C2.TCheckbutton", background=[("active", C["card2"])], indicatorbackground=[("selected", C["accent"])])
        self.story_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(cb, text="🎭  Story mode (voice by name - Cast)", variable=self.story_var,
                        style="C2.TCheckbutton", command=self._story_toggled).pack(anchor="w", pady=(0, 4))
        ttk.Checkbutton(cb, text="🎤  Speak in my voice (Clone)", variable=self.clone_var, style="C2.TCheckbutton",
                        command=self._update_hint).pack(anchor="w")
        row = ttk.Frame(cb, style="Card2.TFrame")
        row.pack(fill="x", pady=(6, 0))
        self.clone_cb = ttk.Combobox(row, state="readonly", width=14)
        self.clone_cb.pack(side="left", fill="x", expand=True)
        self.clone_cb.bind("<<ComboboxSelected>>", lambda e: self._update_hint())
        ttk.Button(row, text="▶", width=3, style="Tool.TButton", command=self.play_clone_voice).pack(side="left", padx=3)
        ttk.Button(row, text="🔴 Record", style="Tool.TButton", command=lambda: self.show("voice")).pack(side="left")
        self.fast_var = tk.BooleanVar(value=True)
        s.configure("C2s.TCheckbutton", background=C["card2"], foreground=C["muted"], indicatorbackground=C["input"])
        s.map("C2s.TCheckbutton", background=[("active", C["card2"])], indicatorbackground=[("selected", C["accent"])])
        ttk.Checkbutton(cb, text="⚡ Fast mode (2x faster, slightly lower quality)", variable=self.fast_var,
                        style="C2s.TCheckbutton", command=self._update_hint).pack(anchor="w", pady=(6, 0))

    def _slider(self, parent, name, lo, hi, val, unit):
        frm = ttk.Frame(parent, style="Card.TFrame")
        frm.pack(fill="x", pady=(4, 0))
        var = tk.IntVar(value=val)
        top = ttk.Frame(frm, style="Card.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text=name.upper(), style="Field.TLabel").pack(side="left")
        lbl = ttk.Label(top, text=f"{val:+d}{unit}", style="Card.TLabel", font=(FONT, 9, "bold"))
        lbl.pack(side="right")

        def changed(v):
            var.set(int(float(v)))
            lbl.config(text=f"{int(float(v)):+d}{unit}")
        sc = ttk.Scale(frm, from_=lo, to=hi, orient="horizontal", command=changed)
        sc.set(val)
        sc.pack(fill="x")
        sc.bind("<Double-Button-1>", lambda e: sc.set(0))
        self.scales[name] = sc
        return var

    # ---------------------------------------------------------------- MERI AWAAZ page
    def _page_voice(self, p):
        self._header(p, "My Voice", "Record your voice - then any script can be spoken in it")
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=16)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)
        left = ttk.Frame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        # step 1 engine
        e = self._card(left, "①  Voice Engine", fill="x")
        row = ttk.Frame(e, style="Card.TFrame")
        row.pack(fill="x")
        self.engine_lbl = ttk.Label(row, text="", style="Card.TLabel")
        self.engine_lbl.pack(side="left")
        self.setup_btn = ttk.Button(row, text="⬇ Install (one time, ~2-3 GB)", command=self.setup_engine)
        self.setup_btn.pack(side="right")

        # step 2 record
        r = self._card(left, "②  Record a voice", fill="x", pady=(12, 0))
        ttk.Label(r, text="Read these lines calmly in your normal voice (10-20 seconds). "
                          "Quiet room, mic about 6 inches from your mouth.", style="Muted.TLabel",
                  wraplength=560, justify="left").pack(anchor="w")
        t = tk.Text(r, height=4, wrap="word", bg=C["input"], fg="#f8fafc", relief="flat", font=(FONT, 13),
                    padx=12, pady=8, bd=0, highlightthickness=0)
        t.insert("1.0", vc.SAMPLE_SCRIPT if vc else "")
        t.tag_configure("r", justify="right")
        t.tag_add("r", "1.0", "end")
        t.configure(state="disabled")
        t.pack(fill="x", pady=8)
        rr = ttk.Frame(r, style="Card.TFrame")
        rr.pack(fill="x")
        self.rec_btn = ttk.Button(rr, text="🔴  Start Recording", style="Rec.TButton", command=self.toggle_record)
        self.rec_btn.pack(side="left")
        self.rec_time = ttk.Label(rr, text="00:00", style="Timer.TLabel")
        self.rec_time.pack(side="left", padx=14)
        ttk.Button(rr, text="▶ Listen", command=self.play_new_rec).pack(side="left", padx=3)
        ttk.Button(rr, text="🔄 Redo", command=self.redo_record).pack(side="left", padx=3)
        ttk.Button(rr, text="✕ Discard", command=self.discard_record).pack(side="left", padx=3)
        ttk.Button(rr, text="📁 From file", command=self.import_voice_file).pack(side="left", padx=3)
        self.replace_lbl = ttk.Label(r, text="", style="Card.TLabel", foreground=C["amber"])
        self.replace_lbl.pack(anchor="w", pady=(6, 0))
        self.rec_report = ttk.Label(r, text="", style="Muted.TLabel", wraplength=560, justify="left")
        self.rec_report.pack(anchor="w", pady=(8, 0))
        sv = ttk.Frame(r, style="Card.TFrame")
        sv.pack(fill="x", pady=(8, 0))
        self.consent_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(sv, text="This is my own voice / I have this person's permission",
                        variable=self.consent_var).pack(side="left")
        ttk.Button(sv, text="💾 Save with name", style="Green.TButton", command=self.save_new_voice).pack(side="right")

        # log
        lg = self._card(left, "Engine log", fill="both", expand=True, pady=(12, 0))
        self.vlog = tk.Text(lg, height=5, bg="#060a14", fg=C["muted"], relief="flat", font=("Consolas", 9),
                            bd=0, highlightthickness=0)
        self.vlog.pack(fill="both", expand=True)

        # right: saved voices
        right = self._card(body, "③  Saved Voices")
        right.grid(row=0, column=1, sticky="nsew")
        self.vlist = tk.Listbox(right, bg=C["input"], fg=C["text"], relief="flat", font=(FONT, 12),
                                selectbackground=C["accent"], activestyle="none", bd=0, highlightthickness=0)
        self.vlist.pack(fill="both", expand=True)
        b = ttk.Frame(right, style="Card.TFrame")
        b.pack(fill="x", pady=(10, 0))
        ttk.Button(b, text="▶ Listen", command=self.play_selected_voice).pack(side="left")
        ttk.Button(b, text="✔ Use", style="Green.TButton", command=self.use_selected_voice).pack(side="left", padx=4)
        ttk.Button(b, text="🔄 Replace", command=self.replace_selected_voice).pack(side="left")
        b2 = ttk.Frame(right, style="Card.TFrame")
        b2.pack(fill="x", pady=(6, 0))
        ttk.Button(b2, text="✏ Rename", command=self.rename_selected_voice).pack(side="left")
        ttk.Button(b2, text="🗑 Delete", style="Danger.TButton", command=self.delete_selected_voice).pack(side="left", padx=4)
        ttk.Label(right, text="Tip: the AI uses the first ~10 seconds of the recording - "
                              "speak clearly from the start.", style="Muted.TLabel", wraplength=300,
                  justify="left").pack(anchor="w", pady=(10, 0))

    # ---------------------------------------------------------------- HISTORY page
    def _page_history(self, p):
        h = self._header(p, "History", "All the audio you have created")
        c = self._card(p, fill="both", expand=True, padx=16)
        tb = ttk.Frame(c, style="Card.TFrame")
        tb.pack(fill="x", pady=(0, 10))
        for txt, cmd in (("▶ Play", self.hist_play), ("■ Stop", self.stop), ("📂 Show in folder", self.hist_show),
                         ("🗑 Delete", self.hist_delete), ("⟳ Refresh", self.refresh_history)):
            ttk.Button(tb, text=txt, command=cmd).pack(side="left", padx=(0, 6))
        self.hist_info = ttk.Label(tb, text="", style="Muted.TLabel")
        self.hist_info.pack(side="right")
        cols = ("type", "date", "size")
        self.tree = ttk.Treeview(c, columns=cols, show="tree headings", selectmode="browse")
        self.tree.heading("#0", text="File")
        self.tree.heading("type", text="Type")
        self.tree.heading("date", text="Date / Time")
        self.tree.heading("size", text="Size")
        self.tree.column("#0", width=330)
        self.tree.column("type", width=110, anchor="center")
        self.tree.column("date", width=170, anchor="center")
        self.tree.column("size", width=90, anchor="e")
        ys = ttk.Scrollbar(c, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.hist_play())

    # ---------------------------------------------------------------- SETTINGS page
    def _page_settings(self, p):
        self._header(p, "Settings", "")
        c = self._card(p, "General", fill="x", padx=16)
        ttk.Label(c, text="Output folder:", style="Field.TLabel").pack(anchor="w")
        r = ttk.Frame(c, style="Card.TFrame")
        r.pack(fill="x", pady=(2, 10))
        ttk.Label(r, text=OUTPUT_DIR, style="Card.TLabel").pack(side="left")
        ttk.Button(r, text="📂 Open", command=self.open_folder).pack(side="right")
        self.notify_var = tk.BooleanVar(value=True)
        self.autoplay_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(c, text="Play a sound when audio is ready (notification)",
                        variable=self.notify_var).pack(anchor="w", pady=2)
        ttk.Checkbutton(c, text="Play automatically when ready (auto play)", variable=self.autoplay_var).pack(anchor="w", pady=2)
        c2 = self._card(p, "Voice Clone", fill="x", padx=16, pady=(12, 0))
        ttk.Label(c2, text="Engine folder:  " + (vc.ENV_DIR if vc else "-"), style="Muted.TLabel").pack(anchor="w")
        ttk.Label(c2, text="Saved awaazen:  " + (vc.VOICES_DIR if vc else "-"), style="Muted.TLabel").pack(anchor="w", pady=(3, 0))
        g = "NVIDIA GPU found - fast" if (vc and vc.has_nvidia()) else "No NVIDIA GPU - runs on CPU (slow). Use Fast mode."
        ttk.Label(c2, text="Hardware:  " + g, style="Muted.TLabel").pack(anchor="w", pady=(3, 0))
        c3 = self._card(p, "Troubleshooting", fill="x", padx=16, pady=(12, 0))
        r3 = ttk.Frame(c3, style="Card.TFrame")
        r3.pack(fill="x")
        ttk.Button(r3, text="📄 Open log file", command=lambda: self._startfile(LOG_FILE)).pack(side="left")
        ttk.Button(r3, text="↺ Settings reset", command=self._reset_settings).pack(side="left", padx=6)

    # ---------------------------------------------------------------- HELP page
    def _page_help(self, p):
        self._header(p, "Help", "How to use")
        c = self._card(p, fill="both", expand=True, padx=16)
        txt = tk.Text(c, bg=C["card"], fg=C["text"], relief="flat", font=(FONT, 11), wrap="word", bd=0,
                      highlightthickness=0, padx=4, pady=4, spacing1=3, spacing3=3)
        txt.pack(fill="both", expand=True)
        txt.tag_configure("h", font=(FONT, 12, "bold"), foreground="#ffffff", spacing1=10)
        for kind, line in (
            ("h", "🎧  Normal audio"),
            ("", "1. Type a script in Studio or open a .txt file.\n2. Choose Language, Voice and Character.\n"
                 "3. Press 'Generate Audio'. It plays automatically and is saved in the 'Awaaz Studio Output' folder."),
            ("h", "🎤  In your own voice (Voice Clone)"),
            ("", "1. Install the Engine once on the 'My Voice' page.\n2. Record 10-20 seconds, tick the permission "
                 "box and save it with a name.\n3. In Studio tick '🎤 Speak in my voice' and choose the voice.\n"
                 "Note: without an NVIDIA GPU this is slow - 1 minute of audio takes ~3-6 minutes. '⚡ Fast mode' roughly halves that."),
            ("h", "🎭  Story (Cast)"),
            ("", "Start lines with a name, e.g. 'Ali: ...'. Each character keeps its own voice. Lines without a name use the Narrator."),
            ("h", "🎵  Song Studio"),
            ("", "Write lyrics and a style, then press 'Create Song'. The first song downloads the song model (~6.5 GB)."),
            ("h", "⏱  Timer"),
            ("", "The bottom bar shows elapsed time, estimated time left and %. 'Cancel' stops the job immediately."),
            ("h", "💡  Tips"),
            ("", "• Check long scripts without cloning first, then make the final clone.\n"
                 "• Subtitles (.srt) are made in normal mode - you can upload them to YouTube.\n"
                 "• Only clone your own voice or a voice you have permission to use."),
        ):
            txt.insert("end", line + "\n", kind)
        txt.configure(state="disabled")

    # ================================================================ helpers
    def _safe(self, fn):
        try:
            fn()
        except Exception:
            pass

    def _startfile(self, path):
        try:
            os.startfile(path)
        except Exception:
            pass

    def status(self, msg):
        self.after(0, lambda: self.status_lbl.config(text=msg))

    def _progress(self, frac=None, eta=None):
        self.job_frac = frac
        if eta is not None:
            self.job_eta = (eta, time.time())

    def _set_busy(self, busy):
        def f():
            self.busy = busy
            self.gen_btn.config(state="disabled" if busy else "normal")
            self.cancel_btn.config(state="normal" if busy else "disabled")
            if busy:
                self.job_t0 = time.time()
                self.job_frac = None
                self.job_eta = None
                self.progress.configure(value=0)
                self.pct_lbl.config(text="")
        self.after(0, f)

    def _tick(self):
        """Updates the live timer every half second."""
        try:
            self.dot_clock.config(text="🕒  " + time.strftime("%I:%M %p"))
        except Exception:
            pass
        try:
            if self.busy:
                el = time.time() - self.job_t0
                self.timer_lbl.config(text=fmt_time(el))
                eta_txt = "  elapsed"
                if self.job_eta:
                    left = max(0, self.job_eta[0] - (time.time() - self.job_eta[1]))
                    eta_txt = f"  elapsed  •  ⏳ ~{fmt_time(left)} left  •  done ~{time.strftime('%I:%M %p', time.localtime(time.time() + left))}"
                self.eta_lbl.config(text=eta_txt)
                if self.job_frac is None:
                    self.progress.configure(mode="indeterminate")
                    self.progress.step(8)
                    self.pct_lbl.config(text="")
                else:
                    self.progress.configure(mode="determinate", value=int(self.job_frac * 1000))
                    self.pct_lbl.config(text=f"{self.job_frac * 100:.0f}%")
        except Exception:
            pass
        self.after(500, self._tick)

    def _on_text_change(self, _=None):
        t = self.text.get("1.0", "end-1c")
        n = len(t)
        words = len(t.split())
        est = n / 13.0 * (100.0 / (100 + self.rate.get())) if n else 0
        self.count_lbl.config(text=f"{n:,} characters  •  {words:,} words  •  ~{fmt_time(est)} audio")
        self._apply_rtl()
        self.text.edit_modified(False)
        self._update_hint()

    def _update_hint(self):
        try:
            n = len(self.text.get("1.0", "end-1c"))
        except Exception:
            return
        if self.clone_var.get() and n:
            spc = self.settings.get("clone_sec_per_char_fast" if self.fast_var.get() else "clone_sec_per_char")
            spc = min(spc or 9, 0.20 if self.fast_var.get() else 0.40)
            self.clone_hint.config(text=f"🎤 Estimated clone time: ~{fmt_time(n * spc + 20)}")
        else:
            self.clone_hint.config(text="")

    def _apply_rtl(self):
        self.text.tag_remove("rtl", "1.0", "end")
        if self.rtl_var.get():
            self.text.tag_add("rtl", "1.0", "end")

    def _paste(self):
        try:
            self.text.insert("insert", self.clipboard_get())
        except Exception:
            pass

    def _open_txt(self):
        pth = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not pth:
            return
        for enc in ("utf-8-sig", "utf-16", "cp1256", "latin-1"):
            try:
                with open(pth, encoding=enc) as f:
                    data = f.read()
                break
            except Exception:
                continue
        else:
            messagebox.showerror(APP_NAME, "Could not read the file.")
            return
        self.text.delete("1.0", "end")
        self.text.insert("1.0", data)

    def open_folder(self):
        self._startfile(OUTPUT_DIR)

    # ================================================================ settings memory
    def _restore_settings(self):
        st = self.settings
        self._fill_languages()
        self.text.insert("1.0", st.get("last_text") or SAMPLE_TEXT["ur"])
        if st.get("lang") in self.lang_cb["values"]:
            self.lang_cb.set(st["lang"])
            self._fill_voices()
        if st.get("char") in CHARACTERS:
            self.char_cb.set(st["char"])
            self._apply_character()
        if st.get("voice") in self.voice_cb["values"]:
            self.voice_cb.set(st["voice"])
        for k, var in (("power", self.power_var), ("srt", self.srt_var), ("clone", self.clone_var),
                       ("story", self.story_var),
                       ("fast", self.fast_var), ("notify", self.notify_var), ("autoplay", self.autoplay_var)):
            if k in st:
                var.set(bool(st[k]))
        self.refresh_clone_voices()
        if st.get("song_last_lyrics"):
            self.lyrics.insert("1.0", st["song_last_lyrics"])
            self._lyrics_rtl()
        if st.get("song_last_style"):
            self.song_style.delete("1.0", "end")
            self.song_style.insert("1.0", st["song_last_style"])
        if st.get("clone_voice") in self.clone_cb["values"]:
            self.clone_cb.set(st["clone_voice"])
        self._update_hint()

    def _store_settings(self):
        self.settings.update(lang=self.lang_cb.get(), voice=self.voice_cb.get(), char=self.char_cb.get(),
                             power=self.power_var.get(), srt=self.srt_var.get(), clone=self.clone_var.get(),
                             story=self.story_var.get(),
                             fast=self.fast_var.get(), clone_voice=self.clone_cb.get(),
                             notify=self.notify_var.get(), autoplay=self.autoplay_var.get(),
                             last_text=self.text.get("1.0", "end-1c")[:20000])
        save_settings(self.settings)

    def _reset_settings(self):
        if messagebox.askyesno(APP_NAME, "Reset all settings to default?"):
            self.settings = {}
            save_settings({})
            messagebox.showinfo(APP_NAME, "Done. Default settings will apply next time the app opens.")

    def _on_close(self):
        if self.busy and not messagebox.askyesno(APP_NAME, "Audio is still being created. Closing will stop it. Close anyway?"):
            return
        self.cancel_job(silent=True)
        self._store_settings()
        self.player.stop()
        self.destroy()

    # ================================================================ voices (online/offline)
    def _startup(self):
        if not HAS_EDGE:
            self._set_busy(True)
            self.status("First-time setup: installing the voice engine (1-2 minutes)...")
            ok = install_edge_tts()
            self._set_busy(False)
            if not ok:
                self.status("Voice engine could not be installed - check the internet. Offline mode is on.")
                self.after(0, lambda: (self.offline_var.set(True), self._toggle_offline()))
                self.after(0, self._update_dots)
                return
        self._load_all_voices()
        self.after(0, self._update_dots)

    def _update_dots(self):
        self.dot_online.config(text="●  Online voices: " + ("ready" if HAS_EDGE else "unavailable"),
                               foreground=C["green"] if HAS_EDGE else C["red"])
        ok = bool(vc and vc.engine_ready())
        self.dot_engine.config(text="●  Clone engine: " + ("ready" if ok else "not installed"),
                               foreground=C["green"] if ok else C["amber"])

    def _load_all_voices(self):
        self.status("Loading all languages...")
        try:
            data = run_async(edge_tts.list_voices())
            merged = {k: list(v) for k, v in BUILTIN_VOICES.items()}
            known = {sn for v in merged.values() for sn, _ in v}
            for v in data:
                sn = v.get("ShortName", "")
                if not sn or sn in known:
                    continue
                lang = language_name_from_locale(v.get("Locale", ""), v.get("FriendlyName", ""))
                person = sn.split("-")[-1].replace("Neural", "")
                merged.setdefault(lang, []).append((sn, f"{v.get('Gender', '')} - {person}"))
            self.voices = merged

            def apply():
                cur_l, cur_v = self.lang_cb.get(), self.voice_cb.get()
                self._fill_languages()
                if cur_l in self.lang_cb["values"]:
                    self.lang_cb.set(cur_l)
                    self._fill_voices(keep_char=True)
                    if cur_v in self.voice_cb["values"]:
                        self.voice_cb.set(cur_v)
            self.after(0, apply)
            self.status(f"Ready  •  {len(merged)} languages, {sum(len(x) for x in merged.values())} voices")
        except Exception:
            self.status(f"Ready  •  {len(self.voices)} languages (check the internet if audio fails)")

    def _load_offline_voices(self):
        try:
            self.offline_voices = sapi_voices()
        except Exception:
            self.offline_voices = []
        if not self.offline_voices:
            messagebox.showwarning(APP_NAME, "No offline Windows voices were found.")

    def _toggle_offline(self):
        if self.offline_var.get() and not self.offline_voices:
            self._load_offline_voices()
        self._fill_languages()

    def _fill_languages(self):
        if self.offline_var.get():
            self.lang_cb["values"] = ["Windows installed voices (offline)"]
            self.lang_cb.current(0)
        else:
            langs = [l for l in PRIORITY if l in self.voices]
            langs += sorted(l for l in self.voices if l not in PRIORITY)
            cur = self.lang_cb.get()
            self.lang_cb["values"] = langs
            self.lang_cb.set(cur if cur in langs else langs[0])
        self._fill_voices()

    def _fill_voices(self, keep_char=False):
        if self.offline_var.get():
            items = [name for _, name in self.offline_voices] or ["(no voices found)"]
        else:
            items = [f"{label}   [{sn}]" for sn, label in self.voices.get(self.lang_cb.get(), [])]
        self.voice_cb["values"] = items
        if items:
            self.voice_cb.current(0)
        if not keep_char:
            self.after(10, self._apply_character)
        lang = self.lang_cb.get().lower()
        self.rtl_var.set(any(k in lang for k in ("urdu", "arabic", "pashto", "persian", "farsi", "hebrew", "sindhi")))
        self._apply_rtl()

    def _apply_character(self):
        if self.offline_var.get():
            return
        gender, rate, pitch, vol = CHARACTERS.get(self.char_cb.get(), (None,) * 4)
        if gender is None:
            return
        for i, it in enumerate(self.voice_cb["values"]):
            if it.lower().startswith(gender.lower()):
                self.voice_cb.current(i)
                break
        for name, v in (("Speed", rate), ("Pitch", pitch), ("Volume", vol)):
            self.scales[name].set(v)
        self.rate.set(rate)
        self.pitch.set(pitch)
        self.volume.set(vol)

    def _selected_voice(self):
        if self.offline_var.get():
            i = self.voice_cb.current()
            return self.offline_voices[i][0] if 0 <= i < len(self.offline_voices) else None
        v = self.voice_cb.get()
        return v[v.rfind("[") + 1:-1] if "[" in v else None

    # ================================================================ generation
    def _new_path(self, ext, prefix="audio"):
        return os.path.join(OUTPUT_DIR, f"{prefix}_{datetime.datetime.now():%Y%m%d_%H%M%S}.{ext}")

    def generate(self, save_path=None, play=None):
        if self.busy:
            return
        if getattr(self, "current_page", "") == "song":
            self.generate_song(save_path, play)
            return
        play = self.autoplay_var.get() if play is None else play
        text = self.text.get("1.0", "end-1c").strip()
        if not text:
            messagebox.showinfo(APP_NAME, "Please write a script first.")
            return
        voice = self._selected_voice()
        if not voice:
            messagebox.showinfo(APP_NAME, "Please choose a voice.")
            return
        self.stop()
        self._store_settings()
        offline = self.offline_var.get()
        if not offline and not HAS_EDGE:
            messagebox.showinfo(APP_NAME, "The voice engine is still installing, please wait.")
            return
        rate, pitch = self.rate.get(), self.pitch.get()
        vol = self.volume.get() + (30 if self.power_var.get() else 0)
        vol = min(100, vol)
        self.job = {"cancel": False, "proc": None}

        if self.story_var.get():
            if offline:
                messagebox.showinfo(APP_NAME, "Turn off Offline mode to use Story mode.")
                return
            self._start_story(text, save_path, play)
            return

        if self.clone_var.get():
            if offline:
                messagebox.showinfo(APP_NAME, "Turn off Offline mode to use Voice Clone.")
                return
            if not self._vc_ok():
                return
            if not vc.engine_ready():
                if messagebox.askyesno(APP_NAME, "Voice Clone needs the Engine installed first "
                                                 "(one time, ~2-3 GB).\n\nOpen the 'My Voice' page?"):
                    self.show("voice")
                return
            ref = vc.real_voice_file(self.clone_cb.get()) if self.clone_cb.get() else None
            if not ref:
                messagebox.showinfo(APP_NAME, "First record and save your voice on the 'My Voice' page.")
                self.show("voice")
                return
            path = save_path or self._new_path("mp3", "clone")
            args = (text, voice, path, rate, pitch, self.volume.get(), ref, play, self.fast_var.get())
            threading.Thread(target=self._work_clone, args=args, daemon=True).start()
            return
        path = save_path or self._new_path("wav" if offline else "mp3")
        target = self._work_offline if offline else self._work_online
        threading.Thread(target=target, args=(text, voice, path, rate, pitch, vol, self.srt_var.get(), play),
                         daemon=True).start()

    def cancel_job(self, silent=False):
        if not self.job:
            return
        self.job["cancel"] = True
        p = self.job.get("proc")
        if p and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass
        if not silent:
            self.status("Cancelling...")

    def _finish(self, path, play, label):
        took = time.time() - self.job_t0
        if path:
            self.last_file = path
        log(f"OK {path} in {took:.0f}s")

        def f():
            self.busy = False
            self.progress.configure(mode="determinate", value=1000)
            self.pct_lbl.config(text="100%")
            self.timer_lbl.config(text=fmt_time(took))
            self.eta_lbl.config(text=f"  done ✔   ({label})")
            self.status_lbl.config(text=f"✔ Saved: {path}" if path else f"✔ {label} complete")
            if self.notify_var.get():
                try:
                    import winsound
                    winsound.MessageBeep(winsound.MB_ICONASTERISK)
                except Exception:
                    pass
            try:
                self.attributes("-topmost", True)
                self.after(300, lambda: self.attributes("-topmost", False))
            except Exception:
                pass
            if play and path:
                self.player.play(path)
        self.after(0, f)

    def _fail(self, e, what):
        def f():
            self.busy = False
            self.progress.configure(mode="determinate", value=0)
            self.pct_lbl.config(text="")
            if isinstance(e, (JobCancelled,)) or (vc and isinstance(e, vc.Cancelled)) or (self.job and self.job.get("cancel")):
                self.status_lbl.config(text="✕ Cancelled.")
                self.eta_lbl.config(text="  (cancelled)")
                return
            self.status_lbl.config(text="✕ Error - see Settings > Open log file")
            messagebox.showerror(APP_NAME, f"{what}:\n{e}\n\nCheck the internet or try again.")
        log(f"FAIL {what}: {e}")
        self.after(0, f)

    def _work_online(self, text, voice, path, rate, pitch, volume, want_srt, play):
        self._set_busy(True)
        log(f"START voice={voice} rate={rate} pitch={pitch} volume={volume} chars={len(text)}")
        try:
            if want_srt:
                # one stream so subtitle timings stay exact
                self.status("Creating audio + subtitles...")
                self._progress(None, eta=len(text) / 120.0 + 3)

                async def job():
                    com = edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz",
                                               volume=f"{volume:+d}%")
                    sub = edge_tts.SubMaker()
                    with open(path, "wb") as f:
                        async for chunk in com.stream():
                            if self.job["cancel"]:
                                raise JobCancelled()
                            if chunk["type"] == "audio":
                                f.write(chunk["data"])
                            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                                sub.feed(chunk)
                    with open(os.path.splitext(path)[0] + ".srt", "w", encoding="utf-8") as f:
                        f.write(sub.get_srt())
                run_async(job())
            else:
                chunks = vc.split_text(text, 900) if vc else [text]
                tmp = tempfile.mkdtemp(prefix="awaaz_")
                t0 = time.time()

                def prog(d, n):
                    el = time.time() - t0
                    self._progress(d / n, eta=el / d * (n - d))
                    self.status(f"Creating audio  •  part {d}/{n}")
                self.status(f"Creating audio  •  {len(chunks)} parts (3 at a time)...")
                self._progress(0.0, eta=len(text) / 120.0 + 3)
                parts = tts_many(chunks, voice, tmp, rate, pitch, volume, self.job, prog)
                with open(path, "wb") as out:
                    for pth in parts:
                        with open(pth, "rb") as f:
                            out.write(f.read())
                _shutil.rmtree(tmp, ignore_errors=True)
            self._finish(path, play, "normal")
        except Exception as e:
            self._fail(e, "Audio could not be created")
        finally:
            self._set_busy(False)

    def _work_offline(self, text, voice, path, rate, pitch, volume, want_srt, play):
        self._set_busy(True)
        self.status("Creating offline audio...")
        try:
            sapi_save(text, voice, path, rate, volume)
            self._finish(path, play, "offline")
        except Exception as e:
            self._fail(e, "Offline audio could not be created")
        finally:
            self._set_busy(False)

    def _work_clone(self, text, voice, path, rate, pitch, volume, ref, play, fast):
        self._set_busy(True)
        steps = 5 if fast else 10
        key = "clone_sec_per_char_fast" if fast else "clone_sec_per_char"
        log(f"CLONE START ref={ref} voice={voice} chars={len(text)} steps={steps}")
        try:
            chunks = vc.split_text(text)
            n = len(chunks)
            tmp = tempfile.mkdtemp(prefix="awaaz_")
            spc = min(self.settings.get(key) or 9, 0.20 if fast else 0.40)
            total_est = len(text) * spc + 25
            # step 1 is ~10% of the work
            t0 = time.time()

            def p1(d, m):
                self._progress(0.10 * d / m, eta=total_est - (time.time() - t0))
                self.status(f"Step 1/2  •  Script audio  •  part {d}/{m}")
            self.status(f"Step 1/2  •  Script audio ({n} parts, 3 at a time)...")
            self._progress(0.0, eta=total_est)
            parts = tts_many(chunks, voice, tmp, rate, pitch, volume, self.job, p1)
            if self.job["cancel"]:
                raise JobCancelled()
            t1 = time.time()
            done_chars = [0]
            lens = [len(c) for c in chunks]

            def on_line(line):
                log("  vc: " + line)
                if line.startswith("STAGE "):
                    self.status("Step 2/2  •  " + line[6:])
                elif line.startswith("PROGRESS "):
                    i = int(line.split()[1].split("/")[0])
                    done_chars[0] = sum(lens[:i])
                    el = time.time() - t1
                    rate_c = el / max(1, done_chars[0])
                    left = rate_c * (len(text) - done_chars[0])
                    self._progress(0.10 + 0.90 * done_chars[0] / len(text), eta=left)
                    self.status(f"Step 2/2  •  Converting to your voice  •  part {i}/{n}")
            final = vc.convert(ref, parts, path, on_line, steps=steps, job=self.job)
            took = time.time() - t0
            if len(text) >= 300:  # short jobs are mostly start-up time, don't learn from them
                self.settings[key] = round((took - 20) / max(1, len(text)), 4)
                save_settings(self.settings)
            _shutil.rmtree(tmp, ignore_errors=True)
            self._finish(final, play, "clone" + (" fast" if fast else ""))
        except Exception as e:
            self._fail(e, "Voice clone failed")
        finally:
            self._set_busy(False)

    # ================================================================ playback
    def stop(self):
        self.player.stop()

    def replay(self):
        if self.last_file and os.path.exists(self.last_file):
            self.player.play(self.last_file)
        else:
            self.generate()

    def save_as(self):
        ext = "wav" if self.offline_var.get() else "mp3"
        pth = filedialog.asksaveasfilename(defaultextension=f".{ext}", initialdir=OUTPUT_DIR,
                                           filetypes=[(ext.upper(), f"*.{ext}")])
        if pth:
            self.generate(save_path=pth, play=False)

    # ================================================================ voice clone page logic
    def _vc_ok(self):
        if not vc:
            messagebox.showerror(APP_NAME, "Voice Clone failed to load:\n\n" + (VC_ERROR or "")[-600:])
            return False
        return True

    def vwrite(self, line):
        def f():
            self.vlog.insert("end", line + "\n")
            self.vlog.see("end")
        self.after(0, f)

    def refresh_clone_voices(self):
        names = vc.list_voices() if vc else []
        cur = self.clone_cb.get()
        self.clone_cb["values"] = names
        self.clone_cb.set(cur if cur in names else (names[0] if names else ""))

    def refresh_voice_page(self):
        ok = bool(vc and vc.engine_ready())
        self.engine_lbl.config(text=("✔  Engine ready" if ok else "✖  Engine not installed"),
                               foreground=C["green"] if ok else C["amber"])
        self.setup_btn.config(text="↻ Reinstall" if ok else "⬇ Install (one time, ~2-3 GB)")
        self.vlist.delete(0, "end")
        for v in (vc.list_voices() if vc else []):
            self.vlist.insert("end", "  🎙  " + v)
        self.refresh_clone_voices()
        self._update_dots()

    def setup_engine(self):
        if not self._vc_ok():
            return
        if not messagebox.askyesno(APP_NAME, "The Voice Engine will be installed:\n• PyTorch (~250 MB)\n• Chatterbox (~600 MB)\n"
                                             "• Voice model (~1 GB, on first conversion)\n\nStart?"):
            return
        self.setup_btn.config(state="disabled")
        self.vwrite("Setup started... 10-30 minutes depending on internet speed.")

        def job():
            try:
                vc.setup_engine(self.base_python, self.vwrite)
                self.vwrite("✔ Setup complete!")
            except Exception as e:
                self.vwrite("✖ ERROR: %s" % e)
            finally:
                self.after(0, lambda: (self.setup_btn.config(state="normal"), self.refresh_voice_page()))
        threading.Thread(target=job, daemon=True).start()

    def _rec_paths(self):
        return (os.path.join(vc.VOICES_DIR, "_raw.wav"), os.path.join(vc.VOICES_DIR, "_recording.wav"))

    def toggle_record(self):
        if not self._vc_ok():
            return
        raw, fixed = self._rec_paths()
        if self._qrec is None:
            try:
                self.player.stop()
                self._qrec = vc.Recorder()
                self._qrec.start()
            except Exception as e:
                self._qrec = None
                messagebox.showerror(APP_NAME, f"Could not record from the mic:\n{e}\n\nAllow it in Windows Settings > Privacy > Microphone.")
                return
            self._rec_t0 = time.time()
            self.rec_btn.config(text="■  Stop Recording")
            self.rec_report.config(text="Recording... press 'Stop Recording' when done.", foreground=C["muted"])
            self._rec_tick()
            return
        try:
            self._qrec.stop(raw)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"Could not save the recording:\n{e}")
            return
        finally:
            self._qrec = None
            self.rec_btn.config(text="🔴  Start Recording")
        self._analyse(raw, fixed)

    def _rec_tick(self):
        if self._qrec is not None:
            el = time.time() - self._rec_t0
            self.rec_time.config(text=fmt_time(el), foreground=C["red"] if int(el * 2) % 2 else "#ffffff")
            self.after(500, self._rec_tick)
        else:
            self.rec_time.config(foreground="#ffffff")

    def _analyse(self, raw, fixed):
        try:
            secs, problems = vc.check_and_fix_recording(raw, fixed)
        except Exception as e:
            _shutil.copy(raw, fixed)
            secs, problems = 0, [f"Could not check ({e})"]
        self._new_rec = fixed
        if secs == 0 and problems:
            self.rec_report.config(text="✖ " + " ".join(problems), foreground=C["red"])
            self._new_rec = None
            return
        good = not problems
        self.rec_report.config(text=(f"✔ {secs:.0f}s  •  good recording. Press '▶ Listen', then save."
                                     if good else f"⚠ {secs:.0f} seconds  •  " + "  ".join(problems)),
                               foreground=C["green"] if good else C["amber"])
        self.player.play(fixed)

    def play_new_rec(self):
        p = getattr(self, "_new_rec", None)
        if p and os.path.exists(p):
            self.player.play(p)

    def import_voice_file(self):
        if not self._vc_ok():
            return
        pth = filedialog.askopenfilename(filetypes=[("Audio", "*.wav *.mp3 *.m4a *.ogg *.flac"), ("All", "*.*")])
        if not pth:
            return
        raw, fixed = self._rec_paths()
        if pth.lower().endswith(".wav"):
            _shutil.copy(pth, raw)
            self._analyse(raw, fixed)
        else:
            ext = os.path.splitext(pth)[1].lower()
            self._new_rec = os.path.join(vc.VOICES_DIR, "_recording" + ext)
            _shutil.copy(pth, self._new_rec)
            self.rec_report.config(text="✔ File loaded: " + os.path.basename(pth), foreground=C["green"])

    def save_new_voice(self):
        p = getattr(self, "_new_rec", None)
        if not p or not os.path.exists(p):
            messagebox.showinfo(APP_NAME, "Record first or choose a file.")
            return
        if not self.consent_var.get():
            messagebox.showwarning(APP_NAME, "Only save your own voice or one you have permission for - tick the permission box.")
            return
        target = getattr(self, "_replace_target", None)
        if target:
            if not messagebox.askyesno(APP_NAME, f"'{target}' - replace the old recording with this new one?"):
                return
            name = target
        else:
            from tkinter import simpledialog
            name = simpledialog.askstring(APP_NAME, "Name for this voice (e.g. Ali, Ahmad, Fatima, Nadeem):", parent=self)
            if not name:
                return
            name = _re.sub(r'[\\/:*?"<>|]', "", name).strip() or "My Voice"
            if vc.real_voice_file(name) and not messagebox.askyesno(
                    APP_NAME, f"'{name}' already exists. Replace it with the new recording?"):
                return
        self.player.stop()
        vc.delete_voice(name)
        _shutil.copy(p, os.path.join(vc.VOICES_DIR, name + os.path.splitext(p)[1].lower()))
        self._replace_target = None
        self.replace_lbl.config(text="")
        self.discard_record(silent=True)
        # a character with this name in the story cast now uses this recording
        cast = self.settings.setdefault("cast", {})
        for cname, c in cast.items():
            if cname.lower() == name.lower():
                c["clone"] = name
        save_settings(self.settings)
        self.refresh_voice_page()
        self.clone_cb.set(name)
        self._update_hint()
        self.vwrite(f"✔ '{name}' saved.")
        messagebox.showinfo(APP_NAME, f"✔ '{name}' voice saved.\n\n"
                                      f"• Single voice: Studio > '🎤 Speak in my voice'\n"
                                      f"• Stories: on the '🎭 Story' page the character named '{name}' will use this voice.")

    def redo_record(self):
        self.discard_record(silent=True)
        self.toggle_record()

    def discard_record(self, silent=False):
        self.player.stop()
        self._new_rec = None
        for f in ("_raw.wav", "_recording.wav"):
            try:
                os.remove(os.path.join(vc.VOICES_DIR, f))
            except Exception:
                pass
        self.rec_time.config(text="00:00")
        if not silent:
            self.rec_report.config(text="Recording discarded. Record again.", foreground=C["muted"])

    def replace_selected_voice(self):
        n = self._sel_voice()
        if not n:
            messagebox.showinfo(APP_NAME, "Select a voice in the list first.")
            return
        self._replace_target = n
        self.replace_lbl.config(text=f"🔄 '{n}': record a new take, then press '💾 Save' (the old one will be replaced).")
        self.rec_report.config(text="")

    def rename_selected_voice(self):
        n = self._sel_voice()
        if not n:
            return
        from tkinter import simpledialog
        new = simpledialog.askstring(APP_NAME, f"'{n}' - new name:", initialvalue=n, parent=self)
        if not new or new.strip() == n:
            return
        new = _re.sub(r'[\\/:*?"<>|]', "", new).strip()
        try:
            self.player.stop()
            vc.rename_voice(n, new)
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))
            return
        for c in self.settings.get("cast", {}).values():
            if c.get("clone") == n:
                c["clone"] = new
        save_settings(self.settings)
        self.refresh_voice_page()

    def _sel_voice(self):
        s = self.vlist.curselection()
        return self.vlist.get(s[0]).replace("🎙", "").strip() if s else None

    def play_selected_voice(self):
        n = self._sel_voice()
        if n and vc.real_voice_file(n):
            self.player.play(vc.real_voice_file(n))

    def play_clone_voice(self):
        if vc and self.clone_cb.get() and vc.real_voice_file(self.clone_cb.get()):
            self.player.play(vc.real_voice_file(self.clone_cb.get()))

    def use_selected_voice(self):
        n = self._sel_voice()
        if n:
            self.clone_cb.set(n)
            self.clone_var.set(True)
            self._update_hint()
            self.show("studio")

    def delete_selected_voice(self):
        n = self._sel_voice()
        if n and messagebox.askyesno(APP_NAME, f"'{n}' voice - delete it?"):
            self.player.stop()
            vc.delete_voice(n)
            for c in self.settings.get("cast", {}).values():
                if c.get("clone") == n:
                    c["clone"] = ""
            save_settings(self.settings)
            self.refresh_voice_page()


    # ---------------------------------------------------------------- KAHANI page
    def _page_story(self, p):
        self._header(p, "Story (Cast)", "Every character keeps its own voice - write the name in the script")
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=16)
        body.columnconfigure(0, weight=3, minsize=420)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        c = self._card(body, "🎭  Characters (Cast)")
        c.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tb = ttk.Frame(c, style="Card.TFrame")
        tb.pack(fill="x", pady=(0, 4))
        tb2 = ttk.Frame(c, style="Card.TFrame")
        tb2.pack(fill="x", pady=(0, 8))
        for row, txt, cmd, st in ((tb, "➕ New character", lambda: self.edit_cast(None), "Green.TButton"),
                                  (tb, "✏ Edit", self.edit_selected_cast, "TButton"),
                                  (tb, "▶ Sample", self.sample_cast, "TButton"),
                                  (tb, "🗑 Remove", self.delete_cast, "TButton"),
                                  (tb2, "🔍 Find names in the Studio script", self.detect_cast, "TButton")):
            ttk.Button(row, text=txt, style=st, command=cmd).pack(side="left", padx=(0, 5))
        self.cast_tree = ttk.Treeview(c, columns=("voice", "style", "clone"), show="tree headings", selectmode="browse")
        self.cast_tree.heading("#0", text="Name (also known as)")
        self.cast_tree.heading("voice", text="Voice (pronunciation)")
        self.cast_tree.heading("style", text="Style")
        self.cast_tree.heading("clone", text="Recording (clone)")
        self.cast_tree.column("#0", width=140)
        self.cast_tree.column("voice", width=170)
        self.cast_tree.column("style", width=150)
        self.cast_tree.column("clone", width=140, anchor="center")
        self.cast_tree.pack(fill="both", expand=True)
        self.cast_tree.bind("<Double-1>", lambda e: self.edit_selected_cast())

        h = self._card(body, "How to write")
        h.grid(row=0, column=1, sticky="nsew")
        ttk.Label(h, text="Start each line with the character's name and a colon ( : ). Lines without a name "
                          "use the Narrator voice.\n\nIf a recording is saved with the character's name "
                          "(e.g. 'Ali'), that character speaks in that real voice.", style="Muted.TLabel",
                  wraplength=290, justify="left").pack(anchor="w")
        ex = tk.Text(h, height=8, width=34, wrap="word", bg=C["input"], fg="#f8fafc", relief="flat", font=(FONT, 11),
                     padx=10, pady=8, bd=0, highlightthickness=0)
        ex.insert("1.0", EXAMPLE_STORY)
        ex.configure(state="disabled")
        ex.pack(fill="x", pady=10)
        ttk.Button(h, text="📝 Put this example in Studio", command=self.use_example_story).pack(anchor="w")
        ttk.Label(h, text="Narrator voice = the voice + character chosen in Studio.", style="Muted.TLabel",
                  wraplength=290, justify="left").pack(anchor="w", pady=(10, 0))

    # ---- cast data
    def _cast(self):
        return self.settings.setdefault("cast", {})

    def _cast_lookup(self):
        """lower-case name or alias -> cast key"""
        out = {}
        for k, c in self._cast().items():
            out[k.lower()] = k
            for a in _re.split(r"[,،]", c.get("alias", "")):
                if a.strip():
                    out[a.strip().lower()] = k
        return out

    def _all_voice_choices(self):
        out = []
        for lang in [l for l in PRIORITY if l in self.voices] + sorted(l for l in self.voices if l not in PRIORITY):
            for sn, label in self.voices[lang]:
                out.append(f"{label}  •  {lang}   [{sn}]")
        return out

    def _voice_label(self, sn):
        for lang, vs in self.voices.items():
            for s2, label in vs:
                if s2 == sn:
                    return f"{label}  •  {lang}"
        return sn

    def refresh_cast(self):
        self.cast_tree.delete(*self.cast_tree.get_children())
        saved = set(vc.list_voices()) if vc else set()
        for name, c in sorted(self._cast().items(), key=lambda x: x[0].lower()):
            clone = c.get("clone") or ""
            ctext = ("🎤 " + clone) if clone in saved else ("— (" + clone + " not found)" if clone else "—")
            alias = c.get("alias", "")
            self.cast_tree.insert("", "end", iid=name, text="  " + name + (f"  ({alias})" if alias else ""),
                                  values=(self._voice_label(c.get("voice", "")), c.get("preset", ""), ctext))

    def _default_cast_entry(self, name, used):
        female = guess_female(name)
        pool = (["ur-PK-UzmaNeural", "ur-IN-GulNeural"] if female else ["ur-PK-AsadNeural", "ur-IN-SalmanNeural"])
        presets = (["Normal Woman", "Girl", "Old Woman", "Strong Woman"]
                   if female else ["Normal Man", "Boy", "Powerful Narrator", "Old Man"])
        k = used.get(female, 0)
        used[female] = k + 1
        saved = vc.list_voices() if vc else []
        clone = next((v for v in saved if v.lower() == name.lower()), "")
        return {"voice": pool[k % len(pool)], "preset": presets[(k // len(pool)) % len(presets)], "clone": clone}

    def detect_cast(self):
        segs = parse_story(self.text.get("1.0", "end-1c"))
        names = []
        for spk, _ in segs:
            if spk and spk not in names:
                names.append(spk)
        cast = self._cast()
        known = self._cast_lookup()
        new = [n for n in names if n.lower() not in known]
        if not names:
            messagebox.showinfo(APP_NAME, "No 'Name: line' style lines were found in the script.\n\nExample:\nAli: السلام علیکم")
            return
        used = {}
        for n in new:
            cast[n] = self._default_cast_entry(n, used)
        save_settings(self.settings)
        self.refresh_cast()
        messagebox.showinfo(APP_NAME, f"Found {len(names)} characters in the script: {', '.join(names)}\n"
                                      + (f"Added: {', '.join(new)}\n\nDon't like a voice? Use '✏ Edit'."
                                         if new else "All are already in the Cast."))

    def _sel_cast(self):
        s = self.cast_tree.selection()
        return s[0] if s else None

    def edit_selected_cast(self):
        n = self._sel_cast()
        if n:
            self.edit_cast(n)

    def delete_cast(self):
        n = self._sel_cast()
        if n and messagebox.askyesno(APP_NAME, f"'{n}' - remove from the Cast? (the recording is not deleted)"):
            self._cast().pop(n, None)
            save_settings(self.settings)
            self.refresh_cast()

    def use_example_story(self):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", EXAMPLE_STORY)
        self.rtl_var.set(False)
        self._apply_rtl()
        self.story_var.set(True)
        self.show("studio")

    def edit_cast(self, name):
        cast = self._cast()
        cur = dict(cast.get(name) or self._default_cast_entry(name or "", {}))
        d = tk.Toplevel(self)
        d.title("Character" if name else "New character")
        d.configure(bg=C["card"])
        d.transient(self)
        d.geometry("+%d+%d" % (self.winfo_rootx() + 260, self.winfo_rooty() + 120))
        f = ttk.Frame(d, style="Card.TFrame", padding=18)
        f.pack(fill="both", expand=True)

        def fld(t):
            ttk.Label(f, text=t, style="Field.TLabel").pack(anchor="w", pady=(10, 3))
        fld("NAME (as written in the script, e.g. Ali / علی)")
        name_var = tk.StringVar(value=name or "")
        ttk.Entry(f, textvariable=name_var, width=46, font=(FONT, 11)).pack(fill="x")
        fld("ALSO KNOWN AS (optional - e.g. in Urdu: علی)")
        alias_var = tk.StringVar(value=cur.get("alias", ""))
        ttk.Entry(f, textvariable=alias_var, width=46, font=(FONT, 11)).pack(fill="x")
        fld("VOICE (pronunciation / language)")
        choices = self._all_voice_choices()
        v_cb = ttk.Combobox(f, state="readonly", values=choices, height=18, width=50)
        sel = next((c for c in choices if c.endswith("[" + cur.get("voice", "") + "]")), choices[0] if choices else "")
        v_cb.set(sel)
        v_cb.pack(fill="x")
        fld("STYLE (character)")
        p_cb = ttk.Combobox(f, state="readonly", values=[k for k in CHARACTERS if not k.startswith("Custom")], height=12)
        p_cb.set(cur.get("preset") or "Normal Man")
        p_cb.pack(fill="x")
        fld("RECORDING (their real voice - optional)")
        recs = ["— none —"] + (vc.list_voices() if vc else [])
        r_cb = ttk.Combobox(f, state="readonly", values=recs, height=12)
        r_cb.set(cur.get("clone") if cur.get("clone") in recs else recs[0])
        r_cb.pack(fill="x")
        ttk.Label(f, text="Choose a recording to make the character speak in that person's voice (Voice Engine required).",
                  style="Muted.TLabel", wraplength=420).pack(anchor="w", pady=(4, 0))
        row = ttk.Frame(f, style="Card.TFrame")
        row.pack(fill="x", pady=(16, 0))

        def save():
            nm = _re.sub(r"[:：\[\]\(\)]", "", name_var.get()).strip()
            if not nm:
                messagebox.showinfo(APP_NAME, "Please enter a name.", parent=d)
                return
            vsel = v_cb.get()
            entry = {"voice": vsel[vsel.rfind("[") + 1:-1] if "[" in vsel else "ur-PK-AsadNeural",
                     "preset": p_cb.get(), "clone": "" if r_cb.get().startswith("—") else r_cb.get(),
                     "alias": alias_var.get().strip()}
            if name and name != nm:
                cast.pop(name, None)
            cast[nm] = entry
            save_settings(self.settings)
            self.refresh_cast()
            d.destroy()
        ttk.Button(row, text="💾 Save", style="Green.TButton", command=save).pack(side="right")
        ttk.Button(row, text="Cancel", command=d.destroy).pack(side="right", padx=6)
        d.grab_set()

    def sample_cast(self):
        n = self._sel_cast()
        if not n:
            messagebox.showinfo(APP_NAME, "Select a character in the list first.")
            return
        c = self._cast()[n]
        if c.get("clone") and vc and vc.real_voice_file(c["clone"]):
            self.player.play(vc.real_voice_file(c["clone"]))
            return
        g, r, pi, vo = CHARACTERS.get(c.get("preset"), (None, 0, 0, 20))
        text = f"السلام علیکم، میرا نام {n} ہے۔"
        path = os.path.join(tempfile.gettempdir(), "awaaz_sample.mp3")

        def job():
            try:
                tts_save(text, c["voice"], path, r or 0, pi or 0, vo or 20)
                self.after(0, lambda: self.player.play(path))
            except Exception as e:
                self.after(0, lambda err=e: messagebox.showerror(APP_NAME, f"Could not create a sample:\n{err}"))
        threading.Thread(target=job, daemon=True).start()

    def _story_toggled(self):
        if self.story_var.get():
            self.clone_var.set(False)
        self._update_hint()

    # ---- story generation
    def _start_story(self, text, save_path, play):
        segs = parse_story(text)
        cast = self._cast()
        lower = self._cast_lookup()
        unknown = []
        for spk, _ in segs:
            if spk and spk.lower() not in lower and spk not in unknown:
                unknown.append(spk)
        if unknown:
            ans = messagebox.askyesnocancel(
                APP_NAME, f"These names are not in the Cast: {', '.join(unknown)}\n\n"
                          f"Yes = assign voices automatically and create the story\nNo = choose voices on the Story page first")
            if ans is None:
                return
            used = {}
            for n in unknown:
                cast[n] = self._default_cast_entry(n, used)
            save_settings(self.settings)
            if not ans:
                self.show("story")
                return
            lower = self._cast_lookup()
        narr_voice = self._selected_voice()
        power = 30 if self.power_var.get() else 0
        items, meta = [], []
        need_engine = False
        prev = "__start__"
        for spk, body in segs:
            if spk:
                c = cast[lower[spk.lower()]]
                g, r, pi, vo = CHARACTERS.get(c.get("preset"), (None, 0, 0, 20))
                voice = c.get("voice") or narr_voice
                ref = vc.real_voice_file(c["clone"]) if (vc and c.get("clone")) else None
            else:
                voice, r, pi, vo, ref = narr_voice, self.rate.get(), self.pitch.get(), self.volume.get(), None
            if ref:
                need_engine = True
            pieces = vc.split_text(body, 280 if ref else 700) if vc else [body]
            for k, piece in enumerate(pieces):
                items.append((piece, voice, r or 0, pi or 0, min(100, (vo or 0) + power)))
                gap = 0.12 if (k > 0 or spk == prev) else 0.45
                meta.append({"ref": ref, "gap": gap, "chars": len(piece)})
            prev = spk
        if need_engine and not (vc and vc.engine_ready()):
            if not messagebox.askyesno(APP_NAME, "Some characters use a recording but the Voice Engine is not installed.\n\n"
                                                 "Yes = use their Microsoft voice instead\nNo = stop"):
                return
            for m in meta:
                m["ref"] = None
            need_engine = False
        path = save_path or self._new_path("mp3", "story")
        threading.Thread(target=self._work_story, args=(items, meta, path, play, self.fast_var.get(), need_engine),
                         daemon=True).start()

    def _work_story(self, items, meta, path, play, fast, need_engine):
        self._set_busy(True)
        total = sum(m["chars"] for m in meta)
        clone_chars = sum(m["chars"] for m in meta if m["ref"])
        log(f"STORY START parts={len(items)} chars={total} clone_chars={clone_chars}")
        try:
            tmp = tempfile.mkdtemp(prefix="awaaz_story_")
            spc = min(self.settings.get("clone_sec_per_char_fast" if fast else "clone_sec_per_char") or 9,
                      0.20 if fast else 0.40)
            est = total / 120.0 + (clone_chars * spc + 25 if need_engine else 0)
            t0 = time.time()
            w1 = 0.15 if need_engine else 0.9

            def p1(d, n):
                self._progress(w1 * d / n, eta=max(1, est - (time.time() - t0)))
                self.status(f"Step 1/2  •  Character voices  •  part {d}/{n}")
            self._progress(0.0, eta=est)
            files = tts_items(items, tmp, self.job, p1)
            if self.job["cancel"]:
                raise JobCancelled()
            if not need_engine and not (vc and vc.engine_ready()):
                with open(path, "wb") as out:   # same mp3 format -> simple join
                    for fpath in files:
                        with open(fpath, "rb") as f:
                            out.write(f.read())
                final = path
            else:
                jobfile = os.path.join(tmp, "story.json")
                with open(jobfile, "w", encoding="utf-8") as f:
                    _json.dump({"out": path, "steps": 5 if fast else 10,
                                "segments": [{"file": fp, "ref": m["ref"], "gap": m["gap"]}
                                             for fp, m in zip(files, meta)]}, f, ensure_ascii=False)
                t1 = time.time()
                weights = [(m["chars"] * (1.0 if m["ref"] else 0.02)) for m in meta]
                wsum = sum(weights) or 1.0

                def on_line(line):
                    log("  story: " + line)
                    if line.startswith("STAGE "):
                        self.status("Step 2/2  •  " + line[6:])
                    elif line.startswith("PROGRESS "):
                        i = int(line.split()[1].split("/")[0])
                        done = sum(weights[:i]) / wsum
                        el = time.time() - t1
                        cloned_done = any(m["ref"] for m in meta[:i])
                        left = el / max(done, 1e-3) * (1 - done) if cloned_done else None
                        self._progress(w1 + (1 - w1) * done, eta=left)
                        self.status(f"Step 2/2  •  Building the story  •  part {i}/{len(meta)}")
                final = vc.run_story(jobfile, on_line, job=self.job)
            _shutil.rmtree(tmp, ignore_errors=True)
            self._finish(final, play, "kahani")
        except Exception as e:
            self._fail(e, "Story audio could not be created")
        finally:
            self._set_busy(False)


    # ---------------------------------------------------------------- GAANA page (song studio)
    def _page_song(self, p):
        top = ttk.Frame(p)
        top.pack(fill="x", padx=22, pady=(12, 6))
        ttk.Label(top, text="Song Studio", style="H1.TLabel").pack(side="left")
        ttk.Label(top, text="   Lyrics + style  →  a full AI song (vocals + music)", style="Sub.TLabel").pack(side="left", pady=(7, 0))
        body = ttk.Frame(p)
        body.pack(fill="both", expand=True, padx=16)
        body.columnconfigure(0, weight=1, minsize=400)
        body.columnconfigure(1, weight=1, minsize=360)
        body.rowconfigure(0, weight=1)

        # ================= left: create panel
        left = ttk.Frame(body, style="Card.TFrame", padding=(14, 10))
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        s = ttk.Style(self)
        s.configure("Seg.TButton", background=C["input"], foreground=C["muted"], font=(FONT, 10), padding=(14, 6))
        s.map("Seg.TButton", background=[("active", "#18233d")])
        s.configure("SegOn.TButton", background=C["card2"], foreground="#ffffff", font=(FONT, 10, "bold"), padding=(14, 6))
        s.map("SegOn.TButton", background=[("active", C["card2"])])
        s.configure("Chip.TButton", background="#18233d", foreground="#c7d2fe", font=(FONT, 9), padding=(9, 4))
        s.map("Chip.TButton", background=[("active", C["accent"])], foreground=[("active", "#ffffff")])
        seg = ttk.Frame(left, style="Card.TFrame")
        seg.pack(fill="x")
        self.song_mode = tk.StringVar(value=self.settings.get("song_mode", "simple"))
        self.seg_simple = ttk.Button(seg, text="Simple", command=lambda: self._song_set_mode("simple"))
        self.seg_adv = ttk.Button(seg, text="Advanced", command=lambda: self._song_set_mode("advanced"))
        self.seg_simple.pack(side="left")
        self.seg_adv.pack(side="left")
        ttk.Label(seg, text="ACE-Step 1.5", style="Muted.TLabel").pack(side="right")

        # scrollable form
        holder = tk.Frame(left, bg=C["card"])
        holder.pack(fill="both", expand=True, pady=(8, 0))
        cv = tk.Canvas(holder, bg=C["card"], highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(holder, orient="vertical", command=cv.yview)
        form = ttk.Frame(cv, style="Card.TFrame")
        form.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        win = cv.create_window((0, 0), window=form, anchor="nw")
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        self._wheel(cv, form)

        def section(title, right=None):
            f = ttk.Frame(form, style="Card2.TFrame", padding=10)
            f.pack(fill="x", pady=(0, 8), padx=(0, 6))
            h = ttk.Frame(f, style="Card2.TFrame")
            h.pack(fill="x")
            ttk.Label(h, text=title, style="Card2.TLabel", font=(FONT, 10, "bold")).pack(side="left")
            if right:
                for txt, cmd in right:
                    ttk.Button(h, text=txt, style="Tool.TButton", command=cmd).pack(side="right", padx=2)
            return f

        # title
        tf = section("🏷  Title")
        self.song_title = tk.StringVar(value=self.settings.get("song_last_title", ""))
        ttk.Entry(tf, textvariable=self.song_title, font=(FONT, 11)).pack(fill="x", pady=(6, 0))

        # lyrics
        lf = section("🎤  Lyrics", [("🗑", lambda: self.lyrics.delete("1.0", "end")),
                                   ("📋", lambda: self._safe(lambda: self.lyrics.insert("insert", self.clipboard_get()))),
                                   ("📝 Example", self._song_example)])
        tagrow = ttk.Frame(lf, style="Card2.TFrame")
        tagrow.pack(fill="x", pady=(6, 0))
        for t in ("[verse]", "[chorus]", "[bridge]", "[intro]", "[outro]", "[instrumental]"):
            ttk.Button(tagrow, text=t, style="Chip.TButton",
                       command=lambda t=t: (self.lyrics.insert("insert", "\n" + t + "\n"), self._lyrics_rtl())).pack(side="left", padx=(0, 4))
        self.lyrics = tk.Text(lf, height=9, wrap="word", undo=True, bg=C["input"], fg="#f8fafc",
                              insertbackground="#f8fafc", relief="flat", font=(FONT, 12), padx=10, pady=8, bd=0,
                              highlightthickness=0, selectbackground=C["accent"], spacing1=2, spacing3=2, width=30)
        self.lyrics.pack(fill="x", pady=(6, 0))
        self.lyrics.tag_configure("rtl", justify="right")
        self.lyrics.bind("<KeyRelease>", lambda e: self._lyrics_rtl())
        pr_row = ttk.Frame(lf, style="Card2.TFrame")
        pr_row.pack(fill="x", pady=(6, 0))
        ttk.Label(pr_row, text="Pronunciation:", style="Card2Muted.TLabel").pack(side="left")
        self.song_pron = ttk.Combobox(pr_row, state="readonly", width=24, values=PRON_MODES)
        self.song_pron.set(self.settings.get("song_pron", PRON_MODES[0]))
        self.song_pron.pack(side="left", padx=4)
        ttk.Button(pr_row, text="👁 Preview", style="Chip.TButton", command=self._pron_preview).pack(side="left", padx=2)
        ttk.Button(pr_row, text="📖 Dictionary", style="Chip.TButton", command=self._pron_dict_dialog).pack(side="left", padx=2)
        self.song_accent = tk.BooleanVar(value=self.settings.get("song_accent", True))
        ttk.Checkbutton(pr_row, text="Native Urdu accent", variable=self.song_accent, style="C2.TCheckbutton",
                        command=lambda: self.settings.__setitem__("song_accent", self.song_accent.get())).pack(side="left", padx=6)
        self.song_instr = tk.BooleanVar(value=False)
        s.configure("C2.TCheckbutton", background=C["card2"], foreground=C["text"], indicatorbackground=C["input"])
        ttk.Checkbutton(lf, text="Instrumental only (no vocals)", variable=self.song_instr,
                        style="C2.TCheckbutton").pack(anchor="w", pady=(6, 0))

        # styles
        sf = section("🎨  Styles", [("🗑", lambda: self.song_style.delete("1.0", "end")),
                                   ("🎲 Random", self._song_random_style)])
        self.song_style = tk.Text(sf, height=3, wrap="word", bg=C["input"], fg="#f8fafc", relief="flat",
                                  font=(FONT, 10), padx=8, pady=6, bd=0, highlightthickness=0,
                                  insertbackground="#f8fafc", width=30)
        self.song_style.insert("1.0", SONG_STYLES["Sad Ghazal"])
        self.song_style.pack(fill="x", pady=(6, 6))
        ttk.Label(sf, text="Presets:", style="Card2Muted.TLabel").pack(anchor="w")
        pr = ttk.Frame(sf, style="Card2.TFrame")
        pr.pack(fill="x", pady=(2, 4))
        self._chip_rows(pr, list(SONG_STYLES), lambda k: self._song_set_style(SONG_STYLES[k]), per_row=3)
        self.song_tag_frames = []
        for cat, tags in STYLE_TAGS.items():
            ttk.Label(sf, text=cat + " (click to add):", style="Card2Muted.TLabel").pack(anchor="w", pady=(4, 0))
            fr = ttk.Frame(sf, style="Card2.TFrame")
            fr.pack(fill="x", pady=(2, 0))
            self._chip_rows(fr, tags, self._song_add_tag, per_row=3)

        # advanced
        self.adv = section("⚙  Advanced")
        g = ttk.Frame(self.adv, style="Card2.TFrame")
        g.pack(fill="x", pady=(6, 0))
        g.columnconfigure(1, weight=1)
        g.columnconfigure(3, weight=1)

        def lab(r, c, t):
            ttk.Label(g, text=t, style="Card2Muted.TLabel").grid(row=r, column=c, sticky="w", padx=(0, 6), pady=3)
        lab(0, 0, "Language")
        self.song_lang = ttk.Combobox(g, state="readonly", values=[n for n, _ in SONG_LANGS], width=12)
        self.song_lang.set("Urdu")
        self.song_lang.grid(row=0, column=1, sticky="ew", pady=3)
        lab(0, 2, "  Quality")
        self.song_q = ttk.Combobox(g, state="readonly", values=["⚡ Tez (8)", "★ Behtar (14)"], width=11)
        self.song_q.set("⚡ Tez (8)")
        self.song_q.bind("<<ComboboxSelected>>", lambda e: self._song_len_changed())
        self.song_q.grid(row=0, column=3, sticky="ew", pady=3)
        lab(1, 0, "BPM")
        self.song_bpm = tk.StringVar(value="")
        ttk.Entry(g, textvariable=self.song_bpm, width=8).grid(row=1, column=1, sticky="ew", pady=3)
        lab(1, 2, "  Key")
        self.song_key = ttk.Combobox(g, state="readonly", width=11,
                                     values=["Auto", "C major", "D major", "E major", "F major", "G major", "A major",
                                             "A minor", "C minor", "D minor", "E minor", "F minor", "G minor", "B minor"])
        self.song_key.set("Auto")
        self.song_key.grid(row=1, column=3, sticky="ew", pady=3)
        lab(2, 0, "Versions")
        self.song_count = ttk.Combobox(g, state="readonly", values=["1", "2"], width=8)
        self.song_count.set("1")
        self.song_count.bind("<<ComboboxSelected>>", lambda e: self._song_len_changed())
        self.song_count.grid(row=2, column=1, sticky="ew", pady=3)
        lab(2, 2, "  Seed")
        self.song_seed = tk.StringVar(value="")
        ttk.Entry(g, textvariable=self.song_seed, width=8).grid(row=2, column=3, sticky="ew", pady=3)
        self.song_lowmem = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.adv, text="Low-memory mode (only if RAM < 16 GB - slower)", variable=self.song_lowmem,
                        style="C2.TCheckbutton").pack(anchor="w", pady=(4, 0))
        ttk.Label(self.adv, text="Empty BPM/Seed = automatic. Same seed + same settings = the same song again.",
                  style="Card2Muted.TLabel").pack(anchor="w")

        # length + estimate (always visible)
        lnf = section("⏱  Length")
        self.song_len_var = tk.IntVar(value=int(self.settings.get("song_last_len", 60)))
        rowl = ttk.Frame(lnf, style="Card2.TFrame")
        rowl.pack(fill="x", pady=(6, 0))
        self.song_len_lbl = ttk.Label(rowl, text="", style="Card2.TLabel", font=(FONT, 10, "bold"))
        self.song_len_lbl.pack(side="right")
        sc = ttk.Scale(rowl, from_=15, to=600, orient="horizontal",
                       command=lambda v: (self.song_len_var.set(int(float(v)) // 5 * 5), self._song_len_changed()))
        sc.set(self.song_len_var.get())
        sc.pack(side="left", fill="x", expand=True, padx=(0, 10))
        qr = ttk.Frame(lnf, style="Card2.TFrame")
        qr.pack(fill="x", pady=(4, 0))
        for secs in (30, 60, 120, 180, 240, 300):
            ttk.Button(qr, text=f"{secs // 60}:{secs % 60:02d}" if secs >= 60 else f"{secs}s", style="Chip.TButton",
                       command=lambda v=secs: (sc.set(v), self._song_len_changed())).pack(side="left", padx=(0, 4))
        self.song_est_lbl = ttk.Label(lnf, text="", style="Card2Muted.TLabel")
        self.song_est_lbl.pack(anchor="w", pady=(4, 0))

        # engine
        eng = section("🧩  Engine")
        self.song_eng_lbl = ttk.Label(eng, text="", style="Card2.TLabel", font=(FONT, 9, "bold"))
        self.song_eng_lbl.pack(anchor="w", pady=(4, 0))
        self.song_dir_lbl = ttk.Label(eng, text="", style="Card2Muted.TLabel", wraplength=360)
        self.song_dir_lbl.pack(anchor="w")
        er = ttk.Frame(eng, style="Card2.TFrame")
        er.pack(fill="x", pady=(5, 0))
        self.song_setup_btn = ttk.Button(er, text="⬇ Engine Install", style="Tool.TButton", command=self.setup_song_engine)
        self.song_setup_btn.pack(side="left")
        ttk.Button(er, text="📁 Change location", style="Tool.TButton", command=self._song_pick_dir).pack(side="left", padx=4)
        ttk.Button(er, text="📄 Log", style="Tool.TButton", command=self._song_show_log).pack(side="left")
        self.song_log_lines = []

        # ================= right: my songs + player
        right = ttk.Frame(body, style="Card.TFrame", padding=(14, 10))
        right.grid(row=0, column=1, sticky="nsew")
        hr = ttk.Frame(right, style="Card.TFrame")
        hr.pack(fill="x")
        ttk.Label(hr, text="🎶  My Songs", style="CardTitle.TLabel").pack(side="left")
        ttk.Button(hr, text="⟳", style="Tool.TButton", command=self.refresh_songs).pack(side="right")
        ttk.Button(hr, text="📂", style="Tool.TButton", command=self.open_folder).pack(side="right", padx=4)
        self.song_search = tk.StringVar()
        sr = ttk.Frame(right, style="Card.TFrame")
        sr.pack(fill="x", pady=(6, 0))
        ttk.Label(sr, text="🔍", style="Muted.TLabel").pack(side="left")
        se = ttk.Entry(sr, textvariable=self.song_search)
        se.pack(side="left", fill="x", expand=True, padx=(4, 0))
        se.bind("<KeyRelease>", lambda e: self.refresh_songs())

        # player (bottom of right panel)
        pl = ttk.Frame(right, style="Card2.TFrame", padding=(10, 8))
        pl.pack(side="bottom", fill="x", pady=(8, 0))
        self.pl_cover = tk.Canvas(pl, width=46, height=46, highlightthickness=0, bg=C["card2"])
        self.pl_cover.pack(side="left")
        mid = ttk.Frame(pl, style="Card2.TFrame")
        mid.pack(side="left", fill="x", expand=True, padx=10)
        self.pl_title = ttk.Label(mid, text="Nothing playing", style="Card2.TLabel", font=(FONT, 10, "bold"))
        self.pl_title.pack(anchor="w")
        prow = ttk.Frame(mid, style="Card2.TFrame")
        prow.pack(fill="x")
        self.pl_pos = ttk.Label(prow, text="0:00", style="Card2Muted.TLabel")
        self.pl_pos.pack(side="left")
        self.pl_len = ttk.Label(prow, text="0:00", style="Card2Muted.TLabel")
        self.pl_len.pack(side="right")
        self.pl_bar = ttk.Scale(prow, from_=0, to=1000, orient="horizontal", command=self._pl_drag)
        self.pl_bar.pack(side="left", fill="x", expand=True, padx=6)
        self.pl_bar.bind("<ButtonRelease-1>", self._pl_seek)
        ctr = ttk.Frame(pl, style="Card2.TFrame")
        ctr.pack(side="right")
        ttk.Button(ctr, text="⏮", width=3, style="Tool.TButton", command=lambda: self._pl_step(-1)).pack(side="left")
        self.pl_btn = ttk.Button(ctr, text="▶", width=3, style="Tool.TButton", command=self._pl_toggle)
        self.pl_btn.pack(side="left", padx=2)
        ttk.Button(ctr, text="⏭", width=3, style="Tool.TButton", command=lambda: self._pl_step(1)).pack(side="left")
        self._pl_dragging = False
        self._pl_current = None

        holder2 = tk.Frame(right, bg=C["card"])
        holder2.pack(fill="both", expand=True, pady=(8, 0))
        self.songs_cv = tk.Canvas(holder2, bg=C["card"], highlightthickness=0, bd=0)
        sb2 = ttk.Scrollbar(holder2, orient="vertical", command=self.songs_cv.yview)
        self.songs_box = ttk.Frame(self.songs_cv, style="Card.TFrame")
        self.songs_box.bind("<Configure>", lambda e: self.songs_cv.configure(scrollregion=self.songs_cv.bbox("all")))
        w2 = self.songs_cv.create_window((0, 0), window=self.songs_box, anchor="nw")
        self.songs_cv.bind("<Configure>", lambda e: self.songs_cv.itemconfigure(w2, width=e.width))
        self.songs_cv.configure(yscrollcommand=sb2.set)
        sb2.pack(side="right", fill="y")
        self.songs_cv.pack(side="left", fill="both", expand=True)
        self._wheel(self.songs_cv, self.songs_box)

        self._song_set_mode(self.song_mode.get())
        self._song_len_changed()
        self.after(800, self._pl_tick)

    # ---- small helpers
    def _wheel(self, canvas, inner):
        def on(e):
            canvas.yview_scroll(int(-e.delta / 120), "units")
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", on))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

    def _chip_rows(self, parent, items, cb, per_row=5):
        row = None
        for i, it in enumerate(items):
            if i % per_row == 0:
                row = ttk.Frame(parent, style="Card2.TFrame")
                row.pack(fill="x", pady=1)
            ttk.Button(row, text=it, style="Chip.TButton", command=lambda x=it: cb(x)).pack(side="left", padx=(0, 4))

    # ---- pronunciation
    def _pron_dict(self):
        return self.settings.setdefault("pron_dict", {})

    def _sung_lyrics(self, lyrics):
        """Text actually sent to the song model + the vocal language to use."""
        mode = self.song_pron.get()
        has_urdu = any("\u0600" <= c <= "\u06ff" for c in lyrics)
        if not has_urdu or mode == PRON_MODES[2]:
            return lyrics, None
        if mode == PRON_MODES[1]:
            return urdu_to_roman(lyrics, self._pron_dict()), "ur"
        return urdu_to_devanagari(lyrics, self._pron_dict()), "hi"

    def _pron_preview(self):
        lyr = self.lyrics.get("1.0", "end-1c").strip()
        if not lyr:
            messagebox.showinfo(APP_NAME, "Write some lyrics first.")
            return
        sung, _ = self._sung_lyrics(lyr)
        d = tk.Toplevel(self)
        d.title("What the singer will read")
        d.configure(bg=C["card"])
        d.geometry("+%d+%d" % (self.winfo_rootx() + 200, self.winfo_rooty() + 80))
        f = ttk.Frame(d, style="Card.TFrame", padding=14)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="The AI singer reads this text (your lyrics stay in Urdu in the app). "
                          "If a word looks wrong, add it to the 📖 Dictionary or add zer/zabar/pesh.",
                  style="Muted.TLabel", wraplength=520, justify="left").pack(anchor="w")
        t = tk.Text(f, width=60, height=16, wrap="word", bg=C["input"], fg="#f8fafc", relief="flat",
                    font=("Nirmala UI", 13), padx=10, pady=8, bd=0, highlightthickness=0)
        t.insert("1.0", sung)
        t.configure(state="disabled")
        t.pack(fill="both", expand=True, pady=8)
        ttk.Button(f, text="📖 Open Dictionary", command=lambda: (d.destroy(), self._pron_dict_dialog())).pack(side="left")
        ttk.Button(f, text="Close", command=d.destroy).pack(side="right")

    def _pron_dict_dialog(self):
        d = tk.Toplevel(self)
        d.title("Pronunciation Dictionary")
        d.configure(bg=C["card"])
        d.geometry("+%d+%d" % (self.winfo_rootx() + 200, self.winfo_rooty() + 80))
        f = ttk.Frame(d, style="Card.TFrame", padding=14)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="Teach the singer a word once - it is used in every song.\n"
                          "Urdu word  →  how it should sound (Hindi letters work best, e.g. ख़्वाब, or Roman, e.g. khwaab).",
                  style="Muted.TLabel", justify="left").pack(anchor="w")
        tree = ttk.Treeview(f, columns=("say",), show="tree headings", height=10, selectmode="browse")
        tree.heading("#0", text="Urdu word")
        tree.heading("say", text="Sung as")
        tree.column("#0", width=200)
        tree.column("say", width=220)
        tree.pack(fill="both", expand=True, pady=8)

        def refresh():
            tree.delete(*tree.get_children())
            for k, v in sorted(self._pron_dict().items()):
                tree.insert("", "end", iid=k, text="  " + k, values=(v,))
        row = ttk.Frame(f, style="Card.TFrame")
        row.pack(fill="x")
        w_var, s_var = tk.StringVar(), tk.StringVar()
        ttk.Label(row, text="Word", style="Field.TLabel").pack(side="left")
        ttk.Entry(row, textvariable=w_var, width=14, font=(FONT, 11)).pack(side="left", padx=4)
        ttk.Label(row, text="Sung as", style="Field.TLabel").pack(side="left")
        ttk.Entry(row, textvariable=s_var, width=16, font=("Nirmala UI", 11)).pack(side="left", padx=4)

        def auto():
            if w_var.get().strip():
                s_var.set(urdu_to_devanagari(w_var.get().strip()))

        def add():
            w, v = w_var.get().strip(), s_var.get().strip()
            if w and v:
                self._pron_dict()[w] = v
                save_settings(self.settings)
                w_var.set("")
                s_var.set("")
                refresh()

        def remove():
            sel = tree.selection()
            if sel:
                self._pron_dict().pop(sel[0], None)
                save_settings(self.settings)
                refresh()

        def pick(_e=None):
            sel = tree.selection()
            if sel:
                w_var.set(sel[0])
                s_var.set(self._pron_dict().get(sel[0], ""))
        tree.bind("<<TreeviewSelect>>", pick)
        ttk.Button(row, text="✨ Suggest", style="Tool.TButton", command=auto).pack(side="left", padx=2)
        ttk.Button(row, text="➕ Add / Update", style="Green.TButton", command=add).pack(side="left", padx=2)
        ttk.Button(row, text="🗑", style="Tool.TButton", command=remove).pack(side="left", padx=2)
        refresh()

    def _song_set_mode(self, mode):
        self.song_mode.set(mode)
        self.seg_simple.configure(style="SegOn.TButton" if mode == "simple" else "Seg.TButton")
        self.seg_adv.configure(style="SegOn.TButton" if mode == "advanced" else "Seg.TButton")
        if mode == "advanced":
            self.adv.pack(fill="x", pady=(0, 8), padx=(0, 6), before=self.adv.master.winfo_children()[-2])
        else:
            self.adv.pack_forget()
        self.settings["song_mode"] = mode

    def _song_set_style(self, txt):
        self.song_style.delete("1.0", "end")
        self.song_style.insert("1.0", txt)

    def _song_add_tag(self, tag):
        cur = self.song_style.get("1.0", "end-1c").strip()
        if tag.lower() in cur.lower():
            return
        self.song_style.delete("1.0", "end")
        self.song_style.insert("1.0", (cur + ", " if cur else "") + tag)

    def _song_random_style(self):
        import random
        pick = [random.choice(v) for v in STYLE_TAGS.values()]
        self._song_set_style(", ".join(pick))

    def _song_len_changed(self):
        if not hasattr(self, "song_est_lbl"):
            return
        n = self.song_len_var.get()
        self.song_len_lbl.config(text=f"{n // 60}:{n % 60:02d} min" if n >= 60 else f"{n} sec")
        steps = 14 if self.song_q.get().startswith("★") else 8
        rate = self.settings.get("song_sec_per_sec_%d" % steps)
        cnt = int(self.song_count.get() or 1)
        if rate:
            self.song_est_lbl.config(text=f"Estimated time: ~{fmt_time(rate * n * cnt + 40)}  (on this PC)")
        else:
            self.song_est_lbl.config(text="The estimated time will appear here after your first song.")
        self.settings["song_last_len"] = n

    def _song_base(self):
        return self.settings.get("music_dir") or (vc.default_music_base() if vc else "")

    def _lyrics_rtl(self):
        self.lyrics.tag_remove("rtl", "1.0", "end")
        t = self.lyrics.get("1.0", "end-1c")
        if any("؀" <= ch <= "ۿ" for ch in t[:300]):
            self.lyrics.tag_add("rtl", "1.0", "end")

    def _song_example(self):
        self.lyrics.delete("1.0", "end")
        self.lyrics.insert("1.0", EXAMPLE_SONG)
        if not self.song_title.get().strip():
            self.song_title.set("City of Dreams")
        self._lyrics_rtl()

    # ---- songs database
    def _songs_db_path(self):
        return os.path.join(OUTPUT_DIR, "songs.json")

    def _songs_db(self):
        try:
            with open(self._songs_db_path(), encoding="utf-8") as f:
                return _json.load(f)
        except Exception:
            return []

    def _songs_save(self, db):
        try:
            with open(self._songs_db_path(), "w", encoding="utf-8") as f:
                _json.dump(db, f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def _cover(self, canvas, title, size, dur=None):
        import hashlib
        h = int(hashlib.md5((title or "?").encode("utf-8")).hexdigest(), 16)
        pal = [("#6366f1", "#ec4899"), ("#0ea5e9", "#22c55e"), ("#f59e0b", "#ef4444"), ("#8b5cf6", "#06b6d4"),
               ("#14b8a6", "#6366f1"), ("#f43f5e", "#f59e0b"), ("#22c55e", "#0ea5e9")]
        a, b = pal[h % len(pal)]
        canvas.delete("all")
        steps = 12
        for i in range(steps):
            t = i / (steps - 1)
            col = "#%02x%02x%02x" % tuple(int(int(a[k:k + 2], 16) * (1 - t) + int(b[k:k + 2], 16) * t) for k in (1, 3, 5))
            canvas.create_rectangle(0, i * size / steps, size, (i + 1) * size / steps + 1, fill=col, outline="")
        canvas.create_text(size / 2, size / 2 - (6 if dur else 0), text="♪", fill="#ffffff",
                           font=(FONT, int(size / 2.6), "bold"))
        if dur:
            canvas.create_text(size - 4, size - 4, text=dur, anchor="se", fill="#ffffff", font=(FONT, 8, "bold"))

    def refresh_songs(self):
        for w in self.songs_box.winfo_children():
            w.destroy()
        db = [d for d in self._songs_db() if os.path.exists(d.get("file", ""))]
        q = self.song_search.get().strip().lower()
        if q:
            db = [d for d in db if q in (d.get("title", "") + d.get("style", "")).lower()]
        db.sort(key=lambda d: d.get("created", 0), reverse=True)
        self._song_list = db
        if not db:
            ttk.Label(self.songs_box, text="No songs yet.\nWrite lyrics and a style on the left,\nthen press '🎵 Create Song'.",
                      style="Muted.TLabel", justify="center").pack(pady=40)
            return
        last_day = None
        for d in db:
            day = time.strftime("%A, %d %b", time.localtime(d.get("created", 0)))
            if day != last_day:
                ttk.Label(self.songs_box, text=day, style="Muted.TLabel", font=(FONT, 9, "bold")).pack(anchor="w", pady=(6, 2))
                last_day = day
            self._song_card(d)

    def _song_card(self, d):
        row = tk.Frame(self.songs_box, bg=C["card"], highlightthickness=0)
        row.pack(fill="x", pady=3)
        cvs = tk.Canvas(row, width=64, height=64, highlightthickness=0, bg=C["card"], cursor="hand2")
        cvs.pack(side="left")
        dur = d.get("duration", 0)
        self._cover(cvs, d.get("title"), 64, f"{dur // 60}:{dur % 60:02d}")
        cvs.bind("<Button-1>", lambda e, d=d: self.play_song(d))
        info = tk.Frame(row, bg=C["card"])
        info.pack(side="left", fill="x", expand=True, padx=10)
        t = tk.Label(info, text=d.get("title") or "Untitled", bg=C["card"], fg="#ffffff", font=(FONT, 11, "bold"),
                     anchor="w", cursor="hand2")
        t.pack(fill="x")
        t.bind("<Button-1>", lambda e, d=d: self.play_song(d))
        tk.Label(info, text=(d.get("style", "")[:70] + ("…" if len(d.get("style", "")) > 70 else "")),
                 bg=C["card"], fg=C["muted"], font=(FONT, 9), anchor="w").pack(fill="x")
        btns = tk.Frame(info, bg=C["card"])
        btns.pack(fill="x", pady=(3, 0))
        star = "★" if d.get("liked") else "☆"
        for txt, cmd in (("▶ Play", lambda d=d: self.play_song(d)), (star, lambda d=d: self._song_like(d)),
                         ("↺ Reuse", lambda d=d: self._song_reuse(d)), ("📂", lambda d=d: self._song_show(d)),
                         ("🗑", lambda d=d: self._song_delete(d))):
            ttk.Button(btns, text=txt, style="Chip.TButton", command=cmd).pack(side="left", padx=(0, 4))

    def _song_like(self, d):
        db = self._songs_db()
        for x in db:
            if x.get("file") == d.get("file"):
                x["liked"] = not x.get("liked")
        self._songs_save(db)
        self.refresh_songs()

    def _song_reuse(self, d):
        self.song_title.set(d.get("title", ""))
        self.lyrics.delete("1.0", "end")
        self.lyrics.insert("1.0", d.get("lyrics", ""))
        self._lyrics_rtl()
        self._song_set_style(d.get("style", ""))
        self.song_instr.set(bool(d.get("instrumental")))

    def _song_show(self, d):
        try:
            subprocess.Popen(["explorer", "/select,", d["file"]])
        except Exception:
            self.open_folder()

    def _song_delete(self, d):
        if not messagebox.askyesno(APP_NAME, f"'{d.get('title') or 'Gaana'}' - delete?"):
            return
        if self._pl_current and self._pl_current.get("file") == d.get("file"):
            self.player.stop()
        try:
            os.remove(d["file"])
        except Exception:
            pass
        self._songs_save([x for x in self._songs_db() if x.get("file") != d.get("file")])
        self.refresh_songs()

    # ---- mini player
    def play_song(self, d):
        self._pl_current = d
        self.player.play(d["file"])
        self.pl_title.config(text=d.get("title") or os.path.basename(d["file"]))
        self._cover(self.pl_cover, d.get("title"), 46)
        self.pl_btn.config(text="⏸")

    def _pl_toggle(self):
        if self.player.path:
            self.player.toggle_pause()
            self.pl_btn.config(text="▶" if self.player.paused else "⏸")
        elif getattr(self, "_song_list", None):
            self.play_song(self._pl_current or self._song_list[0])

    def _pl_step(self, k):
        lst = getattr(self, "_song_list", [])
        if not lst:
            return
        files = [x["file"] for x in lst]
        i = files.index(self._pl_current["file"]) if self._pl_current and self._pl_current["file"] in files else -k
        self.play_song(lst[(i + k) % len(lst)])

    def _pl_drag(self, v):
        self._pl_dragging = True

    def _pl_seek(self, e=None):
        ln = self.player.length()
        if ln:
            self.player.seek(float(self.pl_bar.get()) / 1000.0 * ln)
            self.pl_btn.config(text="⏸")
        self._pl_dragging = False

    def _pl_tick(self):
        try:
            if self._pl_current and self.player.path == self._pl_current.get("file"):
                ln, pos = self.player.length(), self.player.position()
                if ln:
                    self.pl_len.config(text=fmt_time(ln / 1000))
                    self.pl_pos.config(text=fmt_time(pos / 1000))
                    if not self._pl_dragging:
                        self.pl_bar.set(pos / ln * 1000)
                    if pos >= ln - 200 and not self.player.paused:
                        self.pl_btn.config(text="▶")
        except Exception:
            pass
        self.after(500, self._pl_tick)

    # ---- engine
    def _song_pick_dir(self):
        d = filedialog.askdirectory(title="Where should the song engine be installed? (12 GB+ free space)")
        if d:
            d = os.path.normpath(d)
            if os.path.basename(d).lower() != "awaazstudio":
                d = os.path.join(d, "AwaazStudio")
            self.settings["music_dir"] = d
            save_settings(self.settings)
            self.refresh_song_engine()

    def refresh_song_engine(self):
        if not vc:
            return
        base = self._song_base()
        ok = vc.music_ready(base)
        self.song_eng_lbl.config(text=("✔ Song engine ready" if ok else "✖ Engine not installed (~8 GB, one time)"),
                                 foreground=C["green"] if ok else C["amber"])
        try:
            free = _shutil.disk_usage(os.path.splitdrive(base)[0] + "\\").free / 1e9
            ftxt = f"  •  {free:.0f} GB free"
        except Exception:
            ftxt = ""
        self.song_dir_lbl.config(text="Location: " + base + ftxt)
        self.song_setup_btn.config(text="↻ Reinstall" if ok else "⬇ Engine Install")
        self._song_import_old()
        self.refresh_songs()

    def _song_import_old(self):
        """Older songs (made before the song list existed) are added to the list once."""
        db = self._songs_db()
        known = {d.get("file") for d in db}
        changed = False
        for f in os.listdir(OUTPUT_DIR):
            if f.startswith(("song_", "awaaz_gaana")) and f.endswith(".mp3"):
                pth = os.path.join(OUTPUT_DIR, f)
                if pth not in known:
                    db.append({"file": pth, "title": f[:-4], "style": "", "lyrics": "", "duration": 0,
                               "created": os.path.getmtime(pth)})
                    changed = True
        if changed:
            self._songs_save(db)

    def _song_log(self, line):
        self.song_log_lines = (self.song_log_lines + [line])[-400:]
        log("  song: " + line[:300])

    def _song_show_log(self):
        d = tk.Toplevel(self)
        d.title("Song engine log")
        d.geometry("820x420")
        t = tk.Text(d, bg="#060a14", fg=C["muted"], font=("Consolas", 9), relief="flat")
        t.pack(fill="both", expand=True)
        t.insert("1.0", "\n".join(self.song_log_lines) or "(no log yet)")
        t.see("end")

    def setup_song_engine(self):
        if not self._vc_ok() or self.busy:
            return
        base = self._song_base()
        if not messagebox.askyesno(APP_NAME, f"The song engine (ACE-Step 1.5, open source) will be installed here:\n{base}\n\n"
                                             "• Code (GitHub) + Python packages ~1.5 GB\n• Song model ~6.5 GB (on your first song)\n\n"
                                             "30-90 minutes depending on internet speed. Start?"):
            return
        self.job = {"cancel": False, "proc": None}

        def work():
            self._set_busy(True)
            self._progress(None)
            try:
                def on_line(line):
                    self._song_log(line)
                    self.status("Installing engine: " + line[:110])
                vc.setup_music(base, self.base_python, on_line, self.job)
                self._finish(None, False, "engine install")
                self.after(0, lambda: messagebox.showinfo(APP_NAME, "✔ Song engine installed.\n\n"
                                                                    "The model (~6.5 GB) downloads when you create your first song."))
            except Exception as e:
                self._fail(e, "Engine install failed")
            finally:
                self._set_busy(False)
                self.after(0, self.refresh_song_engine)
        threading.Thread(target=work, daemon=True).start()

    # ---- generation
    def _safe_name(self, t):
        t = _re.sub(r'[\\/:*?"<>|]', "", t).strip()[:60]
        return t

    def generate_song(self, save_path=None, play=None):
        if not self._vc_ok():
            return
        play = self.autoplay_var.get() if play is None else play
        base = self._song_base()
        if not vc.music_ready(base):
            if messagebox.askyesno(APP_NAME, "The song engine must be installed first. Install now?"):
                self.setup_song_engine()
            return
        lyrics = self.lyrics.get("1.0", "end-1c").strip()
        style = self.song_style.get("1.0", "end-1c").strip()
        if not lyrics and not self.song_instr.get() and not messagebox.askyesno(
                APP_NAME, "Lyrics are empty - create instrumental music only?"):
            return
        title = self.song_title.get().strip() or (lyrics.splitlines()[0][:40] if lyrics else "Instrumental")
        title = _re.sub(r"^\[.*?\]\s*", "", title).strip() or "Song"
        dur = int(self.song_len_var.get())
        adv = self.song_mode.get() == "advanced"
        lang = dict(SONG_LANGS).get(self.song_lang.get(), "unknown") if adv else (
            "ur" if any("؀" <= c <= "ۿ" for c in lyrics) else "unknown")
        steps = 14 if (adv and self.song_q.get().startswith("★")) else 8
        try:
            bpm = int(self.song_bpm.get()) if adv and self.song_bpm.get().strip() else None
        except ValueError:
            bpm = None
        try:
            seed = int(self.song_seed.get()) if adv and self.song_seed.get().strip() else -1
        except ValueError:
            seed = -1
        key = self.song_key.get() if adv and self.song_key.get() != "Auto" else ""
        count = int(self.song_count.get()) if adv else 1
        name = self._safe_name(title) or "Song"
        path = save_path or os.path.join(OUTPUT_DIR, f"song_{name}_{datetime.datetime.now():%Y%m%d_%H%M%S}.mp3")
        sung, sung_lang = self._sung_lyrics(lyrics) if lyrics else (lyrics, None)
        if sung_lang and self.song_accent.get() and "urdu" not in style.lower():
            style = (style + ", " if style else "") + URDU_ACCENT_TAGS
        if sung_lang and (not adv or lang in ("ur", "unknown")):
            lang = sung_lang
        self.settings["song_pron"] = self.song_pron.get()
        job = {"lyrics": sung, "style": style, "lang": lang, "duration": dur, "steps": steps, "bpm": bpm,
               "key": key, "seed": seed, "count": count, "instrumental": self.song_instr.get() or not lyrics,
               "out": path, "low_mem": bool(self.song_lowmem.get())}
        meta = {"title": title, "style": style, "lyrics": lyrics, "duration": dur,
                "instrumental": job["instrumental"], "lang": lang, "seed": seed}
        self.settings.update(song_last_lyrics=lyrics[:4000], song_last_style=style, song_last_title=title)
        save_settings(self.settings)
        self.job = {"cancel": False, "proc": None}
        threading.Thread(target=self._work_song, args=(base, job, meta, play), daemon=True).start()

    def _work_song(self, base, job, meta, play):
        self._set_busy(True)
        log(f"SONG START dur={job['duration']} steps={job['steps']} lang={job['lang']} count={job['count']}")
        try:
            jf = os.path.join(vc.music_paths(base)["tmp"], "song_job.json")
            os.makedirs(os.path.dirname(jf), exist_ok=True)
            with open(jf, "w", encoding="utf-8") as f:
                _json.dump(job, f, ensure_ascii=False)
            rate = self.settings.get("song_sec_per_sec_%d" % job["steps"])
            self._progress(None)
            extras = []

            def on_line(line):
                self._song_log(line)
                if line.startswith("STAGE "):
                    self.status("🎵 " + line[6:])
                    if "Generating song" in line and rate:
                        self._progress(0.05, eta=rate * job["duration"] * job["count"])
                elif line.startswith("TIME "):
                    took = float(line.split()[1])
                    self.settings["song_sec_per_sec_%d" % job["steps"]] = round(took / (job["duration"] * job["count"]), 2)
                    save_settings(self.settings)
                elif line.startswith("EXTRA "):
                    extras.append(line[6:].strip())

            final = vc.run_music(base, jf, on_line, self.job)
            db = self._songs_db()
            now = time.time()
            entries = [dict(meta, file=final, created=now)]
            for i, x in enumerate(extras, 2):
                entries.append(dict(meta, file=x, title=f"{meta['title']} (v{i})", created=now - i * 0.01))
            db.extend(entries)
            self._songs_save(db)
            self.after(0, self.refresh_songs)
            self.after(0, self._song_len_changed)
            self._finish(final, False, "gaana")
            if play:
                self.after(300, lambda: self.play_song(entries[0]))
        except Exception as e:
            self._fail(e, "Song could not be created")
        finally:
            self._set_busy(False)

    # ================================================================ history
    def refresh_history(self):
        self.tree.delete(*self.tree.get_children())
        files = []
        for f in os.listdir(OUTPUT_DIR):
            if f.lower().endswith((".mp3", ".wav")):
                pth = os.path.join(OUTPUT_DIR, f)
                files.append((os.path.getmtime(pth), f, os.path.getsize(pth)))
        files.sort(reverse=True)
        total = 0
        for mt, f, sz in files:
            total += sz
            kind = ("🎵 Song" if f.startswith(("song_", "awaaz_gaana")) else "🎭 Story" if f.startswith(("story_", "awaaz_kahani"))
                    else "🎤 Clone" if f.startswith(("clone_", "awaaz_clone")) else "Offline" if f.endswith(".wav") else "🎧 Normal")
            self.tree.insert("", "end", iid=f, text="  " + f, values=(
                kind, time.strftime("%d %b %Y  %I:%M %p", time.localtime(mt)),
                f"{sz / 1048576:.1f} MB" if sz > 1048576 else f"{sz // 1024} KB"))
        self.hist_info.config(text=f"{len(files)} files  •  {total / 1048576:.1f} MB")

    def _hist_sel(self):
        s = self.tree.selection()
        return os.path.join(OUTPUT_DIR, s[0]) if s else None

    def hist_play(self):
        p = self._hist_sel()
        if p:
            self.last_file = p
            self.player.play(p)

    def hist_show(self):
        p = self._hist_sel()
        if p:
            subprocess.Popen(["explorer", "/select,", p])
        else:
            self.open_folder()

    def hist_delete(self):
        p = self._hist_sel()
        if p and messagebox.askyesno(APP_NAME, f"Delete?\n{os.path.basename(p)}"):
            self.player.stop()
            try:
                os.remove(p)
                srt = os.path.splitext(p)[0] + ".srt"
                if os.path.exists(srt):
                    os.remove(srt)
            except Exception as e:
                messagebox.showerror(APP_NAME, str(e))
            self.refresh_history()


if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    AwaazStudio().mainloop()

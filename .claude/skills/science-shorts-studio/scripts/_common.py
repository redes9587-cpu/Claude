"""Shared bits for the science-shorts scripts: where the tools live, ffmpeg, the Short's folder, small wav helpers.

The tools (a Python venv, the Kokoro voice, the faster-whisper timing model, the caption font) go in one folder per
computer, SCIENCE_SHORTS_HOME, default ~/.cache/science-shorts. setup.py fills it and writes env.json there (with the browser's path).
"""
import json, os, re, shutil, subprocess, sys, unicodedata, wave

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.normpath(os.environ.get("SCIENCE_SHORTS_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "science-shorts"))
ENV_FILE = os.path.join(HOME, "env.json")
FPS = 30
W, H = 1080, 1920                 # the 9:16 master
X_SIZE = (1008, 1152)             # the 7:8 X cut
X_MAX_MB = 9.5

# The languages the voice, the timing and the script checks know. script.json "lang" picks one (default "es-419"):
#   "es" Spanish as spoken in Spain (z/ce/ci as "th"), "es-419" Latin American Spanish (seseo), "en" English.
#   kokoro: Kokoro's lang code; voice: the default Kokoro voice (Kokoro v1.0 has ef_dora, em_alex, em_santa for Spanish);
#   speed: the starter's Kokoro speed; wpm: the pace narrate.py aims for (Spanish words are longer, so fewer a minute:
#   measured 156 wpm at speed 0.9 with em_alex, against 179 in English); wpm_at_09: for check_script.py's estimate;
#   whisper: the faster-whisper model (multilingual "base" for Spanish, "base.en" for English); locale: number format on screen.
LANGS = {
    "es": {"kokoro": "es", "voice": "em_alex", "whisper": "base", "whisper_lang": "es", "locale": "es-ES",
           "speed": 1.0, "wpm": (155, 180), "wpm_at_09": 156},
    "es-419": {"kokoro": "es-419", "voice": "em_alex", "whisper": "base", "whisper_lang": "es", "locale": "es-419",
               "speed": 1.0, "wpm": (155, 180), "wpm_at_09": 156},
    "en": {"kokoro": "en-us", "voice": "am_liam+am_puck", "whisper": "base.en", "whisper_lang": "en", "locale": "en-US",
           "speed": 0.9, "wpm": (165, 185), "wpm_at_09": 179},
}
DEFAULT_LANG = "es-419"


def lang_of(spec):
    l = (spec or {}).get("lang", DEFAULT_LANG)
    if l not in LANGS:
        sys.exit('script.json "lang" is %r: use one of %s' % (l, ", ".join(LANGS)))
    return l


def base_lang(lang):
    """es-419 -> es: the script rules (turn words, "tú", number words) are the same for every Spanish."""
    return lang.split("-")[0]


def norm(w):
    """A word for matching: lower case, accents dropped (canción -> cancion, ñ -> n), only letters and digits."""
    w = unicodedata.normalize("NFKD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if not unicodedata.combining(c)))


def whisper_path(lang):
    """The local faster-whisper model folder for this language, or its name (downloaded on first use)."""
    name = LANGS[lang]["whisper"]
    e = env()
    d = (e.get("whispers") or {}).get(name) or (e.get("whisper") if name == "base.en" else None) or os.path.join(HOME, "models", "whisper-" + name)
    return d if os.path.exists(os.path.join(d, "model.bin")) else name


def env():
    if not os.path.exists(ENV_FILE):
        sys.exit("The tools aren't set up yet. Run:  python %s" % os.path.join(SKILL, "scripts", "setup.py"))
    return json.load(open(ENV_FILE, encoding="utf-8"))


def ffmpeg():
    e = env() if os.path.exists(ENV_FILE) else {}
    p = e.get("ffmpeg")
    if p and os.path.exists(p):
        return p
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found: run setup.py (it installs imageio-ffmpeg)")


def project(argv=None):
    """The Short's folder: --project PATH, or the current folder."""
    argv = argv if argv is not None else sys.argv
    if "--project" in argv:
        return os.path.abspath(argv[argv.index("--project") + 1])
    return os.getcwd()


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def read_wav(path):
    """-> (mono float32 in -1..1, sample rate)"""
    import numpy as np
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()).mean(1), w.getframerate()


def write_wav(path, x, sr, channels=1):
    """x: float array, (n,) for mono or (n, 2) for stereo."""
    import numpy as np
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(channels); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

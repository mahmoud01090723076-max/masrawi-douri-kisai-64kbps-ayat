"""Per-ayah cutting pipeline for almasrawi mushaf pages.

CONFIG - change these for your riwaya before running anything:
  BASE        working directory holding pages/, out/, quran-uthmani.json,
              <riwaya>-meta.json and pages_api.json
  MODEL_SIZE  faster-whisper model ('small' int8 on 1 CPU is ~6x realtime)
  TARGET_I / TARGET_TP  loudness targets, matched to the delivered repos
  SR / CH     output sample rate and channel count (22050 / 2 like the masters)
"""
import json, os, re, subprocess, sys, unicodedata

BASE = '/tmp/rawh'          # <-- your working directory
MODEL_SIZE = 'small'        # <-- whisper model size
TARGET_I = -19.0            # LUFS per file
TARGET_TP = -10.0           # dBFS true peak ceiling
SR = 22050                  # output sample rate
CH = 2                      # output channels
PAGES_API = os.path.join(BASE, 'pages_api.json')
MODEL = None  # lazy model cache

ARABIC_LETTERS = re.compile(r'[\u0621-\u064A]')
DIACRITICS = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')


def norm(w: str) -> str:
    w = unicodedata.normalize('NFKC', w)
    w = DIACRITICS.sub('', w)
    w = w.replace('\u0671', '\u0627')  # alef wasla
    w = re.sub(r'[\u0623\u0625\u0622]', '\u0627', w)
    w = w.replace('\u0649', '\u064A').replace('\u0626', '\u064A').replace('\u0624', '\u0648')
    w = w.replace('\u0629', '\u0647').replace('\u0621', '')
    w = ''.join(ch for ch in w if ARABIC_LETTERS.match(ch))
    return w


def has_arabic(w: str) -> bool:
    return bool(ARABIC_LETTERS.search(w))


def tokens(text: str):
    return [norm(t) for t in text.split() if norm(t)]


# ---------- quran text ----------
def load_quran():
    with open(os.path.join(BASE, 'quran-uthmani.json')) as f:
        d = json.load(f)
    surahs = {}
    bas_toks = ['بسم', 'الله', 'الرحمن', 'الرحيم']
    for s in d['data']['surahs']:
        ayahs = {}
        for a in s['ayahs']:
            t = a['text'].replace('\ufeff', '').strip()
            if a['numberInSurah'] == 1 and s['number'] != 1:
                words = t.split()
                if [norm(w) for w in words[:4]] == bas_toks:
                    t = ' '.join(words[4:])
            ayahs[a['numberInSurah']] = t
        surahs[s['number']] = {
            'name': s['name'], 'englishName': s['englishName'], 'ayahs': ayahs,
        }
    return surahs


_pages_cache = None


def page_ayahs(page_no):
    """Return list of (surah, ayah) on the given mushaf page, from cached API."""
    global _pages_cache
    if _pages_cache is None:
        _pages_cache = json.load(open(PAGES_API)) if os.path.exists(PAGES_API) else {}
    key = str(page_no)
    if key not in _pages_cache:
        url = f'https://api.alquran.cloud/v1/page/{page_no}/quran-uthmani'
        out = subprocess.run(['curl', '-sS', '--max-time', '40', url], capture_output=True, text=True).stdout
        d = json.loads(out)
        ayahs = [(a['surah']['number'], a['numberInSurah']) for a in d['data']['ayahs']]
        _pages_cache[key] = ayahs
        json.dump(_pages_cache, open(PAGES_API, 'w'))
    return [tuple(x) for x in _pages_cache[key]]


ISTIADHA = 'اعوذ بالله من الشيطان الرجيم'
BASMALA = 'بسم الله الرحمن الرحيم'


def units_for_page(page_no, quran=None, include_repeat_of=None):
    """Units in audio order for a page: [(unit_id, text, kind)]."""
    quran = quran or load_quran()
    ayahs = page_ayahs(page_no)
    units = []
    if include_repeat_of:
        s, a = include_repeat_of
        units.append((f'{s:03d}{a:03d}', quran[s]['ayahs'][a], 'repeat'))
    prev_surah = None
    for (s, a) in ayahs:
        if s != prev_surah and a == 1:
            if s == 1:
                units.append(('001001', ISTIADHA + ' ' + quran[1]['ayahs'][1], 'ayah'))
                prev_surah = s
                continue
            if s != 9:
                units.append((f'{s:03d}000', BASMALA, 'basmala'))
        units.append((f'{s:03d}{a:03d}', quran[s]['ayahs'][a], 'ayah'))
        prev_surah = s
    return units


# ---------- audio ----------
def decode(path, sr=22050, channels=2):
    """Decode audio to numpy float32 (mono for analysis)."""
    import numpy as np
    cmd = ['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, dtype='<f4')


def energy_db(audio, sr=22050, frame=0.01):
    import numpy as np
    n = int(sr * frame)
    m = len(audio) // n
    a = audio[:m * n].reshape(m, n)
    rms = np.sqrt((a.astype('float64') ** 2).mean(axis=1))
    return 20 * np.log10(np.maximum(rms, 1e-9)), frame


def min_energy_point(audio, t0, t1, sr=22050):
    """Cut point at the lowest-energy 10ms frame within [t0, t1]."""
    e, frame = energy_db(audio, sr)
    i0 = max(0, int(t0 / frame))
    i1 = min(len(e) - 1, int(t1 / frame))
    if i1 <= i0:
        return (t0 + t1) / 2
    j = i0 + int((e[i0:i1 + 1]).argmin())
    return (j + 0.5) * frame


# ---------- whisper ----------
def get_model(size='small'):
    global MODEL
    if MODEL is None:
        from faster_whisper import WhisperModel
        MODEL = WhisperModel(size, device='cpu', compute_type='int8', cpu_threads=1)
    return MODEL


def transcribe(path, model_size='small'):
    m = get_model(model_size)
    segs, info = m.transcribe(path, language='ar', word_timestamps=True, vad_filter=False,
                              beam_size=1, condition_on_previous_text=False)
    words = []
    for s in segs:
        for w in s.words:
            if has_arabic(w.word):
                words.append({'s': float(w.start), 'e': float(w.end), 'w': w.word.strip()})
    return words, info.duration


# ---------- alignment ----------
def sim(a, b):
    import difflib
    if a == b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def nw_align(exp, got, gap=0.85, thr=0.35):
    """Needleman-Wunsch. Returns list mapping exp index -> got index or None."""
    n, m = len(exp), len(got)
    INF = float('inf')
    D = [[INF] * (m + 1) for _ in range(n + 1)]
    P = [[0] * (m + 1) for _ in range(n + 1)]
    D[0][0] = 0.0
    for i in range(1, n + 1):
        D[i][0] = i * gap; P[i][0] = 1
    for j in range(1, m + 1):
        D[0][j] = j * gap; P[0][j] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = sim(exp[i - 1], got[j - 1])
            sub = D[i - 1][j - 1] + (1.0 - s if s >= thr else 2.0)
            dele = D[i - 1][j] + gap
            ins = D[i][j - 1] + gap
            best, p = sub, 0
            if dele < best:
                best, p = dele, 1
            if ins < best:
                best, p = ins, 2
            D[i][j] = best; P[i][j] = p
    i, j = n, m
    mapping = [None] * n
    while i > 0 or j > 0:
        p = P[i][j]
        if i > 0 and j > 0 and p == 0:
            mapping[i - 1] = j - 1; i -= 1; j -= 1
        elif i > 0 and (j == 0 or p == 1):
            i -= 1
        else:
            j -= 1
    return mapping


def align_units(units, words):
    """Align expected unit words to transcript words; return per-unit (start,end)."""
    exp, spans = [], []
    for uid, text, kind in units:
        toks = tokens(text)
        spans.append((len(exp), len(exp) + len(toks)))
        exp.extend(toks)
    got = [norm(w['w']) for w in words]
    mapping = nw_align(exp, got)
    out = []
    for (uid, text, kind), (a, b) in zip(units, spans):
        idxs = [mapping[k] for k in range(a, b) if mapping[k] is not None]
        if not idxs:
            out.append((uid, kind, None, None, 0, b - a))
            continue
        out.append((uid, kind, words[min(idxs)]['s'], words[max(idxs)]['e'], len(idxs), b - a))
    return out


# ---------- cutting / encoding ----------
def ffmpeg(args):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])


def measure_loudness(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    txt = r.stderr
    i = re.findall(r'I:\s+(-?\d+\.\d+) LUFS', txt)
    tp = re.findall(r'Peak:\s+(-?\d+\.\d+) dBFS', txt)
    return (float(i[-1]) if i else None), (float(tp[-1]) if tp else None)


def cut_and_encode(src, t0, t1, out_path, target_i=-19.0, target_tp=-10.0):
    """Cut [t0,t1] from src, gain to target loudness (limiter for peaks), encode CBR 64k 22050 stereo."""
    tmp = '/tmp/rawh/work/_seg.wav'
    dur = max(0.05, t1 - t0)
    ffmpeg(['-ss', f'{t0:.3f}', '-t', f'{dur:.3f}', '-i', src, '-ar', '22050', '-ac', '2',
            '-c:a', 'pcm_s16le', tmp])
    I, TP = measure_loudness(tmp)
    gain = 0.0 if I is None else target_i - I
    limit = 10 ** (target_tp / 20.0)
    for attempt in range(3):
        af = f'volume={gain:.2f}dB,alimiter=limit={limit:.4f}:level=false:attack=5:release=50'
        ffmpeg(['-i', tmp, '-af', af, '-c:a', 'libmp3lame', '-b:a', '64k',
                '-ar', '22050', '-ac', '2', '-write_xing', '0', out_path])
        out_I, out_TP = measure_loudness(out_path)
        if out_I is None or abs(out_I - target_i) <= 0.15:
            break
        gain += (target_i - out_I)
    return {'t0': round(t0, 3), 't1': round(t1, 3), 'dur': round(dur, 3),
            'in_I': I, 'in_TP': TP, 'gain_db': round(gain, 2), 'out_I': out_I, 'out_TP': out_TP}


def plateau_cut(audio, t0, t1, sr=22050, tol_db=3.0):
    """Cut at the centre of the quietest plateau in [t0,t1]."""
    e, frame = energy_db(audio, sr)
    i0 = max(0, int(t0 / frame))
    i1 = min(len(e) - 1, int(t1 / frame))
    if i1 <= i0:
        return (t0 + t1) / 2
    seg = e[i0:i1 + 1]
    floor = seg.min()
    mask = seg <= floor + tol_db
    best_len = 0; best_c = None; run_start = None
    for k, m in enumerate(list(mask) + [False]):
        if m and run_start is None:
            run_start = k
        elif not m and run_start is not None:
            ln = k - run_start
            if ln > best_len:
                best_len = ln; best_c = run_start + ln / 2.0
            run_start = None
    if best_c is None:
        best_c = int(seg.argmin()) + 0.5
    return (i0 + best_c) * frame


def boundary_cut(audio, prev_end, next_start, sr=22050, tol_db=4.0, back=0.25, fwd=0.60):
    """Cut between two ayahs at the centre of the longest quiet plateau near the junction.

    Whisper word times are unreliable (early/late), so the window is widened around the
    junction and the plateau is chosen from the energy envelope.
    """
    e, frame = energy_db(audio, sr)
    t0 = max(0.0, prev_end - back)
    t1 = min(len(e) * frame - frame, next_start + fwd)
    i0 = max(0, int(t0 / frame))
    i1 = min(len(e) - 1, int(t1 / frame))
    if i1 <= i0:
        return (prev_end + next_start) / 2
    seg = e[i0:i1 + 1]
    floor = float(seg.min())
    mask = seg <= floor + tol_db
    target = (prev_end + next_start) / 2.0
    runs = []
    start = None
    for k, m in enumerate(list(mask) + [False]):
        if m and start is None:
            start = k
        elif not m and start is not None:
            runs.append((start, k))
            start = None
    if not runs:
        return (i0 + int(seg.argmin()) + 0.5) * frame
    best = None
    for (a, b) in runs:
        length = (b - a) * frame
        center = (i0 + (a + b) / 2.0) * frame
        if length < 0.06:
            continue
        score = length - 0.35 * abs(center - target)
        if best is None or score > best[0]:
            best = (score, center)
    if best is None:
        return (i0 + int(seg.argmin()) + 0.5) * frame
    return best[1]


def f1(exp_tokens, got_tokens, thr=0.35):
    if not exp_tokens or not got_tokens:
        return 0.0, 0.0
    mapping = nw_align(exp_tokens, got_tokens, thr=thr)
    matched = sum(1 for m in mapping if m is not None)
    p = matched / len(got_tokens)
    r = matched / len(exp_tokens)
    return (2 * p * r / (p + r) if p + r else 0.0), r

#!/usr/bin/env python3
"""Boundary check: does each ayah file start exactly at the first word of its ayah?

Why this and not just contiguity
--------------------------------
Contiguity (offset(N+1) == offset(N)+duration(N)) only proves the files touch.
If the cut plan put a boundary 0.5 s inside the next word, the files still touch
because both offsets come from the same plan, so contiguity says "fine".
This script compares each file's real position in the master page against the
word timings of the page transcript, so a shifted boundary shows up:

    LATE  : the file starts after its ayah's first word
            -> the previous file swallowed the first word(s) of this ayah
    EARLY : the file starts before its ayah's first word
            -> this file carries the tail of the previous ayah

The audio position comes from envelope cross-correlation (no ASR needed for the
position); the word timings come from a page transcript you already produce
during the build, or from an ASR pass this script can run for you.

Usage
-----
    python3 boundary_check.py 12-30 --page-dir DIR --clip-dir DIR --transcripts DIR
        [--hafs mt_hafs.json] [--tol 0.35] [--json]
        [--asr-model base|small]     # transcribe pages whose transcript is missing

Transcript file format (Page_NNN.json): [[start, end, "word"], ...] in seconds,
whole page, Arabic, diacritics optional.

Files must be named <SSS><AAA>.mp3 (surah 3 digits + ayah 3 digits); pages
Page_<NNN>.mp3. Exit code 1 if any file is flagged.
"""
import argparse
import bisect
import difflib
import json
import os
import re
import subprocess
import sys

import numpy as np

SR = 16000
HOP = 160

MUQ = {'الم': 'الف لام ميم', 'المص': 'الف لام ميم صاد', 'المر': 'الف لام ميم را',
       'كهيعص': 'كاف ها يا عين صاد', 'حم': 'حا ميم', 'حمعسق': 'حا ميم عين سين قاف',
       'عسق': 'عين سين قاف', 'طه': 'طا ها', 'طس': 'طا سين', 'طسم': 'طا سين ميم',
       'يس': 'يا سين', 'ص': 'صاد', 'ق': 'قاف', 'ن': 'نون', 'الر': 'الف لام را'}

AR = '\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed'


def norm(s):
    s = re.sub('[' + AR + ']', '', s)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        s = s.replace(a, b)
    return s.strip('.,،؟!')


def decode(path, sr=SR):
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
        capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def envelope(v, hop=HOP):
    n = len(v) // hop
    return np.sqrt((v[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def locate(page_env, clip_path):
    C = envelope(decode(clip_path))
    C = C - C.mean()
    P = page_env - page_env.mean()
    nfft = 1 << (len(P) + len(C)).bit_length()
    cc = np.fft.irfft(np.fft.rfft(P, nfft) * np.conj(np.fft.rfft(C, nfft)), nfft)[:len(P)]
    e = np.sqrt(np.convolve(P ** 2, np.ones(len(C)), 'valid') + 1e-12) * np.sqrt((C ** 2).sum() + 1e-12)
    cc = cc[:len(e)] / e
    i = int(np.argmax(cc))
    return i * HOP / float(SR), float(cc[i]), len(C) * HOP / float(SR)


def ayahs_on_page(hafs, page):
    A, S, PS, W = hafs['ayah_starts'], hafs['surah_starts'], hafs['page_starts'], hafs['words']
    lo = PS[page - 1]
    hi = PS[page] if page < len(PS) else len(W)
    out = []
    for i in range(len(A)):
        a = A[i]
        b = A[i + 1] if i + 1 < len(A) else len(W)
        if b <= lo or a >= hi:
            continue
        surah = bisect.bisect_right(S, a)
        local = i - bisect.bisect_left(A, S[surah - 1]) + 1
        out.append(('%03d%03d' % (surah, local), a, b))
    return lo, hi, out


def expand(words):
    out, idx = [], []
    for i, w in enumerate(words):
        e = MUQ.get(w)
        if e:
            for part in e.split():
                out.append(part)
                idx.append(i)
        else:
            out.append(w)
            idx.append(i)
    return out, idx


def word_times(hafs, page, transcript):
    """Start/end time of the first and last word of every ayah on this page."""
    lo, hi, ay = ayahs_on_page(hafs, page)
    W = hafs['words']
    raw = [norm(w[2] if isinstance(w, (list, tuple)) else str(w)) for w in W[lo:hi]]
    exp, orig = expand(raw)
    keep = [i for i, w in enumerate(transcript) if norm(w[2]) and not re.fullmatch(r'[-0-9.]*', norm(w[2]))]
    transcript = [transcript[i] for i in keep]
    got = [norm(w[2]) for w in transcript]
    # character-level alignment: robust when the transcript splits or merges words
    exp_chars, exp_map = [], []
    for i, w in enumerate(exp):
        for ch in w:
            exp_chars.append(ch)
            exp_map.append(i)
    got_chars, got_map = [], []
    for j, w in enumerate(got):
        for ch in w:
            got_chars.append(ch)
            got_map.append(j)
    exp_first = {}
    for pos, e in enumerate(exp_map):
        exp_first.setdefault(e, pos)
    exp_last = {}
    for pos, e in enumerate(exp_map):
        exp_last[e] = pos
    sm = difflib.SequenceMatcher(None, exp_chars, got_chars, autojunk=False)
    c2g = {}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal':
            continue
        for k in range(i2 - i1):
            c2g[i1 + k] = j1 + k
    span = {}
    for e in exp_first:
        cands = [c2g[p] for p in range(exp_first[e], exp_last[e] + 1) if p in c2g]
        if not cands:
            continue
        span[e] = [got_map[min(cands)], got_map[max(cands)]]
    mapped = sorted(span)

    def first_from(e):
        for x in mapped:
            if x >= e:
                return x
        return None

    def last_upto(e):
        r = None
        for x in mapped:
            if x <= e:
                r = x
            else:
                break
        return r

    out = {}
    prev_last = -1
    for key, a, b in ay:
        ea, eb = a - lo, b - lo - 1
        e1 = ea if ea in span else first_from(ea)
        e2 = eb if eb in span else last_upto(eb)
        if e2 is None:
            out[key] = None
            continue
        start_idx = span[e1][0] if e1 is not None else None
        if start_idx is None or (prev_last >= 0 and prev_last + 1 < start_idx):
            cand = prev_last + 1 if prev_last + 1 < len(transcript) else None
            if cand is not None and (start_idx is None or cand < start_idx):
                start_idx = cand
        if start_idx is None:
            out[key] = None
        else:
            out[key] = (float(transcript[start_idx][0]), float(transcript[span[e2][1]][1]))
        prev_last = span[e2][1]
    return out


def transcribe(path, model_size, cache):
    from faster_whisper import WhisperModel
    if model_size not in cache:
        cache[model_size] = WhisperModel(model_size, device='cpu', compute_type='int8',
                                         cpu_threads=1)
    segs, _ = cache[model_size].transcribe(decode(path).astype(np.float32), language='ar',
                                           beam_size=1, word_timestamps=True,
                                           condition_on_previous_text=False, vad_filter=False)
    return [[float(w.start), float(w.end), w.word.strip()] for s in segs for w in (s.words or [])]


def check_page(hafs, args, page, cache):
    page_path = os.path.join(args.page_dir, 'Page_%03d.mp3' % page)
    if not os.path.exists(page_path):
        return None, 'NO_PAGE'
    lo, hi, ay = ayahs_on_page(hafs, page)
    keys = [k for k, a, b in ay]
    missing = [k for k in keys if not os.path.exists(os.path.join(args.clip_dir, k + '.mp3'))]
    if missing:
        return None, 'NO_CLIPS %s' % missing

    tp = os.path.join(args.transcripts, 'Page_%03d.json' % page) if args.transcripts else ''
    if tp and os.path.exists(tp):
        transcript = json.load(open(tp))
    elif args.asr_model:
        transcript = transcribe(page_path, args.asr_model, cache)
    else:
        return None, 'NO_TRANSCRIPT'

    wt = word_times(hafs, page, transcript)
    P = envelope(decode(page_path))
    flags = []
    for k in keys:
        off, corr, dur = locate(P, os.path.join(args.clip_dir, k + '.mp3'))
        t = wt.get(k)
        rec = {'key': k, 'offset': round(off, 2), 'corr': round(corr, 3), 'dur': round(dur, 2)}
        if t is None:
            rec['why'] = 'NO_ALIGN'
            flags.append(rec)
            continue
        d = off - t[0]
        if d > args.tol:
            rec['why'] = 'LATE %+.2f' % d
            flags.append(rec)
        elif d < -args.tol:
            rec['why'] = 'EARLY %+.2f' % d
            flags.append(rec)
        elif corr < args.corr:
            rec['why'] = 'corr %.2f' % corr
            flags.append(rec)
    return flags, 'OK'


def parse_pages(items):
    pages = []
    for it in items:
        if '-' in it:
            a, b = it.split('-', 1)
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(it))
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pages', nargs='+')
    ap.add_argument('--page-dir', required=True)
    ap.add_argument('--clip-dir', required=True)
    ap.add_argument('--transcripts', default='')
    ap.add_argument('--hafs', default='/downloads/w/mt_hafs.json')
    ap.add_argument('--tol', type=float, default=0.50)
    ap.add_argument('--corr', type=float, default=0.80)
    ap.add_argument('--asr-model', default='')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    hafs = json.load(open(a.hafs))
    cache = {}
    any_flag = False
    for page in parse_pages(a.pages):
        flags, status = check_page(hafs, a, page, cache)
        if flags is None:
            print('PAGE %d %s' % (page, status), flush=True)
            continue
        if flags:
            any_flag = True
        if a.json:
            print(json.dumps({'page': page, 'status': status, 'flags': flags}), flush=True)
        else:
            print('PAGE %d %s' % (page, 'OK' if not flags else flags), flush=True)
    sys.exit(1 if any_flag else 0)


if __name__ == '__main__':
    main()

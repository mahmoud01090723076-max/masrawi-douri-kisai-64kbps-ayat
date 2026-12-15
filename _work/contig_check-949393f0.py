#!/usr/bin/env python3
"""Contiguity check: is every ayah file sitting where it should inside its master page?

Idea
----
Each ayah file was cut from its master page. So if you locate every file inside the
page (envelope cross-correlation), the offsets must line up end-to-start:

    offset(N+1)  ==  offset(N) + duration(N)

A positive gap means audio between the two files was dropped (the previous file
swallowed the first word(s) of the next ayah). A negative gap means an overlap.
Both are real defects; a low correlation means the file is not where its name says.

Cost: one page decode + one FFT correlation per file, ~0.05-0.1 s per file.
A 5-file page takes ~0.4 s, a 10-file page ~0.7 s.

Usage
-----
    python3 contig_check.py --page-dir DIR --clip-dir DIR [options] PAGES...

    PAGES are 1-based master page numbers, or ranges like 12-30.
    Files must be named <SSS><AAA>.mp3 (surah 3 digits + ayah 3 digits) in clip-dir,
    and Page_<NNN>.mp3 in page-dir.

Options
    --hafs   path to mt_hafs.json (needs: words, ayah_starts, surah_starts, page_starts)
    --gap    allowed |gap| in seconds before flagging (default 0.20)
    --corr   minimum correlation before flagging (default 0.80)
    --json   print one JSON object per page

Output per page: OK, or a list of (key, offset, corr, duration, gap).
Exit code 1 if any page has a flag, 0 otherwise.
"""
import argparse
import bisect
import json
import os
import subprocess
import sys

import numpy as np

SR = 16000
HOP = 160          # 10 ms envelope frames


def decode(path, sr=SR):
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
        capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def envelope(v, hop=HOP):
    n = len(v) // hop
    return np.sqrt((v[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)


def locate(page_env, clip_path):
    """Return (offset_seconds, correlation, clip_duration_seconds)."""
    C = envelope(decode(clip_path))
    C = C - C.mean()
    P = page_env - page_env.mean()
    nfft = 1 << (len(P) + len(C)).bit_length()
    cc = np.fft.irfft(np.fft.rfft(P, nfft) * np.conj(np.fft.rfft(C, nfft)), nfft)[:len(P)]
    # normalise by the local page energy under the clip window
    e = np.sqrt(np.convolve(P ** 2, np.ones(len(C)), 'valid') + 1e-12) * np.sqrt((C ** 2).sum() + 1e-12)
    cc = cc[:len(e)] / e
    i = int(np.argmax(cc))
    return i * HOP / float(SR), float(cc[i]), len(C) * HOP / float(SR)


def ayahs_on_page(hafs, page):
    """Keys (SSSAAA) whose hafs word range starts on this page."""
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
        out.append('%03d%03d' % (surah, local))
    return out


def check_page(hafs, page_dir, clip_dir, page, gap_tol, corr_min):
    page_path = os.path.join(page_dir, 'Page_%03d.mp3' % page)
    if not os.path.exists(page_path):
        return None, 'NO_PAGE'
    keys = ayahs_on_page(hafs, page)
    missing = [k for k in keys if not os.path.exists(os.path.join(clip_dir, k + '.mp3'))]
    if missing:
        return None, 'NO_CLIPS %s' % missing
    P = envelope(decode(page_path))
    prev = None
    flags = []
    for k in keys:
        off, corr, dur = locate(P, os.path.join(clip_dir, k + '.mp3'))
        if prev is not None:
            gap = off - (prev[0] + prev[1])
            if abs(gap) > gap_tol or corr < corr_min:
                flags.append({'key': k, 'offset': round(off, 2), 'corr': round(corr, 3),
                              'dur': round(dur, 2), 'gap': round(gap, 2),
                              'why': ('gap' if abs(gap) > gap_tol else '') +
                                     ('+corr' if corr < corr_min else '')})
        elif corr < corr_min:
            flags.append({'key': k, 'offset': round(off, 2), 'corr': round(corr, 3),
                          'dur': round(dur, 2), 'gap': None, 'why': 'corr'})
        prev = (off, dur)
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
    ap.add_argument('--hafs', default='/downloads/w/mt_hafs.json')
    ap.add_argument('--gap', type=float, default=0.20)
    ap.add_argument('--corr', type=float, default=0.80)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    hafs = json.load(open(a.hafs))
    any_flag = False
    for page in parse_pages(a.pages):
        flags, status = check_page(hafs, a.page_dir, a.clip_dir, page, a.gap, a.corr)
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

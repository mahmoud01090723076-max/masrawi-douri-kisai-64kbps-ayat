"""Gap check: does the page transcript silently skip a stretch of real audio?

Any jump > 2.5 s between consecutive transcript words whose window carries speech energy
(not silence) is a missing segment: the alignment then shifts and the cuts go wrong.
Confirm by re-transcribing that window on its own and checking it produced words.

Usage: python3 gap_check.py FROM TO [--base DIR] [--min-gap 2.5] [--quiet-db -42]
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import qpipe

BASE = qpipe.BASE
MIN_GAP = 2.5
QUIET_DB = -42.0


def window_energy(path, t0, t1):
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.2f}', '-t', f'{max(0.05, t1 - t0):.2f}',
                    '-i', path, '-ar', '22050', '-ac', '1', tmp], check=True)
    a = qpipe.decode(tmp)
    os.unlink(tmp)
    if len(a) == 0:
        return -99.0
    return float(20 * np.log10(max(1e-9, np.sqrt((a.astype('float64') ** 2).mean()))))


def check_page(p, base, min_gap, quiet_db):
    path = os.path.join(base, 'pages', f'Page_{p:03d}.mp3')
    if not os.path.exists(path):
        return None
    merged = os.path.join(base, f'words_page_{p:03d}.json')
    if os.path.exists(merged):
        words = json.load(open(merged))
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                    '-of', 'default=nw=1:nk=1', path],
                                   capture_output=True, text=True).stdout)
    else:
        words, dur = qpipe.transcribe(path, model_size='base')
    q = qpipe.load_quran()
    exp = []
    for uid, text, kind in qpipe.units_for_page(p, q):
        exp.extend(qpipe.tokens(text))
    got = [qpipe.norm(w['w']) for w in words]
    mapping = qpipe.nw_align(exp, got, thr=0.7)
    exp_of = {}
    for i, j in enumerate(mapping):
        if j is not None and j not in exp_of:
            exp_of[j] = i
    gaps = []
    for i in range(len(words) - 1):
        g = words[i + 1]['s'] - words[i]['e']
        if g > min_gap:
            e = window_energy(path, words[i]['e'], words[i + 1]['s'])
            if e > quiet_db:
                a, b = exp_of.get(i), exp_of.get(i + 1)
                missing = None
                if a is not None and b is not None and b > a + 1:
                    missing = ' '.join(exp[a + 1:b])
                import repair_page
                rec = repair_page.transcribe_window(path, words[i]['e'], words[i + 1]['s'])
                rec_toks = [qpipe.norm(x['w']) for x in rec]
                have = set(got)
                exp_set = set(exp)
                new_exp = [t for t in rec_toks if t in exp_set and t not in have]
                if len(new_exp) >= 2:
                    gaps.append((round(words[i]['e'], 1), round(words[i + 1]['s'], 1), round(g, 1),
                                 round(e, 1), len(new_exp), ' '.join(rec_toks)[:90]))
    return {'page': p, 'dur': round(dur, 1), 'words': len(words), 'gaps': gaps}


def main():
    a, b = int(sys.argv[1]), int(sys.argv[2])
    base = BASE
    if '--base' in sys.argv:
        base = sys.argv[sys.argv.index('--base') + 1]
    out = []
    for p in range(a, b + 1):
        r = check_page(p, base, MIN_GAP, QUIET_DB)
        if r is None:
            continue
        if r['gaps']:
            print('PAGE', p, 'dur', r['dur'], 'words', r['words'], 'gaps', r['gaps'])
        out.append(r)
    json.dump(out, open(os.path.join(base, f'gaps_{a}_{b}.json'), 'w'), ensure_ascii=False)
    print('pages', a, '-', b, 'with gaps:', sum(1 for r in out if r['gaps']), 'of', len(out))


if __name__ == '__main__':
    main()

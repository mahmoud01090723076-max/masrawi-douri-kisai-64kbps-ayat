"""Repair one page whose transcript silently skipped a stretch of speech.

Transcribes the page, finds speech-carrying gaps (>2.5s, energy above the silence floor),
re-transcribes each gap window on its own, splices the words back in, and rebuilds the page.

Usage: python3 repair_page.py PAGE [--base DIR]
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
    return -99.0 if len(a) == 0 else float(20 * np.log10(max(1e-9, np.sqrt((a.astype('float64') ** 2).mean()))))


def transcribe_window(path, t0, t1):
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t0:.2f}', '-t', f'{t1 - t0:.2f}',
                    '-i', path, '-ar', '22050', '-ac', '1', tmp], check=True)
    w, _ = qpipe.transcribe(tmp, model_size='base')
    os.unlink(tmp)
    for x in w:
        x['s'] += t0
        x['e'] += t0
    return w


def main():
    p = int(sys.argv[1])
    base = BASE
    if '--base' in sys.argv:
        base = sys.argv[sys.argv.index('--base') + 1]
    path = os.path.join(base, 'pages', f'Page_{p:03d}.mp3')
    words, dur = qpipe.transcribe(path, model_size='base')
    gaps = []
    for i in range(len(words) - 1):
        g = words[i + 1]['s'] - words[i]['e']
        if g > MIN_GAP and window_energy(path, words[i]['e'], words[i + 1]['s']) > QUIET_DB:
            gaps.append((words[i]['e'], words[i + 1]['s']))
    print('page', p, 'gaps', [(round(a, 1), round(b, 1)) for a, b in gaps])
    for (t0, t1) in gaps:
        extra = transcribe_window(path, t0, t1)
        print('  window', round(t0, 1), round(t1, 1), 'recovered words', len(extra),
              ' '.join(x['w'] for x in extra)[:120])
        words = [w for w in words if w['e'] <= t0 or w['s'] >= t1] + extra
    words.sort(key=lambda x: x['s'])
    json.dump(words, open(os.path.join(base, f'words_page_{p:03d}.json'), 'w'), ensure_ascii=False)
    print('merged words', len(words), '-> saved', os.path.join(base, f'words_page_{p:03d}.json'))


if __name__ == '__main__':
    main()

import sys, json
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=1, download_root='/tmp/models')
segs, _ = m.transcribe(sys.argv[1], language='ar', word_timestamps=False, beam_size=5,
                       vad_filter=False, condition_on_previous_text=False,
                       initial_prompt=sys.argv[2] if len(sys.argv) > 2 else None)
print(json.dumps([s.text.strip() for s in segs], ensure_ascii=False))

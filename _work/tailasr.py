import subprocess,sys
sys.path.insert(0,'/tmp/dk_work')
from faster_whisper import WhisperModel
key=sys.argv[1]; sec=float(sys.argv[2]); pr=sys.argv[3] if len(sys.argv)>3 else None
src='/tmp/dk_out/%s.mp3'%key
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src],capture_output=True,text=True).stdout)
st=max(0,dur-sec); out='/tmp/tail_%s.mp3'%key
subprocess.run(['ffmpeg','-v','error','-y','-ss','%.2f'%st,'-i',src,'-c','copy',out],check=True)
m=WhisperModel("small",device="cpu",compute_type="int8",cpu_threads=4,download_root="/tmp/models")
segs,info=m.transcribe(out,language="ar",word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False,initial_prompt=pr)
print("%s tail: %s"%(key," ".join(w.word.strip() for s in segs for w in (s.words or []))))

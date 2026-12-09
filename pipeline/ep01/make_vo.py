import soundfile as sf, numpy as np, sys
from kokoro_onnx import Kokoro
k = Kokoro("tts/kokoro-v1.0.onnx", "tts/voices-v1.0.bin")
lines=[l.strip() for l in open('script.txt') if l.strip()]
speed=float(sys.argv[1]) if len(sys.argv)>1 else 1.05
out=[]
for i,l in enumerate(lines,1):
    s,sr=k.create(l.replace("...", ","), voice="af_heart", speed=speed, lang="en-us")
    # trim silence
    a=np.abs(s); thr=0.01; idx=np.where(a>thr)[0]
    s=s[max(0,idx[0]-int(0.03*sr)):idx[-1]+int(0.08*sr)]
    sf.write(f"vo/{i:02d}.wav", s, sr); out.append(len(s)/sr)
    print(f"{i:02d} {len(s)/sr:5.2f}s {l}")
open("vo/durs.txt","w").write(",".join(f"{d:.3f}" for d in out))

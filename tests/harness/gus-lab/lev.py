import sys, wave, numpy as np
w=wave.open(sys.argv[1]); sr=w.getframerate()
a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2)[:,0].astype(float)
secs=[round(20*np.log10(a[t*sr:(t+1)*sr].std()+1e-9),0) for t in range(int(len(a)/sr))]
print('dur %.1f s; seconds above 30 dB: %d; per-second dB:'%(len(a)/sr, sum(1 for s in secs if s>30)), ' '.join('%d'%s for s in secs))

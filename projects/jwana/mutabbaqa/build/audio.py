# music + sound effects for the mutabbaqa reel -> build/mix.wav
import os, sys, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../../templates/engine'))
import studio
T = 24.5; B = os.path.dirname(os.path.abspath(__file__))
fx = studio.sfx()
def sox(name, recipe):
    p = os.path.join(B, name + '.wav')
    subprocess.run(['sox', '-n', '-r', '48000', '-c', '2', p] + recipe.split(), check=True); return p
slice_ = sox('slice', 'synth 0.9 whitenoise fade q 0.05 0.9 0.5 sinc 3000-12000 tremolo 18 35 gain -16')
stretch = sox('stretch', 'synth 1.6 pinknoise fade q 0.3 1.6 0.8 sinc 300-1800 tremolo 6 60 gain -22')
riser = sox('riser', 'synth 2.8 pinknoise fade q 2.4 2.8 0.4 sinc 400-6000 gain -20')
mus = os.path.join(B, 'music.wav'); studio.music(T, mus, mood='calm', seed=11)
effects = [(riser, 0.0), (fx['whoosh'], 2.6), (fx['shimmer'], 1.2), (fx['whoosh'], 4.0), (slice_, 7.3), (stretch, 9.0),
           (fx['whoosh'], 11.6), (slice_, 12.9), (stretch, 14.4), (fx['whoosh'], 17.0), (fx['impact'], 21.4), (fx['shimmer'], 21.5)]
inp, flt = [], []
for i, (p, t) in enumerate([(mus, 0)] + effects):
    inp += ['-i', p]; ms = int(t * 1000)
    flt.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}' + (',volume=0.8,afade=t=in:d=1,afade=t=out:st=%.1f:d=2.5' % (T - 2.5) if i == 0 else '') + f'[a{i}]')
n = len(effects) + 1
flt.append(''.join(f'[a{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0,atrim=0:{T},loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[out]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inp, '-filter_complex', ';'.join(flt), '-map', '[out]', '-c:a', 'pcm_s16le', os.path.join(B, 'mix.wav')], check=True)
print('mix ok')

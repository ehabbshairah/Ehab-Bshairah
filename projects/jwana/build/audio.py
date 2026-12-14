import json, subprocess
TL=json.load(open('timeline.json')); LEAD=0.35; T=TL['total']
inp=[]; flt=[]; n=0
def add(path, at, vol=1.0, label='x'):
    global n
    inp.extend(['-i',path]); ms=int(at*1000)
    flt.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[{label}{n}]"); n+=1
    return f"[{label}{n-1}]"
voices=[add(f"{s['key']}.mp3", s['start']+LEAD, 1.0, 'v') for s in TL['segs']]
sfx=[add('sfx/shimmer.wav',0.1,1,'s')]
for s in TL['segs'][1:]: sfx.append(add('sfx/whoosh.wav', s['start']-0.25, 1, 's'))
for c in TL['chips']: sfx.append(add('sfx/pop.wav', c['t'], 1, 's'))
for h in TL['hl']:
    if 'tap' in h: sfx.append(add('sfx/tap.wav', h['tap'], 1, 's'))
music=add('music_raw.wav',0,1,'m')
f=';'.join(flt)
f+=f";{''.join(voices)}amix=inputs={len(voices)}:normalize=0,volume=1.35,apad=whole_dur={T},asplit=2[voice][key]"
f+=f";{''.join(sfx)}amix=inputs={len(sfx)}:normalize=0[fx]"
f+=f";{music}atrim=0:{T},volume=0.42,afade=t=in:d=1.5,afade=t=out:st={T-3}:d=3[mus]"
f+=";[mus][key]sidechaincompress=threshold=0.04:ratio=6:attack=40:release=450[duck]"
f+=f";[voice][duck][fx]amix=inputs=3:normalize=0,atrim=0:{T},loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[out]"
subprocess.run(['ffmpeg','-y','-loglevel','error',*inp,'-filter_complex',f,'-map','[out]','-c:a','pcm_s16le','mix.wav'],check=True)
print('ok')

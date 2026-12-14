import mido, random
random.seed(7)
TPB=480; BPM=92
mid=mido.MidiFile(ticks_per_beat=TPB)
def track(ch, prog, vol):
    t=mido.MidiTrack(); mid.tracks.append(t)
    t.append(mido.Message('program_change',channel=ch,program=prog,time=0))
    t.append(mido.Message('control_change',channel=ch,control=7,value=vol,time=0))
    t.append(mido.Message('control_change',channel=ch,control=91,value=70,time=0))
    return t
def put(tr, events):  # events: (start_tick, dur_tick, note, vel, ch)
    ev=[]
    for s,d,n,v,ch in events:
        ev.append((s,1,mido.Message('note_on',channel=ch,note=n,velocity=v)))
        ev.append((s+d,0,mido.Message('note_off',channel=ch,note=n,velocity=0)))
    ev.sort(key=lambda x:(x[0],x[1])); last=0
    for s,_,m in ev: m.time=s-last; last=s; tr.append(m)
bar=TPB*4; BARS=34   # ~88s
D=50  # D3
# D Hijaz: D Eb F# G A Bb C
prog=[ [D,D+7,D+12,D+16], [D-2,D+5,D+10,D+14], [D-5,D+2,D+7,D+10], [D-3,D+4,D+9,D+12] ]  # D, C, G-ish(Gm), A
pad=track(0,89,62); pluck=track(1,24,92); bass=track(2,32,80); drums=mido.MidiTrack(); mid.tracks.append(drums)
drums.append(mido.Message('control_change',channel=9,control=7,value=72,time=0))
pe,pl,ba,dr=[],[],[],[]
scale=[0,1,4,5,7,8,10,12,13,16,17,19]
for b in range(BARS):
    c=prog[(b//2)%4]; s=b*bar
    for n in c: pe.append((s,bar,n+12,52,0))
    ba.append((s,int(TPB*1.5),c[0]-12,85,2)); ba.append((s+int(TPB*2.5),TPB,c[0]-12+7,70,2))
    if b>=1:   # oud-like pattern (nylon guitar)
        root=D+12+ (c[0]-D)
        pat=[0,4,7,12,7,4,8,7] if b%4<2 else [12,10,8,7,5,4,1,0]
        for i,iv in enumerate(pat):
            nn=D+12+iv + (0 if b%2==0 else 0)
            vel=random.randint(58,80) if i%2 else random.randint(75,92)
            pl.append((s+i*TPB//2, TPB//2, nn, vel,1))
    if b>=2 and b<BARS-1:   # darbuka: doum . tek tek doum . tek .
        for pos,n,v in [(0,61,90),(1.0,60,60),(1.5,60,55),(2,61,85),(3,60,65),(3.5,60,45)]:
            dr.append((s+int(pos*TPB),TPB//4,n,v,9))
put(pad,pe); put(pluck,pl); put(bass,ba); put(drums,dr)
tempo=mido.MidiTrack(); tempo.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM),time=0)); mid.tracks.insert(0,tempo)
mid.save('music.mid'); print('bars',BARS,'sec',BARS*4*60/BPM)

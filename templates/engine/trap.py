#!/usr/bin/env python3
"""trap(seconds, out_wav): original dark cinematic trap beat (Western style) — 140 bpm half-time, minor key,
dark bells, pad, deep sub bass, kick/clap, rolling hi-hats. usage: python3 trap.py SECONDS OUT.wav [seed]"""
import sys, random, subprocess, os, mido

def trap(seconds, out_wav, seed=11, bpm=140):
    random.seed(seed); TPB = 480; Q = TPB; E = TPB // 2; S = TPB // 4; bar = TPB * 4
    bars = int(seconds * bpm / 60 / 4) + 2
    ev = {}
    def put(ch, t, n, v, d): ev.setdefault(ch, []).extend([(t, 1, n, v), (t + d, 0, n, 0)])
    roots = [48, 44, 41, 43]                     # Cm - Ab - F - G  (i - VI - iv - V)
    chords = [[60, 63, 67], [56, 60, 63], [53, 56, 60], [55, 59, 62]]
    bell = [[72, 75, 79, 75, 74, 72, 70, 72], [68, 72, 75, 72, 70, 68, 67, 68], [65, 68, 72, 68, 67, 65, 63, 65], [67, 71, 74, 71, 72, 74, 71, 67]]
    for b in range(bars):
        s = b * bar; k = (b // 2) % 4                                    # chord changes every 2 bars
        if b % 2 == 0:
            for n in chords[k]: put(1, s, n - 12, 46, bar * 2 - 60)      # pad
        for j, n in enumerate(bell[k]): put(0, s + j * E, n + (12 if b % 4 >= 2 else 0), 58 if j % 2 == 0 else 44, E - 40)   # bells
        if b < 1: continue                                                 # intro: bells + pad only
        r = roots[k] - 12
        for t, d in ((0, Q + E), (Q * 2 + E, E), (Q * 3 + E, E)): put(2, s + t, r, 100, d)      # sub bass, follows kick
        for t in (0, Q * 2 + E, Q * 3 + E) if b % 2 == 0 else (0, E + S, Q * 2 + E): put(9, s + t, 36, 115, 100)   # kick
        put(9, s + Q * 2, 39, 100, 100); put(9, s + Q * 2, 38, 70, 100)                         # clap + snare on 3 (half-time)
        for st in range(0, bar, E):                                                               # hats, rolls at bar end
            if b % 2 == 1 and st >= Q * 3:
                for r16 in range(0, E, S // 2 if st >= Q * 3 + E else S): put(9, s + st + r16, 42, 55 + random.randint(-10, 10), 30)
            else: put(9, s + st, 42, 62 if st % Q == 0 else 48, 40)
        if b % 4 == 3: put(9, s + Q * 3 + E, 46, 60, 200)                                          # open hat
    progs = {0: 14, 1: 89, 2: 38}            # tubular-bell-ish, warm pad, synth bass
    mid = mido.MidiFile(ticks_per_beat=TPB)
    for ch in (0, 1, 2, 9):
        tr = mido.MidiTrack(); mid.tracks.append(tr)
        if ch == 0: tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
        if ch in progs: tr.append(mido.Message('program_change', channel=ch, program=progs[ch]))
        tr.append(mido.Message('control_change', channel=ch, control=91, value=50 if ch != 2 else 10))
        last = 0
        for t, on, n, v in sorted(ev.get(ch, []), key=lambda e: (e[0], e[1])):
            tr.append(mido.Message('note_on' if on else 'note_off', channel=ch, note=n, velocity=v, time=t - last)); last = t
    mp = out_wav + '.mid'; raw = out_wav + '.raw.wav'; mid.save(mp)
    subprocess.run(['fluidsynth', '-ni', '-g', '0.8', '-r', '48000', '-F', raw, '/usr/share/sounds/sf2/FluidR3_GM.sf2', mp], check=True, capture_output=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-af',
                    f'bass=g=6:f=70,acompressor=threshold=0.25:ratio=3:attack=10:release=150,atrim=0:{seconds},afade=t=in:d=0.6,afade=t=out:st={max(0, seconds - 2)}:d=2',
                    out_wav], check=True)
    os.remove(raw); os.remove(mp); return out_wav

if __name__ == '__main__':
    trap(float(sys.argv[1]), sys.argv[2], *(int(x) for x in sys.argv[3:]))

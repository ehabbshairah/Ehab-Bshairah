#!/usr/bin/env python3
"""chill(seconds, out_wav): calm lo-fi background (soft e-piano maj7 chords, warm pad, round bass, brushed drums).
usage: python3 chill.py SECONDS OUT.wav [bpm] [seed]"""
import sys, random, subprocess, os, mido

def chill(seconds, out_wav, bpm=78, seed=3):
    random.seed(seed); TPB = 480; bar = TPB * 4
    bars = int(seconds * bpm / 60 / 4) + 2
    mid = mido.MidiFile(ticks_per_beat=TPB); evs = {}
    def put(ch, t, note, vel, dur): evs.setdefault(ch, []).extend([(t, 'on', note, vel), (t + dur, 'off', note, 0)])
    # Fmaj7 - Em7 - Dm7 - Cmaj7(add9)
    prog = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59, 62]]
    bass = [41, 40, 38, 36]
    for b in range(bars):
        s = b * bar; c = prog[b % 4]
        for k, n in enumerate(c): put(0, s + k * 25, n, 52 + random.randint(-6, 6), bar - 120)          # e-piano, rolled
        put(0, s + 2 * TPB + 240, c[-1] + 12, 40, TPB)                                                  # little top note
        for n in c[:3]: put(1, s, n - 12, 38, bar)                                                       # pad
        put(2, s, bass[b % 4], 70, TPB * 2 - 60); put(2, s + TPB * 2 + 240, bass[b % 4] + 7, 58, TPB)   # bass
        if b >= 1:                                                                                       # drums from bar 2
            for beat in range(4):
                t = s + beat * TPB
                if beat in (0, 2): put(9, t, 36, 62, 100)
                if beat in (1, 3): put(9, t, 38, 40, 100)
                put(9, t, 42, 30, 60); put(9, t + 300, 42, 20, 60)                                       # swung hats
    progs = {0: 4, 1: 89, 2: 33}
    for ch in [0, 1, 2, 9]:
        tr = mido.MidiTrack(); mid.tracks.append(tr)
        if ch == 0: tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
        if ch in progs: tr.append(mido.Message('program_change', channel=ch, program=progs[ch]))
        tr.append(mido.Message('control_change', channel=ch, control=91, value=70))                      # reverb
        last = 0
        for t, kind, n, v in sorted(evs.get(ch, []), key=lambda e: (e[0], e[1] == 'on')):
            tr.append(mido.Message('note_on' if kind == 'on' else 'note_off', channel=ch, note=n, velocity=v, time=t - last)); last = t
    mp = out_wav + '.mid'; mid.save(mp)
    raw = out_wav + '.raw.wav'
    subprocess.run(['fluidsynth', '-ni', '-g', '0.7', '-r', '48000', '-F', raw, '/usr/share/sounds/sf2/FluidR3_GM.sf2', mp], check=True, capture_output=True)
    # warm lo-fi colour: gentle low-pass, fade in/out
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-af', f'lowpass=f=6500,atrim=0:{seconds},afade=t=in:d=1.5,afade=t=out:st={max(0, seconds - 2.5)}:d=2.5', out_wav], check=True)
    os.remove(raw); os.remove(mp)
    return out_wav

if __name__ == '__main__':
    chill(float(sys.argv[1]), sys.argv[2], *(int(x) for x in sys.argv[3:]))

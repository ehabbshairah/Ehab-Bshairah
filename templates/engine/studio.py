"""Shared helpers for video templates: narration with word timings, music, audio mix.
Import from a template:  sys.path.insert(0, '../engine'); import studio
"""
import asyncio, json, os, re, subprocess, random

DIAC = re.compile('[ً-ْٰ]')
ENGINE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ENGINE, '..', '..'))
VOICES = os.path.join(REPO, 'voices', 'arabic_voices.txt')


def strip(t):
    return DIAC.sub('', t)


def voice_id(name):
    if name.startswith('ar-'):
        return name
    for line in open(VOICES):
        vid = line.split()[0]
        if vid.lower() == f"ar-{vid.split('-')[1].lower()}-{name.lower()}neural":
            return vid
    raise SystemExit(f'voice not found: {name}')


def tashkeel(text):
    """prepare text for the voice: nutq engine (lexicon + checked diacritics), fallback: plain CATT tashkeel"""
    try:
        out = subprocess.run(['nutq', text], capture_output=True, text=True, check=True).stdout.strip()
        if out: return out
    except Exception: pass
    return subprocess.run(['tashkeel', text], capture_output=True, text=True, check=True).stdout.strip()


def say(text, out_mp3, voice='fahed', rate='+0%', pitch='+0Hz', diacritize=True):
    """Narrate text -> out_mp3. Returns (duration_s, words[{w,t,e}]) with display words (no diacritics)."""
    import edge_tts
    os.environ.setdefault('SSL_CERT_FILE', '/root/.ccr/ca-bundle.crt')
    spoken = tashkeel(text) if diacritize else text

    async def run():
        c = edge_tts.Communicate(spoken, voice_id(voice), rate=rate, pitch=pitch,
                                 boundary='WordBoundary', proxy=os.environ.get('HTTPS_PROXY'))
        words = []
        with open(out_mp3, 'wb') as f:
            async for ch in c.stream():
                if ch['type'] == 'audio':
                    f.write(ch['data'])
                elif ch['type'] == 'WordBoundary':
                    t = ch['offset'] / 1e7
                    words.append({'w': strip(ch['text']), 't': t, 'e': t + ch['duration'] / 1e7})
        return words
    words = asyncio.run(run())
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out_mp3],
                               capture_output=True, text=True).stdout)
    return dur, words


def music(seconds, out_wav, mood='upbeat', seed=7):
    """Compose an Eastern-flavoured loop (Hijaz) with FluidSynth. mood: 'upbeat' (fast, darbuka) or 'calm'."""
    import mido
    random.seed(seed)
    bpm = 118 if mood == 'upbeat' else 90
    TPB = 480; bar = TPB * 4
    bars = int(seconds * bpm / 60 / 4) + 2
    mid = mido.MidiFile(ticks_per_beat=TPB)
    tempo = mido.MidiTrack(); tempo.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm), time=0)); mid.tracks.append(tempo)

    def track(ch, prog, vol):
        t = mido.MidiTrack(); mid.tracks.append(t)
        if ch != 9:
            t.append(mido.Message('program_change', channel=ch, program=prog, time=0))
        t.append(mido.Message('control_change', channel=ch, control=7, value=vol, time=0))
        t.append(mido.Message('control_change', channel=ch, control=91, value=60, time=0))
        return t

    def put(tr, ev):
        ms = []
        for s, d, n, v, ch in ev:
            ms += [(s, 1, mido.Message('note_on', channel=ch, note=n, velocity=v)),
                   (s + d, 0, mido.Message('note_off', channel=ch, note=n, velocity=0))]
        ms.sort(key=lambda x: (x[0], x[1])); last = 0
        for s, _, m in ms:
            m.time = s - last; last = s; tr.append(m)
    D = 50
    prog = [[D, D + 7, D + 12, D + 16], [D - 2, D + 5, D + 10, D + 14], [D - 5, D + 2, D + 7, D + 10], [D - 3, D + 4, D + 9, D + 12]]
    pad, pl, ba, dr = track(0, 89, 55), track(1, 24, 95), track(2, 33, 88), track(9, 0, 90)
    pe, ple, bae, dre = [], [], [], []
    for b in range(bars):
        c = prog[(b // (1 if mood == 'upbeat' else 2)) % 4]; s = b * bar
        for n in c:
            pe.append((s, bar, n + 12, 48, 0))
        if mood == 'upbeat':
            for k in range(4):
                bae.append((s + k * TPB, TPB // 2, c[0] - 12 + (7 if k == 2 else 0), 92, 2))
            pat = [0, 4, 7, 12, 13, 12, 7, 4] if b % 2 == 0 else [12, 8, 7, 5, 4, 1, 0, 4]
            for i, iv in enumerate(pat):
                ple.append((s + i * TPB // 2, TPB // 2, D + 12 + iv, random.randint(78, 98), 1))
            for pos, n, v in [(0, 61, 100), (.5, 60, 55), (1, 60, 80), (1.5, 61, 90), (2, 61, 100), (2.5, 60, 55), (3, 60, 85), (3.5, 60, 70)]:
                dre.append((s + int(pos * TPB), TPB // 4, n, v, 9))
            dre.append((s, TPB // 4, 42, 50, 9))
        else:
            bae.append((s, int(TPB * 1.5), c[0] - 12, 85, 2))
            if b >= 1:
                pat = [0, 4, 7, 12, 7, 4, 8, 7] if b % 4 < 2 else [12, 10, 8, 7, 5, 4, 1, 0]
                for i, iv in enumerate(pat):
                    ple.append((s + i * TPB // 2, TPB // 2, D + 12 + iv, random.randint(60, 85), 1))
            if b >= 2:
                for pos, n, v in [(0, 61, 90), (1, 60, 60), (1.5, 60, 55), (2, 61, 85), (3, 60, 65)]:
                    dre.append((s + int(pos * TPB), TPB // 4, n, v, 9))
    put(pad, pe); put(pl, ple); put(ba, bae); put(dr, dre)
    mid_path = out_wav + '.mid'; mid.save(mid_path)
    subprocess.run(['fluidsynth', '-ni', '-g', '0.8', '-r', '48000', '-F', out_wav, '/usr/share/sounds/sf2/FluidR3_GM.sf2', mid_path],
                   check=True, capture_output=True)
    os.remove(mid_path)


SFX_DIR = os.path.join(ENGINE, 'sfx')


def sfx():
    """Create the small sound effects once (whoosh, pop, tap, shimmer, impact)."""
    os.makedirs(SFX_DIR, exist_ok=True)
    recipes = {
        'whoosh': 'synth 0.7 pinknoise fade q 0.25 0.7 0.4 sinc 600-5000 gain -14',
        'pop': 'synth 0.09 sine 1300-650 fade q 0.002 0.09 0.07 gain -15',
        'tap': 'synth 0.05 sine 2400 fade q 0.001 0.05 0.045 gain -12',
        'shimmer': 'synth 2.2 sine 1760 sine 2637 fade q 0.05 2.2 1.8 tremolo 9 40 gain -24',
        'impact': 'synth 0.5 sine 90-40 fade q 0.005 0.5 0.45 overdrive 8 gain -10',
    }
    for k, r in recipes.items():
        p = os.path.join(SFX_DIR, k + '.wav')
        if not os.path.exists(p):
            subprocess.run(['sox', '-n', '-r', '48000', '-c', '2', p] + r.split(), check=True)
    return {k: os.path.join(SFX_DIR, k + '.wav') for k in recipes}


def mix(total, voices, out_wav, music_wav=None, music_vol=0.45, effects=()):
    """voices: [(mp3, start_s)], effects: [(wav, start_s)]. Music is ducked under the voice. Loudness -15 LUFS."""
    inp, flt = [], []
    def add(path, at, label):
        n = len(inp) // 2
        inp.extend(['-i', path]); ms = int(at * 1000)
        flt.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[{label}{n}]")
        return f"[{label}{n}]"
    vs = [add(p, t, 'v') for p, t in voices]
    fx = [add(p, t, 's') for p, t in effects]
    m = add(music_wav, 0, 'm') if music_wav else None
    f = flt[:]
    f.append(f"{''.join(vs)}amix=inputs={len(vs)}:normalize=0,volume=1.35,apad=whole_dur={total},asplit=2[voice][key]")
    outs = ['[voice]']
    if m:
        f.append(f"{m}atrim=0:{total},volume={music_vol},afade=t=in:d=0.8,afade=t=out:st={max(0, total - 2)}:d=2[mus]")
        f.append("[mus][key]sidechaincompress=threshold=0.04:ratio=6:attack=40:release=450[duck]")
        outs.append('[duck]')
    else:
        f.append('[key]anullsink')
    if fx:
        f.append(f"{''.join(fx)}amix=inputs={len(fx)}:normalize=0,apad=whole_dur={total}[fx]")
        outs.append('[fx]')
    f.append(f"{''.join(outs)}amix=inputs={len(outs)}:normalize=0,atrim=0:{total},loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[out]")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inp, '-filter_complex', ';'.join(f), '-map', '[out]',
                    '-c:a', 'pcm_s16le', out_wav], check=True)

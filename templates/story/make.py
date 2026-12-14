#!/usr/bin/env python3
"""Cinematic food story reel (1080x1920): full-screen photos, slow camera moves, rising steam, narrated story.
usage:  python3 make.py CONFIG.json [--preview]     -> <name>.mp4 (+ .srt) next to the config
Scenes:
  {"type":"story", "text":"line one|line *two*", "image":"optional.jpg" (shown blurred/dim), "say":"optional"}
  {"type":"dish", "image":"dish.jpg", "name":"اسم الطبق", "say":"narration",
   "focus":[x,y], "focus2":[x,y], "zoom":[1.0,1.15], "steam":[[x,y],...]}   x,y = 0..1 of the photo
  {"type":"end", "slogan":"...", "button":"اطلب الآن", "say":"...", "lines":[["📞","..."],["📸","@..."]]}
Top level: "name", "voice" (fahed), "rate", "logo", "music" (calm|upbeat), "music_vol".
"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import studio


def main():
    cfg_path = os.path.abspath(sys.argv[1]); preview = '--preview' in sys.argv
    cfg = json.load(open(cfg_path)); base = os.path.dirname(cfg_path)
    name = cfg.get('name', 'story'); work = os.path.join(base, name + '_work'); os.makedirs(work, exist_ok=True)
    P = lambda p: p if os.path.isabs(p) else os.path.abspath(os.path.join(base, p))
    voice, rate = cfg.get('voice', 'fahed'), cfg.get('rate', '+0%')
    fx = studio.sfx(); scenes, voices, effects, words_all = [], [], [], []
    t = 0.0; n_dish = 0
    for i, s in enumerate(cfg['scenes']):
        s = dict(s); typ = s['type']
        if s.get('image'): s['image'] = P(s['image'])
        speech = (s.get('say') or s.get('text', '').replace('|', ' ').replace('*', '')).replace('…', '،')
        mp3 = os.path.join(work, f'v{i}.mp3')
        dur_v, words = studio.say(speech, mp3, voice=voice, rate=rate)
        lead = {'story': 0.3, 'dish': 0.5, 'end': 0.6}[typ]
        dur = max({'story': 2.5, 'dish': 3.4, 'end': 5.0}[typ], lead + dur_v + {'story': 0.1, 'dish': 0.2, 'end': 1.2}[typ])
        for w in words: w['t'] += t + lead; w['e'] += t + lead
        voices.append((mp3, t + lead)); words_all.append((typ, words))
        s.update(start=t, dur=dur)
        if typ == 'story':
            disp = [ln.split() for ln in s['text'].split('|')]; flat = [w for ln in disp for w in ln]
            times = [w['t'] for w in words]
            if len(times) != len(flat): times = [t + lead + k * dur_v / max(1, len(flat)) for k in range(len(flat))]
            k = 0; lines = []
            for ln in disp:
                row = []
                for w in ln: row.append({'w': w.replace('*', ''), 'em': '*' in w, 't': times[k]}); k += 1
                lines.append(row)
            size = 96 if max(len(' '.join(x['w'] for x in r)) for r in lines) < 16 else 78
            lh = int(size * 1.6); s.update(lines=lines, size=size, lh=lh, top=int(900 - len(lines) * lh / 2))
            if s.get('image'): s.setdefault('blur', 18); s.setdefault('dim', .4)
        elif typ == 'dish':
            n_dish += 1; s.setdefault('num', f'{n_dish:02d}')
            effects.append((fx['whoosh'], t - 0.5))
        elif typ == 'end':
            effects += [(fx['whoosh'], t - 0.5), (fx['shimmer'], t + 1.0)]
        scenes.append(s); t += dur
    total = round(t + 0.4, 2)
    caps = []
    for typ, ws in words_all:
        if typ != 'dish': continue
        line = []
        for k, w in enumerate(ws):
            line.append(w); nxt = ws[k + 1] if k + 1 < len(ws) else None
            if len(line) >= 5 or w['w'][-1:] in '،.!؟' or not nxt or nxt['t'] - w['e'] > 0.35 or len(' '.join(x['w'] for x in line)) > 26:
                caps.append({'words': line, 'start': line[0]['t'] - 0.1, 'end': line[-1]['e'] + 0.6}); line = []
    for a, b in zip(caps, caps[1:]): a['end'] = min(a['end'], b['start'] - 0.02)
    data = dict(total=total, logo=P(cfg['logo']) if cfg.get('logo') else '', scenes=scenes, caps=caps)
    json.dump(data, open(os.path.join(work, 'data.json'), 'w'), ensure_ascii=False, indent=1)
    render = os.path.join(HERE, '..', 'engine', 'render.js'); page = os.path.join(HERE, 'story.html')
    if preview:
        ts = [f"{s['start'] + min(s['dur'] - .3, 2.2):.2f}" for s in scenes]
        subprocess.run(['node', render, page, os.path.join(work, 'data.json'), '--preview', os.path.join(work, 'preview'), *ts], check=True)
        print('preview stills in', os.path.join(work, 'preview')); return
    music = os.path.join(work, 'music.wav')
    if not os.path.exists(music): studio.music(total + 2, music, cfg.get('music', 'calm'))
    studio.mix(total, voices, os.path.join(work, 'mix.wav'), music_wav=music, music_vol=cfg.get('music_vol', 0.5), effects=effects)
    silent = os.path.join(work, 'video.mp4')
    subprocess.run(['node', render, page, os.path.join(work, 'data.json'), silent], check=True)
    out = os.path.join(base, name + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', os.path.join(work, 'mix.wav'), '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], check=True)
    def ts_(x): return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round((x % 1) * 1000)) % 1000:03d}"
    with open(os.path.join(base, name + '.srt'), 'w') as o:
        for k, c in enumerate(caps, 1): o.write(f"{k}\n{ts_(c['start'])} --> {ts_(c['end'])}\n{' '.join(w['w'] for w in c['words'])}\n\n")
    print(out, f'({total:.1f}s)')


if __name__ == '__main__':
    main()

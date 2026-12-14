#!/usr/bin/env python3
"""Promo reel (Reels/TikTok, 1080x1920) from a JSON config.
usage:  python3 make.py CONFIG.json [--preview]      -> output next to the config: <name>.mp4 (+ .srt)
Scenes:
  {"type":"hook", "text":"جوعان؟|عندنا *الحل*!"}        '|' = new line, *word* = gold word. Spoken as written.
  {"type":"product", "image":"dish.jpg", "name":"...", "desc":"...", "price":"3.00" (optional: no badge), "currency":"د.أ",
   "say":"what the voice says", "price_word":"بثلاثة"}       background is removed automatically
  {"type":"cta", "button":"اطلب الآن", "say":"...", "lines":[["📞","06 534 9797"],["📸","@name"]]}
Top level: "name", "voice" (default fahed), "rate", "brand": {"logo", "theme": gold|red|green|blue or colours}
"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import studio

THEMES = {
    'gold':  dict(bg1='#3a2410', bg2='#120a04', accent='#F4B740', hi='#FFE7A3', deep='#C9811C', glow='rgba(255,180,60,.55)', ink='#2A1606', particle='255,200,110'),
    'red':   dict(bg1='#5a0f12', bg2='#1a0405', accent='#FF4D3D', hi='#FFD0A0', deep='#B3121B', glow='rgba(255,80,50,.5)', ink='#fff', particle='255,140,100'),
    'green': dict(bg1='#0f3d22', bg2='#04140a', accent='#3DDC84', hi='#D8FFE6', deep='#14864A', glow='rgba(60,220,130,.45)', ink='#04220f', particle='150,255,190'),
    'blue':  dict(bg1='#0f2a5a', bg2='#040a1a', accent='#3D8BFF', hi='#D6E6FF', deep='#1446B3', glow='rgba(60,140,255,.5)', ink='#fff', particle='140,190,255'),
}
NUMWORDS = ('دينار', 'دنانير', 'دولار', 'ريال', 'درهم', 'جنيه', 'ليرة', 'بسعر', 'فقط', 'بس')


def has_alpha(p):
    from PIL import Image
    im = Image.open(p)
    return im.mode in ('RGBA', 'LA') and im.getextrema()[-1][0] < 250


def main():
    cfg_path = os.path.abspath(sys.argv[1]); preview = '--preview' in sys.argv
    cfg = json.load(open(cfg_path)); base = os.path.dirname(cfg_path)
    name = cfg.get('name', 'promo'); work = os.path.join(base, name + '_work'); os.makedirs(work, exist_ok=True)
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    theme = dict(THEMES.get(cfg.get('brand', {}).get('theme', 'gold'), THEMES['gold'])); theme.update(cfg.get('brand', {}).get('colors', {}))
    brand = dict(theme, logo=P(cfg['brand']['logo']) if cfg.get('brand', {}).get('logo') else '')
    voice, rate = cfg.get('voice', 'fahed'), cfg.get('rate', '+0%')
    fx = studio.sfx(); scenes, voices, effects, words_all = [], [], [], []
    t = 0.0
    for i, s in enumerate(cfg['scenes']):
        s = dict(s); typ = s['type']
        speech = s.get('say') or s.get('text', '').replace('|', ' ').replace('*', '')
        mp3 = os.path.join(work, f'v{i}.mp3')
        dur_v, words = studio.say(speech, mp3, voice=voice, rate=rate)
        lead = {'hook': 0.25, 'product': 0.55, 'cta': 0.6}[typ]
        dur = max({'hook': 2.0, 'product': 3.6, 'cta': 3.8}[typ], lead + dur_v + 0.45)
        for w in words: w['t'] += t + lead; w['e'] += t + lead
        voices.append((mp3, t + lead)); words_all.append(words)
        s.update(start=t, dur=dur)
        if typ == 'hook':
            disp = [ln.split() for ln in s['text'].split('|')]
            flat = [w for ln in disp for w in ln]
            times = [w['t'] for w in words]
            if len(times) != len(flat):                       # fallback: spread evenly over the speech
                times = [t + lead + k * dur_v / max(1, len(flat)) for k in range(len(flat))]
            k = 0; lines = []
            for ln in disp:
                row = []
                for w in ln:
                    em = bool(re.search(r'\*[^*]+\*', w))          # *word* (punctuation may follow)
                    row.append({'w': w.replace('*', ''), 'em': em, 't': times[k]}); k += 1
                lines.append(row)
            size = 150 if max(len(' '.join(x['w'] for x in r)) for r in lines) < 12 else 118
            s.update(lines=lines, size=size, lh=int(size * 1.35), top=int(960 - len(lines) * size * 1.35 / 2),
                     shake=(lines[-1][-1]['t'] - t + 0.2))
            if i > 0: effects.append((fx['whoosh'], t - 0.2))
            for row in lines:
                for w in row: effects.append((fx['pop'], w['t']))
        elif typ == 'product':
            img = P(s['image']); out = os.path.join(work, f'cut{i}.png')
            if has_alpha(img): out = img
            elif not os.path.exists(out): subprocess.run(['removebg', img, out], check=True, capture_output=True)
            from PIL import Image
            w_, h_ = Image.open(out).size
            s['image'] = out; s['imgTop'] = int(780 - 900 * h_ / w_ / 2)
            pw = s.get('price_word'); at = None
            for w in words:
                if (pw and pw in w['w']) or (not pw and (re.search(r'\d', w['w']) or any(n in w['w'] for n in NUMWORDS))):
                    at = w['t']; break
            s['priceAt'] = at if at is not None else t + dur * 0.45
            effects += [(fx['whoosh'], t - 0.2), (fx['impact'], t + 0.45)] + ([(fx['pop'], s['priceAt'])] if s.get('price') else [])
        elif typ == 'cta':
            s.setdefault('lines', []); effects += [(fx['whoosh'], t - 0.2), (fx['shimmer'], t + 0.5)]
        scenes.append(s); t += dur
    total = round(t + 0.6, 2)
    caps = []
    for ws in words_all:
        line = []
        for k, w in enumerate(ws):
            line.append(w); nxt = ws[k + 1] if k + 1 < len(ws) else None
            if len(line) >= 4 or not nxt or nxt['t'] - w['e'] > 0.3 or len(' '.join(x['w'] for x in line)) > 22:
                caps.append({'words': line, 'start': line[0]['t'] - 0.1, 'end': line[-1]['e'] + 0.5}); line = []
    for a, b in zip(caps, caps[1:]): a['end'] = min(a['end'], b['start'] - 0.02)
    data = dict(total=total, brand=brand, scenes=scenes, caps=caps)
    json.dump(data, open(os.path.join(work, 'data.json'), 'w'), ensure_ascii=False, indent=1)
    render = os.path.join(HERE, '..', 'engine', 'render.js'); page = os.path.join(HERE, 'promo.html')
    if preview:
        ts = [f"{s['start'] + min(s['dur'] - .4, 1.6):.2f}" for s in scenes]
        subprocess.run(['node', render, page, os.path.join(work, 'data.json'), '--preview', os.path.join(work, 'preview'), *ts], check=True)
        print('preview stills in', os.path.join(work, 'preview')); return
    music = os.path.join(work, 'music.wav')
    if not os.path.exists(music): studio.music(total + 2, music, cfg.get('music', 'upbeat'))
    studio.mix(total, voices, os.path.join(work, 'mix.wav'), music_wav=music, music_vol=0.5, effects=effects)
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

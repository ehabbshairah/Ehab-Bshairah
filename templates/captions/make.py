#!/usr/bin/env python3
"""Animated captions burned onto your own video (any size: vertical, square, landscape).
usage: python3 make.py VIDEO [--style pop|box] [--lang ar] [--color #FFD34D] [--pos 0.18] [--size 5]
                             [--fix "wrong=right" ...] [--preview]
  pop  = big words appearing one by one (TikTok style)      box = karaoke line in a dark panel
  --fix  corrects words Whisper got wrong (also saved for next time in captions_fixes.txt next to the video)
Output: VIDEO_captions.mp4 and VIDEO.srt next to the input. Original audio is kept untouched.
"""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, '..', 'engine', 'render.js')


def probe(v):
    o = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height,r_frame_rate:format=duration', '-of', 'json', v],
                                  capture_output=True, text=True, check=True).stdout)
    s = o['streams'][0]; n, d = s['r_frame_rate'].split('/')
    return s['width'], s['height'], float(o['format']['duration']), round(int(n) / int(d))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--style', default='pop', choices=['pop', 'box'])
    ap.add_argument('--lang', default='ar'); ap.add_argument('--color', default='#FFD34D'); ap.add_argument('--pos', type=float)
    ap.add_argument('--size', type=float); ap.add_argument('--fix', action='append', default=[]); ap.add_argument('--preview', action='store_true')
    a = ap.parse_args()
    v = os.path.abspath(a.video); base = os.path.splitext(v)[0]; work = base + '_capwork'; os.makedirs(work, exist_ok=True)
    W, H, dur, fps = probe(v)
    wav = os.path.join(work, 'speech.wav')
    if not os.path.exists(os.path.join(work, 'speech.words.json')):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', v, '-vn', '-ac', '1', '-ar', '16000', wav], check=True)
        subprocess.run(['transcribe', wav, a.lang], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    words = json.load(open(os.path.join(work, 'speech.words.json')))
    # corrections: CLI --fix plus a saved list next to the video
    fixfile = os.path.join(os.path.dirname(v), 'captions_fixes.txt'); fixes = {}
    if os.path.exists(fixfile):
        for ln in open(fixfile, encoding='utf-8'):
            if '=' in ln: k, val = ln.strip().split('=', 1); fixes[k.strip()] = val.strip()
    for f in a.fix:
        k, val = f.split('=', 1); fixes[k.strip()] = val.strip()
    if a.fix:
        open(fixfile, 'w', encoding='utf-8').write(''.join(f'{k} = {val}\n' for k, val in fixes.items()))
    for w in words: w['w'] = fixes.get(w['w'], w['w'])
    per = 3 if a.style == 'pop' else 5; maxc = 16 if a.style == 'pop' else 28
    lines, line = [], []
    for i, w in enumerate(words):
        line.append(w); nxt = words[i + 1] if i + 1 < len(words) else None
        if not nxt or len(line) >= per or nxt['t'] - w['e'] > 0.35 or len(' '.join(x['w'] for x in line)) > maxc:
            lines.append({'words': line, 'start': max(0.0, line[0]['t'] - 0.08), 'end': line[-1]['e'] + 0.35}); line = []
    for x, y in zip(lines, lines[1:]): x['end'] = min(x['end'], y['start'] - 0.01)
    portrait = H > W
    data = dict(width=W, height=H, total=dur, fps=fps, style=a.style, color=a.color, lines=lines,
                position=a.pos if a.pos is not None else (0.2 if portrait else 0.08),
                size=a.size if a.size else (5.2 if portrait else 3.0))
    dj = os.path.join(work, 'data.json'); json.dump(data, open(dj, 'w'), ensure_ascii=False)
    with open(base + '.srt', 'w') as o:
        ts = lambda x: f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round((x % 1) * 1000)) % 1000:03d}"
        for k, l in enumerate(lines, 1): o.write(f"{k}\n{ts(l['start'])} --> {ts(l['end'])}\n{' '.join(w['w'] for w in l['words'])}\n\n")
    page = os.path.join(HERE, 'captions.html')
    if a.preview:
        ts_ = [f"{l['words'][-1]['t'] + 0.15:.2f}" for l in lines[:6]]
        subprocess.run(['node', RENDER, page, dj, '--alpha', '--preview', os.path.join(work, 'preview'), *ts_], check=True)
        for t in ts_:
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', t, '-i', v, '-i', os.path.join(work, 'preview', f't_{t}.png'),
                            '-filter_complex', 'overlay', '-frames:v', '1', os.path.join(work, 'preview', f'c_{t}.png')], check=True)
        print('preview in', os.path.join(work, 'preview')); return
    ov = os.path.join(work, 'captions.mov')
    subprocess.run(['node', RENDER, page, dj, ov, '--alpha', '--fps', str(fps)], check=True)
    out = base + '_captions.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', v, '-i', ov, '-filter_complex', '[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[v]',
                    '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-c:a', 'copy', '-movflags', '+faststart', out], check=True)
    print(out)


if __name__ == '__main__':
    main()

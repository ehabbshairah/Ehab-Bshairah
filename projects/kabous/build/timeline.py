# Lay narration segments on a timeline, group by scene -> timeline.json (scenes, lines, words)
import json
V = json.load(open('voice.json'))
GAP = {'title': 1.6, 'home': 1.0}
t = 1.2; lines = []; scenes = []
prev = None
for s in V:
    if s['scene'] != prev:
        t += 0.9 if prev else 0
        scenes.append(dict(id=s['scene'], t=round(t - (0.5 if prev else 1.2), 3)))
        prev = s['scene']
    lines.append(dict(t=round(t, 3), e=round(t + s['dur'], 3), voice=s['voice'], mp3=s['mp3'], text=s['text'],
                      words=[dict(w=w['w'], t=round(t + w['t'], 3), e=round(t + w['e'], 3)) for w in s['words']]))
    t += s['dur'] + GAP.get(s['scene'], 0.45)
import re
DI = re.compile('[\u064B-\u0652\u0670]')
for l in lines:
    tok = DI.sub('', l['text']).split()
    if len(tok) == len(l['words']):
        for w, tk in zip(l['words'], tok): w['d'] = tk
for a, b in zip(scenes, scenes[1:] + [None]):
    a['e'] = b['t'] if b else round(t + 1.0, 3)
end_card = scenes[-1]['e']
total = round(end_card + 5.0, 3)
scenes.append(dict(id='end', t=end_card, e=total))
json.dump(dict(total=total, width=1080, height=1920, fps=30, scenes=scenes, lines=lines),
          open('timeline.json', 'w'), ensure_ascii=False)
for s in scenes: print(s['id'], s['t'], s['e'], round(s['e'] - s['t'], 1))
print('total', total)

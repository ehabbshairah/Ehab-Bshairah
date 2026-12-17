import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../templates/engine'))
import studio
from script import SEG
os.makedirs('voice', exist_ok=True)
out = []
for i, (scene, v, text) in enumerate(SEG):
    mp3 = f'voice/{i:02d}.mp3'
    rate, pitch = ('-8%', '-4Hz') if v == 'fahed' else ('-6%', '+0Hz')
    if v.endswith('SanaNeural'): rate, pitch = '-12%', '-2Hz'
    dur, words = studio.say(text, mp3, voice=v, rate=rate, pitch=pitch)
    out.append(dict(i=i, scene=scene, voice=v, text=text, mp3=mp3, dur=dur, words=words))
    print(i, scene, round(dur, 2), len(words))
json.dump(out, open('voice.json', 'w'), ensure_ascii=False, indent=1)

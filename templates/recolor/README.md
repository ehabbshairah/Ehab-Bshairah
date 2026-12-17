# recolor — change clothes to black in a video (person mask + colour key)
1. `ffmpeg -i IN.mp4 frames/%04d.png`
2. `/opt/rembg/bin/python templates/recolor/process.py frames masks out` (u2net_human_seg mask, smoothed over 3 frames; ~1 s/frame on CPU)
   recolor.py: inside the mask, grey (low saturation) and blue (jeans) pixels -> near black keeping texture. Skin, hair, yellow earmuffs untouched.
   Tune `grey`/`blue` thresholds in recolor.py for other clothes colours.
3. Encode + grade + music (keep original audio):
   ffmpeg -framerate 30 -i out/%04d.png -i IN.mp4 -i music.wav -filter_complex "[0:v]eq=contrast=1.06:saturation=1.08:gamma=0.98,scale=1080:1920:flags=lanczos,unsharp=5:5:0.8:5:5:0,format=yuv420p[v];[1:a]aresample=48000[o];[2:a]volume=0.55[m];[o][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 17 -c:a aac OUT.mp4
Music: `python3 templates/engine/chill.py SECONDS music.wav` (calm lo-fi).
Example: projects/range/output/range-black.mp4 (shooting range, grey sweater + jeans -> black).

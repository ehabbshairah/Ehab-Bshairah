# cinefx — cinematic edit of the user's own clip (keeps original audio)
1. Shots/hits from audio: peaks > median+20 dB with a fast rise, ≥0.15 s apart → shots.json (see projects/range example times).
2. `python3 templates/cinefx/fx.py frames/ fxout/ shots.json` — slow push-in, zoom punch + shake + flash on each shot,
   fade in/out, output 1080x1920 (~0.5 s/frame).
3. Grade + music + low impact under each shot:
   curves S, colorbalance (cool shadows / warm highlights), saturation 1.12, unsharp, vignette, light grain;
   music `templates/engine/chill.py`, volume 0.55 under the original audio; studio.sfx()['impact'] at 0.6 per shot.
   Encode crf 21 + hqdn3d (heavy grain makes files huge: crf 17 + grain = 180 MB for 24 s).
Example: projects/range/output/range-cinematic.mp4. User preferred natural clothes over the black recolor (templates/recolor).

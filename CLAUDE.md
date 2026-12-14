# Video Studio — instructions for Claude

The user makes marketing and tutorial videos (Arabic). Reply in Arabic, Levantine dialect, short and clear.

## Setup at the start of a session
- Run `bash ehab-bshairah/install.sh` if `arvoice` or `tashkeel` is missing (the environment setup script normally does it).
- System tools come from the environment setup script: ffmpeg, blender, melt, synfig, inkscape, sox, fluidsynth,
  espeak-ng, manim, moviepy, remotion, Arabic fonts (Noto Naskh, Amiri, KACST).
- Chromium + Playwright are preinstalled (`require('playwright')`).

## Voice (narration)
- Default voice: **Fahed (ar-KW-FahedNeural)** — the user's favourite. 32 Arabic Microsoft voices exist
  (samples: voices/all-arabic-voices.mp3; list: voices/arabic_voices.txt, used offline by arvoice).
- `arvoice "TEXT" [out.mp3]` → Fahed (any first argument that is not a voice name means Fahed). `arvoice VOICE "TEXT|file.txt" out.mp3 [rate] [pitch]` → also writes out.srt and out.txt.
- Microsoft voices need the proxy: edge-tts `--proxy "$HTTPS_PROXY"` with `SSL_CERT_FILE=/root/.ccr/ca-bundle.crt`
  (arvoice does this). Allowed hosts: speech.platform.bing.com, translate.google.com.
- For word timings (karaoke captions) use edge_tts.Communicate(..., boundary="WordBoundary", proxy=...) — see
  projects/jwana/build/tts.py.

## Pronunciation / tashkeel
- `tashkeel "نص"` adds diacritics with the CATT encoder-only model (best tested; Mishkal was much worse).
  It keeps punctuation, numbers, the user's own diacritics, and applies voices/tashkeel_dict.txt.
- arvoice runs tashkeel automatically (disable with NOTASHKEEL=1).
- When the user reports a mispronounced word, add a line to voices/tashkeel_dict.txt (`plain = diacritized`,
  phrases allowed) and commit it, so the fix is permanent.
- Not 100% guaranteed; never claim it is. Claude cannot listen to audio — say so when relevant.

## Video template (projects/jwana)
Vertical 1080x1920 app-tutorial video from a phone screen recording:
1. tts.py — narration per section + word timings → words.json
2. build.py — timeline: sections, retimed video pieces, highlights (src-pixel boxes), word-synced chips, captions
3. vlayer.py — retimed phone track (crop status bar, scale to 620px wide) → phone.mp4
4. overlay.html + render.js — HTML/CSS overlay rendered frame by frame with Playwright (transparent PNG → mov),
   run 4 workers in parallel: `node render.js range START END ov_N.mov`; `node render.js preview t1 t2` for checks
5. music.py (MIDI, Hijaz scale, FluidSynth) + audio.py (voice + ducked music + sfx, loudnorm -15 LUFS) → mix.wav
6. compose.sh → output/
Style: dark brown/gold theme, Cairo font, gold highlight boxes with spotlight dim, tap finger, karaoke captions.
Always check rendered frames visually before sending.

## Projects
- jwana: Jwana restaurant digital menu guide (83 s). Phone 06 534 9797, Instagram @jwana.restaurant,
  slogan "جوانا عايش جوانا". 9 languages in the menu.

## Saving work
The container is temporary. Commit and push finished work (scripts, dictionary, final videos) to this repo.

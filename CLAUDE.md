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
- **nutq** (nutq/, see nutq/README.md) is the pronunciation engine used by arvoice and studio.say(): normalizes numbers/prices,
  applies nutq/lexicon.tsv (user corrections + Jordanian words + brands/food), diacritizes with CATT, checks each word with
  CAMeL Tools (calima-msa + BERT MSA) and sends doubtful words bare, strips case endings. Venv /opt/camel, models: nutq/models.sh.
- User reports a mispronounced word → `nutq-fix WORD "spoken form" "sentence" [jo|msa|food|brand]` and commit nutq/lexicon.tsv.
  (voices/tashkeel_dict.txt is only the fallback when nutq is missing.)
- Measure, don't guess: nutq/bench.py (text) and nutq/listen.py --ab (real audio → phoneme recognizer). Result 2026-12-15:
  nutq PER 0.363 vs old CATT 0.421 (hand-diacritized reference 0.372).
- edge-tts accepts NO custom SSML. Dialect (Jordanian) text is read poorly by Fahed whatever the diacritics; ar-JO-TaimNeural is
  slightly better on dialect. Prefer light MSA in scripts, or ask the user.
- `tashkeel "نص"` adds diacritics with the CATT encoder-only model (best tested; Mishkal was much worse).
  It keeps punctuation, numbers, the user's own diacritics, and applies voices/tashkeel_dict.txt.
- arvoice runs tashkeel automatically (disable with NOTASHKEEL=1).
- When the user reports a mispronounced word, add a line to voices/tashkeel_dict.txt (`plain = diacritized`,
  phrases allowed) and commit it, so the fix is permanent.
- Not 100% guaranteed; never claim it is. Claude cannot listen to audio — say so when relevant.

## Image & speech tools (installed by install.sh)
- `removebg IN [OUT.png]` (or a folder) — background removal, rembg isnet-general-use. Very good on food photos.
- `upscale IN [OUT] [2|3|4]` — Real-ESRGAN on CPU (Vulkan llvmpipe). Slow: ~1 min for a 250x190 photo at 4x.
  Use for single photos, never for whole videos.
- `transcribe FILE [lang]` — Whisper large-v3-turbo (faster-whisper, int8 CPU) → FILE.srt/.txt/.words.json.
  ~30 s of speech in ~12 s. Decode audio with ffmpeg (the bundled PyAV is incompatible).
- `checkvoice AUDIO "script"` — Whisper listens and lists words that differ from the script.
  Reliable for normal MSA; NOT reliable for food names / dialect / brand words: Whisper hears «المنقيش» for
  «المناقيش» and «الشاورنه» for «الشاورما» from every voice. Treat those flags as hints; confirm with the user.
- rembg and Whisper live in their own venvs (/opt/rembg, /opt/whisper): rembg needs Pillow 13, moviepy needs <12.
- Network: Hugging Face hosts are allowed in the ehab-bshairah environment (huggingface.co, us.aws.cdn.hf.co,
  cas-server.xethub.hf.co, cas-bridge.xethub.hf.co, cdn-lfs.hf.co).

## Templates (templates/) — prefer these for new videos
- engine/render.js — any HTML page with window.setData(d)/window.render(t) → video. 4 parallel Chromium workers.
  `node render.js PAGE DATA.json OUT.mp4 [--alpha → .mov] [--fps N]`, `--preview DIR t1 t2…` for stills.
  Page gotcha: anything wider than the page (rays, big scaled cards) shifts RTL screenshots sideways — wrap it in an
  `overflow:hidden` container. Gold gradient text needs bottom padding or the dots under ي are clipped.
- engine/studio.py — say() narration + word timings (auto tashkeel), music(seconds, mood upbeat|calm), sfx(), mix().
- promo/ — Reels/TikTok promo from JSON (hook / product / cta scenes). Product photos get removebg automatically.
  `python3 templates/promo/make.py CONFIG.json [--preview]`. Example: templates/promo/example/jwana-offer.json
  (28 s, renders in ~1.5 min). Themes: gold, red, green, blue. Video length follows the spoken text: shorter "say" → shorter video.
- story/ — cinematic food story reel: full-screen photos, slow camera moves, rising steam, narrated story, logo outro.
  `python3 templates/story/make.py CONFIG.json [--preview]`. Example: projects/jwana/reel-menu/jwana-story.json (52 s, ~3 min render).
  Per dish: focus/focus2/zoom (camera), steam points (0..1 of the photo), steamStrength (raise on bright photos).
  The user prefers this style over promo/ for food. NEVER invent dish names — ask the user for the menu names.
- captions/ — animated captions on the user's own video (any size). Whisper → words.
  `python3 templates/captions/make.py VIDEO [--style pop|box] [--fix "wrong=right"] [--preview]`
  Fixes are saved in captions_fixes.txt next to the video. Keeps original audio.
- Always run --preview and look at the stills before the full render.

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
- jwana: Jwana restaurant digital menu guide (83 s) + promo reel output/jwana-offer.mp4 (28 s) + story reel output/jwana-story.mp4 (52 s,
  7 dishes: ايطالي دجاج، بيتزا الخضار، شاورما لحم، مطبقات، بيتزا زنجر، بيتزا دجاج، وجبة زنجر). HD logo: assets/logo-hd.png.
  Dish photos (upscaled 4x): projects/jwana/assets/{shawarma,zinger,fajita}.png. Phone 06 534 9797, Instagram @jwana.restaurant,
  slogan "جوانا عايش جوانا". 9 languages in the menu.

## Saving work
The container is temporary. Commit and push finished work (scripts, dictionary, final videos) to this repo.

## Status / handoff (last updated 2026-12-14)
- Repo: github.com/ehabbshairah/ehab-bshairah (private). Environment: **ehab-bshairah** (setup script + HF hosts +
  voice hosts). The old Default environment has no setup script any more (only the two voice hosts).
- Start new chats with environment "ehab-bshairah" + this repo. The setup script had not yet been proven in a fresh
  session at handoff: if tools are missing, run install.sh and check `which arvoice tashkeel removebg transcribe ffmpeg blender`.
- First use downloads models on demand: Whisper large-v3-turbo (~1.6 GB), rembg isnet (~180 MB), tashkeel ONNX.
- Delivered: Jwana menu guide (83 s), Jwana promo reel (28 s), story reel (50 s, re-voiced with nutq), promo + story + captions
  templates, nutq pronunciation engine, all in this repo.
- Open items:
  - The user hasn't confirmed how Fahed says «جوانا» (dictionary: جْوانا). Ask if unsure.
  - checkvoice flags «المناقيش» / «الشاورما» — Whisper artifacts, not proven mispronunciations.
  - Ideas offered, not done: landscape YouTube version, 30 s ad, English version of the Jwana video; menu/price-list
    template; branded intro/outro; ElevenLabs/voice cloning (needs an API key via request_credential);
    stock footage (Pexels/Pixabay need network hosts allowed).

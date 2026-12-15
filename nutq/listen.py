#!/opt/camel/bin/python3
"""listen — measure how the voice actually pronounced a text, vowels included.

A phoneme recognizer (wav2vec2 xlsr-53 espeak, Apache-2.0) turns the audio into sounds (IPA). The expected sounds come
from a fully diacritized reference via a small Arabic G2P. Both are reduced to a broad alphabet (a i u + consonant
classes) so recognizer noise matters less, then compared: PER = phoneme error rate, VER = vowel error rate.
Numbers are only meaningful as comparisons between variants of the same sentences.

usage:  listen.py AUDIO "reference diacritized text"        -> PER / VER and both sound strings
        listen.py --ab                                    -> A/B test of text preparations on tests/gold.tsv
"""
import os, re, sys, json, subprocess, warnings, tempfile
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.environ.get('NUTQ_PHONEME_MODEL', '/opt/models/w2v-phoneme')
DIAC = re.compile('[ً-ْٰ]')

# ------------------------------------------------------------------ G2P (diacritized Arabic -> broad sounds)
CONS = {'ب': 'b', 'ت': 't', 'ث': 'T', 'ج': 'j', 'ح': 'H', 'خ': 'x', 'د': 'd', 'ذ': 'D', 'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 'S',
        'ص': 's', 'ض': 'd', 'ط': 't', 'ظ': 'D', 'ع': 'E', 'غ': 'G', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n',
        'ه': 'h', 'و': 'w', 'ي': 'y', 'ء': '?', 'أ': '?', 'إ': '?', 'ؤ': '?', 'ئ': '?', 'ة': 't', 'ڤ': 'f', 'پ': 'b', 'گ': 'g', 'چ': 'S'}
SUN = set('تثدذرزسشصضطظلن')
V = {'َ': 'a', 'ِ': 'i', 'ُ': 'u', 'ً': 'a', 'ٍ': 'i', 'ٌ': 'u'}


def g2p_word(w, first):
    L = []
    for ch in w:
        if DIAC.match(ch) and L: L[-1][1] += ch
        elif not DIAC.match(ch): L.append([ch, ''])
    out = []; n = len(L)
    # pausal reading: no final short vowel / tanween; final ة -> silent (pausal «a» stays from the preceding fatha)
    if n and L[-1][0] != 'ا': L[-1][1] = L[-1][1].replace('َ', '').replace('ِ', '').replace('ُ', '').translate({0x64B: None, 0x64C: None, 0x64D: None})
    i = 0
    while i < n:
        c, m = L[i]
        if c == 'ا' and i == 0:                                    # hamzat wasl / al-
            if not first:
                if n > 1 and L[1][0] == 'ل': out.append('a')       # connected «al-» after a pausal word
                i += 1; continue
            out.append('?'); out.append('a' if (n > 1 and L[1][0] == 'ل') else 'i'); i += 1; continue
        if c == 'ل' and i == 1 and L[0][0] == 'ا' and n > 2 and L[2][0] in SUN: i += 1; continue   # sun letter
        if c == 'آ': out += ['?', 'a', 'a']; i += 1; continue
        if c in 'اى':
            if out and out[-1] in 'aiu': out.append('a')
            elif c == 'ى' and out: out.append('a')          # long a
            i += 1; continue
        if c in 'وي' and not any(k in m for k in V) and 'ّ' not in m and out and out[-1] == ('u' if c == 'و' else 'i'):
            out.append(out[-1]); i += 1; continue                  # long vowel
        if c == 'ة':
            if i < n - 1 or any(k in m for k in V): out.append('t')
            i += 1; continue
        k = CONS.get(c)
        if k:
            out.append(k)
            if 'ّ' in m or (i > 1 and L[i - 1][0] == 'ل' and L[i - 2][0] == 'ا' and c in SUN and i == 2): out.append(k)
            for d in m:
                if d in V: out.append(V[d])
        i += 1
    return out


def g2p(text):
    words = re.findall('[ء-يٱً-ْٰ]+', text)
    seq = []
    for j, w in enumerate(words): seq += g2p_word(w, j == 0)
    return seq


# ------------------------------------------------------------------ recognizer
IPA = [('dʒ', 'j'), ('tʃ', 'S'), ('ʃ', 'S'), ('ʒ', 'j'), ('θ', 'T'), ('ð', 'D'), ('ħ', 'H'), ('ʕ', 'E'), ('ʔ', '?'), ('ɣ', 'G'),
       ('χ', 'x'), ('ʁ', 'G'), ('ɡ', 'g'), ('j', 'y'), ('w', 'w'), ('q', 'q'), ('ɾ', 'r'), ('ɹ', 'r'), ('ʀ', 'r'), ('r', 'r'),
       ('æ', 'a'), ('ɑ', 'a'), ('ɐ', 'a'), ('ʌ', 'a'), ('ɛ', 'i'), ('e', 'i'), ('ɪ', 'i'), ('i', 'i'), ('y', 'i'), ('ʊ', 'u'),
       ('o', 'u'), ('ɔ', 'u'), ('u', 'u'), ('ə', 'a'), ('a', 'a'), ('ɒ', 'a')]
_m = None


def recognize(audio):
    global _m
    import torch, numpy as np
    from transformers import Wav2Vec2ForCTC
    if _m is None:
        _m = (Wav2Vec2ForCTC.from_pretrained(MODEL).eval(), {v: k for k, v in json.load(open(os.path.join(MODEL, 'vocab.json'))).items()})
    model, inv = _m
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', audio, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).copy(); x = (x - x.mean()) / (x.std() + 1e-7)
    with torch.no_grad(): ids = model(torch.from_numpy(x)[None]).logits.argmax(-1)[0].tolist()
    toks, prev = [], None
    for t in ids:
        if t != prev and t != 0: toks.append(inv.get(t, ''))
        prev = t
    return [t for t in toks if t not in ('<pad>', '<s>', '</s>', '<unk>', '|', '')]


def broad(tokens):
    out = []
    for t in tokens:
        t = t.replace('ː', '').replace('ˤ', '').replace('ˠ', '').replace('ʰ', '').replace('ˈ', '').replace('ˌ', '')
        if not t: continue
        for k, v in IPA:
            if t.startswith(k): out.append(v); t = t[len(k):]; break
        else:
            if t[0] in 'btdkfszmnlhx': out.append(t[0])
    return out


def ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def score(audio, reference):
    ref = g2p(reference); hyp = broad(recognize(audio))
    collapse = lambda s: [c for k, c in enumerate(s) if k == 0 or c != s[k - 1]]       # ignore length / gemination
    r, h = collapse(ref), collapse(hyp)
    rv, hv = [c for c in r if c in 'aiu'], [c for c in h if c in 'aiu']
    return ed(r, h) / max(1, len(r)), ed(rv, hv) / max(1, len(rv)), ''.join(r), ''.join(h)


def speak(text, out, voice='ar-KW-FahedNeural', rate='+0%'):
    env = dict(os.environ, SSL_CERT_FILE='/root/.ccr/ca-bundle.crt')
    for _ in range(3):
        if subprocess.run(['edge-tts', '--proxy', os.environ.get('HTTPS_PROXY', ''), '--voice', voice, '--text', text, f'--rate={rate}',
                           '--write-media', out], env=env, capture_output=True).returncode == 0: return out
    raise RuntimeError('tts failed')


def ab():
    sys.path.insert(0, HERE); import nutq
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(HERE, 'tests', 'gold.tsv'), encoding='utf-8') if l.strip() and not l.startswith('#')]
    variants = {
        'plain (voice decides everything)': lambda g: nutq.plain(g),
        'old: CATT full tashkeel': lambda g: subprocess.run(['tashkeel', nutq.plain(g)], capture_output=True, text=True).stdout.strip(),
        'new: nutq engine': lambda g: nutq.process(nutq.plain(g)),
        'reference text itself (upper bound)': lambda g: g,
    }
    work = tempfile.mkdtemp(prefix='listen_', dir=os.environ.get('TMPDIR'))
    res = {k: {} for k in variants}
    for i, (cat, g) in enumerate(rows):
        for k, f in variants.items():
            t = f(g); mp3 = speak(t, os.path.join(work, f'{i}_{abs(hash(k))}.mp3'))
            per, ver, r, h = score(mp3, g)
            res[k].setdefault(cat, []).append((per, ver))
            if '-v' in sys.argv: print(f'{cat} | {k[:12]:12s} | PER {per:.2f} VER {ver:.2f} | {t}\n      ref {r}\n      got {h}')
    print(f"\n{'variant':38s} {'PER':>6s} {'VER':>6s}   per category (VER)")
    for k, d in res.items():
        allv = [x for v in d.values() for x in v]
        print(f"{k:38s} {sum(p for p, _ in allv) / len(allv):6.3f} {sum(v for _, v in allv) / len(allv):6.3f}   "
              + '  '.join(f'{c}:{sum(v for _, v in xs) / len(xs):.2f}' for c, xs in d.items()))


if __name__ == '__main__':
    if '--ab' in sys.argv: ab()
    else:
        per, ver, r, h = score(sys.argv[1], sys.argv[2])
        print(f'PER {per:.3f}  VER {ver:.3f}\nexpected {r}\nheard    {h}')

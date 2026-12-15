#!/opt/camel/bin/python3
"""nutq — Arabic pronunciation engine that prepares text for the voice (edge-tts / Azure).

Pipeline for each sentence:
  1. normalize   numbers, currencies, English brand words -> spoken Arabic words
  2. lexicon     approved spellings from lexicon.tsv (user corrections, dialect words, names) — always win
  3. diacritize  CATT model, then checked word by word against the CAMeL MSA morphological analyzer:
                 a word whose vowels are not a valid reading of that word is NOT forced — it is sent bare,
                 so the voice uses its own reading instead of a wrong one
  4. endings     case endings / tanween on the last letter are removed (natural pausal reading, no «ثمانيةٌ»)

usage:  nutq "نص"            -> text for the voice
        nutq --explain "نص"  -> word-by-word table: source of each word (lexicon / model / bare) and why
        nutq file.txt
"""
import os, re, sys, io, contextlib, warnings
warnings.filterwarnings('ignore')
os.environ.setdefault('CAMELTOOLS_DATA', '/opt/camel/data')
HERE = os.path.dirname(os.path.realpath(__file__))
SECOND_OPINION = os.environ.get('NUTQ_SECOND', '1') == '1'
LEXICON = os.environ.get('NUTQ_LEXICON', os.path.join(HERE, 'lexicon.tsv'))

DIAC = re.compile('[ً-ْٰ]')
SUK, SH = 'ْ', 'ّ'
WORD = re.compile('[ء-يٱً-ْٰـ]+')


def plain(w): return DIAC.sub('', w).replace('ـ', '')


def letters(w):
    out = []
    for ch in w:
        if DIAC.match(ch) and out: out[-1][1] += ch
        elif not DIAC.match(ch): out.append([ch, ''])
    return out


def join(L): return ''.join(l + m for l, m in L)


def vow(m): return ''.join(sorted(c for c in m if c not in SUK + SH + 'ٰ'))


# ---------------------------------------------------------------- lexicon
def load_lexicon(path=LEXICON):
    """lexicon.tsv columns: word, spoken (diacritized), dialect, meaning/context, common error, note"""
    lex = {}
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            if not ln.strip() or ln.startswith('#'): continue
            c = ln.rstrip('\n').split('\t')
            if len(c) < 2 or not c[1].strip(): continue
            key = tuple(plain(c[0]).split())
            lex[key] = dict(spoken=c[1].split(), dialect=(c[2] if len(c) > 2 else ''), note=(c[5] if len(c) > 5 else ''))
    return lex


# ---------------------------------------------------------------- numbers
ONES = ['صفر', 'واحد', 'اثنين', 'ثلاثة', 'أربعة', 'خمسة', 'ستة', 'سبعة', 'ثمانية', 'تسعة', 'عشرة',
        'أحد عشر', 'اثنا عشر', 'ثلاثة عشر', 'أربعة عشر', 'خمسة عشر', 'ستة عشر', 'سبعة عشر', 'ثمانية عشر', 'تسعة عشر']
TENS = {20: 'عشرين', 30: 'ثلاثين', 40: 'أربعين', 50: 'خمسين', 60: 'ستين', 70: 'سبعين', 80: 'ثمانين', 90: 'تسعين'}
HUND = {1: 'مئة', 2: 'مئتين', 3: 'ثلاثمئة', 4: 'أربعمئة', 5: 'خمسمئة', 6: 'ستمئة', 7: 'سبعمئة', 8: 'ثمانمئة', 9: 'تسعمئة'}


def num_words(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100:
        t, o = divmod(n, 10)
        return TENS[t * 10] if o == 0 else f'{ONES[o]} و{TENS[t * 10]}'
    if n < 1000:
        h, r = divmod(n, 100)
        return HUND[h] + ('' if r == 0 else ' و' + num_words(r))
    if n < 1000000:
        th, r = divmod(n, 1000)
        head = 'ألف' if th == 1 else 'ألفين' if th == 2 else (num_words(th) + (' آلاف' if th <= 10 else ' ألف'))
        return head + ('' if r == 0 else ' و' + num_words(r))
    return str(n)


CURRENCY = {'د.أ': ('دينار', 'دنانير'), 'دينار': ('دينار', 'دنانير'), 'JD': ('دينار', 'دنانير'), 'JOD': ('دينار', 'دنانير'),
            '$': ('دولار', 'دولارات'), 'دولار': ('دولار', 'دولارات'), 'ر.س': ('ريال', 'ريالات'), 'د.إ': ('درهم', 'دراهم')}


def money(amount, cur):
    one, many = CURRENCY[cur]
    whole, _, frac = amount.partition('.')
    w = int(whole or 0); f = int((frac + '00')[:2]) if frac else 0
    def unit(n):
        if n == 1: return one
        if n == 2: return one + 'ين'
        if 3 <= n <= 10: return num_words(n) + ' ' + many
        return num_words(n) + ' ' + one
    parts = []
    if w: parts.append(unit(w))
    if f:
        sub = 'قرش' if one == 'دينار' else 'سنت'
        if one == 'دينار':      # Jordanian: 2.50 = «دينارين ونص», 0.25 = «ربع دينار»
            if f == 50: return (unit(w) + ' ونص') if w else 'نص ' + one
            if f == 25: return (unit(w) + ' وربع') if w else 'ربع ' + one
            if f == 75: return (unit(w + 1) + ' إلا ربع') if w else 'ثلاث أرباع ال' + one
            parts.append(num_words(f) + ' قرش')
        else: parts.append(num_words(f) + ' ' + sub)
    return ' و'.join(parts) if parts else 'صفر ' + one


def normalize(text):
    t = re.sub(r'(?<![\u0621-\u064A])([بلو])ـ\s*(?=\d)', r'\1', text).replace('ـ', '')
    # «2.50 د.أ», «3 JD», «$5»
    cur = '|'.join(re.escape(c) for c in sorted(CURRENCY, key=len, reverse=True))
    t = re.sub(rf'(\d+(?:\.\d+)?)\s*({cur})', lambda m: money(m.group(1), m.group(2)), t)
    t = re.sub(rf'({cur})\s*(\d+(?:\.\d+)?)', lambda m: money(m.group(2), m.group(1)), t)
    t = re.sub(r'(\d+)%', lambda m: num_words(m.group(1)) + ' بالمية', t)
    # phone-like digit groups are read digit by digit, other numbers as words
    t = re.sub(r'\b\d{5,}\b|\b0\d+\b', lambda m: ' '.join(ONES[int(d)] for d in m.group()), t)
    t = re.sub(r'\b\d+\b', lambda m: num_words(m.group()), t)
    t = t.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
    return t


# ---------------------------------------------------------------- models
_catt = _an = _bert = None


def bert(words):
    """second opinion: CAMeL BERT MSA disambiguator (context-aware choice among the analyzer's readings)"""
    global _bert
    if _bert is None:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            from camel_tools.disambig.bert import BERTUnfactoredDisambiguator
            _bert = BERTUnfactoredDisambiguator.pretrained('msa')
    with contextlib.redirect_stderr(io.StringIO()):
        res = _bert.disambiguate(words)
    return [(r.analyses[0].analysis.get('diac') if r.analyses else None) for r in res]


def catt(sentence):
    global _catt
    if _catt is None:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            from catt_tashkeel import CATTEncoderOnly
            _catt = CATTEncoderOnly()
    with contextlib.redirect_stdout(io.StringIO()):
        return _catt.do_tashkeel(sentence, verbose=False).split()


def analyzer():
    global _an
    if _an is None:
        from camel_tools.morphology.database import MorphologyDB
        from camel_tools.morphology.analyzer import Analyzer
        _an = Analyzer(MorphologyDB.builtin_db('calima-msa-r13'), backoff='NONE')
    return _an


def compatible(cand, ref):
    """every vowel/shadda of cand (excluding the last letter) agrees with the analysis ref"""
    C, R = letters(cand), letters(ref)
    if [l for l, _ in C] != [l for l, _ in R]: return False
    L = [l for l, _ in C]
    for j, ((l, cm), (_, rm)) in enumerate(zip(C[:-1], R[:-1])):
        sun = j >= 2 and L[j - 1] == 'ل' and L[j - 2] in 'اTل'     # ال + sun letter: the analyzer omits that shadda
        if (SH in cm) != (SH in rm) and not (sun and SH in cm): return False
        if vow(cm) and vow(rm) and vow(cm) != vow(rm): return False
        if SUK in cm and vow(rm) and l not in 'اوي': return False      # model says silent, the word has a vowel there
    return True


def check(word):
    """-> 'ok' (model reading is a valid analysis), 'wrong' (word known, reading invalid), 'unknown' (not MSA)"""
    an = analyzer().analyze(plain(word))
    if not an: return 'unknown', []
    diacs = [a['diac'] for a in an]
    return ('ok' if any(compatible(word, d) for d in diacs) else 'wrong'), diacs


def strip_ending(w):
    """drop vowel / tanween marks on the last letter (keep shadda): the voice reads pausal endings naturally"""
    L = letters(w)
    if not L: return w
    L[-1][1] = SH if SH in L[-1][1] else ''
    # ة with tanween / ى etc. handled the same; alif of tanween fath (ـًا) -> plain alif
    return join(L)


# ---------------------------------------------------------------- engine
def process(text, explain=False):
    lex = load_lexicon(); keys = sorted(lex, key=len, reverse=True)
    out_lines, table = [], []
    for line in text.split('\n'):
        line = normalize(line)
        spans = [(m.start(), m.end(), m.group()) for m in WORD.finditer(line)]
        if not spans: out_lines.append(line); continue
        words = [w for _, _, w in spans]; P = [plain(w) for w in words]
        model = catt(' '.join(P))
        if len(model) != len(words): model = P[:]
        second = bert(P) if SECOND_OPINION else [None] * len(P)
        res, src = [None] * len(words), [''] * len(words)
        i = 0
        while i < len(words):                                   # lexicon, longest phrase first
            for k in keys:
                if tuple(P[i:i + len(k)]) == k and len(lex[k]['spoken']) == len(k):
                    for j in range(len(k)): res[i + j] = lex[k]['spoken'][j]; src[i + j] = 'lexicon ' + (lex[k]['dialect'] or '')
                    i += len(k) - 1; break
            i += 1
        for i, w in enumerate(words):                           # lexicon word + clitic: و/ف (a), ب/ل (i), وب/ول ...
            if res[i] is not None or DIAC.search(w): continue
            for pre, spoken_pre in (('وب', 'وَبِ'), ('ول', 'وَلِ'), ('فب', 'فَبِ'), ('و', 'وَ'), ('ف', 'فَ'), ('ب', 'بِ'), ('ل', 'لِ')):
                rest = P[i][len(pre):]
                if P[i].startswith(pre) and (rest,) in lex and len(lex[(rest,)]['spoken']) == 1 and len(rest) > 1:
                    sp = lex[(rest,)]['spoken'][0]
                    if pre[-1] == 'ل' and rest.startswith('ال'): continue        # لل handled by the model
                    res[i], src[i] = spoken_pre + sp, 'lexicon+clitic'; break
        for i, w in enumerate(words):
            if res[i] is not None: continue
            if DIAC.search(w):                                  # the writer's own marks are kept as written
                res[i], src[i] = w, 'written'; continue
            m = model[i] if plain(model[i]) == P[i] else P[i]
            st, diacs = check(m)
            if st == 'ok' and second[i] and not compatible(m, second[i]):
                res[i], src[i] = P[i], f'bare (models disagree: {m} / {second[i]})'
            elif st == 'ok': res[i], src[i] = strip_ending(m), 'model'
            else: res[i], src[i] = P[i], 'bare (' + ('not MSA' if st == 'unknown' else 'model reading invalid: ' + m) + ')'
        o, last = [], 0
        for (a, b, _), r in zip(spans, res): o += [line[last:a], r]; last = b
        out_lines.append(''.join(o) + line[last:])
        table += list(zip(words, res, src))
    return ('\n'.join(out_lines), table) if explain else '\n'.join(out_lines)


def main():
    args = sys.argv[1:]; explain = '--explain' in args; args = [a for a in args if a != '--explain']
    text = (open(args[0], encoding='utf-8').read() if args and os.path.isfile(args[0]) else ' '.join(args)) if args else sys.stdin.read()
    if explain:
        out, table = process(text.strip(), explain=True)
        for w, r, s in table: print(f'{w}\t{r}\t{s}')
        print('\n' + out)
    else:
        print(process(text.strip()))


if __name__ == '__main__':
    main()

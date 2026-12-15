#!/opt/camel/bin/python3
"""Score diacritizers against tests/gold.tsv (internal letters only; last letter of each word is left to the voice).
usage: bench.py [system ...]   systems: catt mishkal camel-msa"""
import os, re, sys, subprocess, warnings, io, contextlib
warnings.filterwarnings('ignore'); os.environ.setdefault('CAMELTOOLS_DATA', '/opt/camel/data')
HERE = os.path.dirname(os.path.abspath(__file__))
DIAC = re.compile('[ً-ْٰ]'); SUK = 'ْ'
def plain(s): return DIAC.sub('', s).replace('ـ', '')
def letters(w):
    out = []
    for ch in w:
        if DIAC.match(ch) and out: out[-1][1] += ch
        elif not DIAC.match(ch): out.append([ch, ''])
    return out
SH = 'ّ'
def vow(m): return ''.join(sorted(c for c in m if c not in SUK + SH + 'ٰ'))
def ok_letter(l, gm, sm):
    """gold marks are what must be heard: shadda must match, the vowel must match (إ = kasra when bare)"""
    if l == 'إ' and not vow(sm): sm += 'ِ'
    if (SH in gm) != (SH in sm): return False
    return not vow(gm) or vow(gm) == vow(sm)
def score_word(g, s):
    G, S = letters(g), letters(s)
    if [l for l, _ in G] != [l for l, _ in S]: return 0, 1, 1
    n = bad = 0
    for (l, gm), (_, sm) in zip(G[:-1], S[:-1]):
        if not gm.replace(SUK, ''): continue
        n += 1; bad += not ok_letter(l, gm, sm)
    return (bad == 0), n, bad

def load():
    rows = []
    for ln in open(os.path.join(HERE, 'tests', os.environ.get('BENCH_SET', 'gold.tsv')), encoding='utf-8'):
        if ln.startswith('#') or not ln.strip(): continue
        cat, g = ln.rstrip('\n').split('\t'); rows.append((cat, g))
    return rows

ARW = re.compile('[ء-يٱ]+')
def words(s): return re.findall('[ء-يٱً-ْٰ]+', s)

def sys_catt(sents):
    p = subprocess.run(['tashkeel'], input='\n'.join(sents), capture_output=True, text=True, env=dict(os.environ, TASHKEEL_DICT='/dev/null'))
    return p.stdout.strip().split('\n')
def sys_mishkal(sents):
    import mishkal.tashkeel
    v = mishkal.tashkeel.TashkeelClass(); return [v.tashkeel(s) for s in sents]
_dis = {}
def sys_camel(sents, dial):
    from camel_tools.disambig.bert import BERTUnfactoredDisambiguator
    from camel_tools.tokenizers.word import simple_word_tokenize
    if dial not in _dis: _dis[dial] = BERTUnfactoredDisambiguator.pretrained(dial)
    out = []
    for s in sents:
        toks = simple_word_tokenize(s); res = _dis[dial].disambiguate(toks)
        out.append(' '.join((r.analyses[0].analysis.get('diac') if r.analyses else r.word) for r in res))
    return out
def sys_nutq(sents, second='1'):
    os.environ['NUTQ_SECOND'] = second; os.environ['NUTQ_LEXICON'] = os.environ.get('BENCH_LEXICON', '/dev/null')
    sys.path.insert(0, HERE); import importlib, nutq; importlib.reload(nutq)
    return [nutq.process(s) for s in sents]
SYS = {'nutq': sys_nutq, 'nutq-1model': lambda s: sys_nutq(s, '0'), 'catt': sys_catt, 'mishkal': sys_mishkal, 'camel-msa': lambda s: sys_camel(s, 'msa')}

def evaluate(name, outs, rows, show=False):
    tot = {}
    for (cat, g), o in zip(rows, outs):
        gw = words(g); ow = {plain(w): w for w in words(o)}
        for w in gw:
            sw = ow.get(plain(w), plain(w)); ok, n, bad = score_word(w, sw)
            bare = not ok and not DIAC.search(''.join(m for _, m in letters(sw)[:-1]))
            t = tot.setdefault(cat, [0, 0, 0]); t[0] += ok; t[1] += 1; t[2] += bare
            if show and not ok: print(f'   {cat}: {w}  ->  {sw}' + ('   (bare)' if bare else ''))
    ok = sum(v[0] for v in tot.values()); n = sum(v[1] for v in tot.values()); bare = sum(v[2] for v in tot.values())
    print(f'{name:12s} correct {100*ok/n:5.1f}%  left-to-voice {100*bare/n:5.1f}%  FORCED-WRONG {100*(n-ok-bare)/n:5.1f}%   | wrong by type: '
          + '  '.join(f'{c}:{100*(v[1]-v[0]-v[2])/v[1]:.0f}%' for c, v in tot.items()))

if __name__ == '__main__':
    rows = load(); sents = [plain(g) for _, g in rows]
    show = '--show' in sys.argv; names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(SYS)
    for n in names:
        with contextlib.redirect_stderr(io.StringIO()): outs = SYS[n](sents)
        evaluate(n, outs, rows, show)

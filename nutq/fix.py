#!/opt/camel/bin/python3
"""nutq-fix — save a pronunciation correction so it is used automatically from now on.
usage: nutq-fix WORD "CORRECT SPOKEN FORM" ["sentence where it was wrong"] [dialect msa|jo|brand|food|foreign] ["how it was said wrong"]
       nutq-fix --list [word]
Every correction is stored in lexicon.tsv (used by nutq/arvoice/studio) and logged in corrections.tsv with the date."""
import os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import nutq
LEX = nutq.LEXICON; LOG = os.path.join(os.path.dirname(LEX), 'corrections.tsv')

def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'): print(__doc__); return
    if a[0] == '--list':
        for ln in open(LEX, encoding='utf-8'):
            if not ln.startswith('#') and (len(a) < 2 or nutq.plain(ln.split('\t')[0]) == nutq.plain(a[1])): print(ln.rstrip())
        return
    word, spoken = a[0], a[1]; sent = a[2] if len(a) > 2 else ''; dial = a[3] if len(a) > 3 else ''; wrong = a[4] if len(a) > 4 else ''
    if len(nutq.plain(word).split()) != len(spoken.split()): sys.exit('word and spoken form must have the same number of words')
    if nutq.plain(word).replace(' ', '') != nutq.plain(spoken).replace(' ', '') and not dial:
        print('note: the spoken form has different letters — fine for a re-spelling, add a dialect column to confirm')
    key = tuple(nutq.plain(word).split())
    lines = open(LEX, encoding='utf-8').read().splitlines() if os.path.exists(LEX) else []
    old = [l for l in lines if not l.startswith('#') and l.strip() and tuple(nutq.plain(l.split('\t')[0]).split()) == key]
    lines = [l for l in lines if l not in old]
    lines.append('\t'.join([word, spoken, dial, sent, wrong, 'user correction ' + datetime.date.today().isoformat()]))
    open(LEX, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    new = not os.path.exists(LOG)
    with open(LOG, 'a', encoding='utf-8') as f:
        if new: f.write('date\tword\tspoken\tsentence\twrong\treplaced\n')
        f.write('\t'.join([datetime.datetime.now().isoformat(timespec='seconds'), word, spoken, sent, wrong, ' | '.join(old)]) + '\n')
    print(('updated' if old else 'added') + f': {word} = {spoken}')
    if sent: print('preview:', nutq.process(sent))

if __name__ == '__main__': main()

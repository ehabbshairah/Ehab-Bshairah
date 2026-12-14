import json, re, subprocess, os
W=json.load(open('words.json'))
FPS=30; LEAD=0.35; TAIL=0.6
# phone placement on 1080x1920 canvas
CROP_Y=84; S=620/592; PX=230; PY=330; PW=620; PH=round(1196*S)
def box(x1,y1,x2,y2,pad=8):
    return [PX+x1*S-pad, PY+(y1-CROP_Y)*S-pad, PX+x2*S+pad, PY+(y2-CROP_Y)*S+pad]
def strip(w): return re.sub(r'[ً-ْٰ]','',w)
def wi(seg,word):   # start time (seg-relative) of first word containing `word`
    for x in W[seg]['words']:
        if word in strip(x['w']): return LEAD+x['t']
    raise SystemExit(f'word {word} not in {seg}')
order=['intro','home','lang','cats','items','tabs','contact','call','outro']
segs=[]; t0=0.0
for k in order:
    ws=W[k]['words']; end=ws[-1]['t']+ws[-1]['d']
    dur=LEAD+end+(1.8 if k=='outro' else TAIL)
    segs.append({'key':k,'start':t0,'dur':dur}); t0+=dur
TOTAL=t0
S_={s['key']:s for s in segs}
def D(k): return S_[k]['dur']
# video pieces per segment: (src_a, src_b, out_dur)  src_a==src_b => freeze
P={}
P['intro']=[(0.4,0.4,D('intro'))]
P['home']=[(0.0,1.95,D('home'))]
a=wi('lang','اضغط')+1.1; P['lang']=[(1.95,1.95,a),(2.0,8.6,D('lang')-a)]
P['cats']=[(8.6,11.6,D('cats'))]
P['items']=[(11.6,16.0,D('items'))]
P['tabs']=[(16.0,24.0,D('tabs'))]
a=wi('contact','إنستغرام')-0.3; P['contact']=[(24.0,28.9,a),(28.9,29.8,D('contact')-a)]
a=wi('call','الاتصال')+0.5; P['call']=[(32.0,34.95,a),(35.05,37.9,D('call')-a)]
P['outro']=[(40.5,40.5,D('outro'))]
# out-time -> src-time map list for highlights
pieces=[]
for s in segs:
    o=s['start']
    for a,b,d in P[s['key']]:
        pieces.append({'o':o,'d':d,'a':a,'b':b}); o+=d
# highlights in src time, boxes in src px
HL=[
 dict(seg='home', t=[wi('home','خانة')-0.2, D('home')], box=box(36,580,556,636), label='🔍 ابحث هنا'),
 dict(seg='lang', t=[wi('lang','اضغط')-0.1, P['lang'][0][2]], box=box(44,104,244,156), tap=wi('lang','اضغط')+0.75, label='🌐 زر اللغة'),
 dict(seg='lang', src=[2.08,4.45], box=box(40,170,400,710), label='اختر لغتك'),
 dict(seg='items', t=[wi('items','أي')-0.2, D('items')], box=box(188,424,558,890), label='🍽️ صورة • مكوّنات • سعر'),
 dict(seg='tabs', t=[0.3, D('tabs')], box=box(0,180,592,236,4), label='↔️ اسحب وتنقّل'),
 dict(seg='contact', src=[28.9,29.8], t=[wi('contact','إنستغرام')-0.3, wi('contact','خرائط')-0.4], box=box(56,840,572,932), label='📸 إنستغرام'),
 dict(seg='contact', t=[wi('contact','خرائط')-0.4, D('contact')], box=box(56,976,572,1070), label='📍 خرائط جوجل'),
 dict(seg='call', t=[wi('call','زر')-0.3, P['call'][0][2]], box=box(500,1190,570,1260,10), tap=wi('call','الاتصال')+0.2, label='📞 اتصل'),
 dict(seg='call', t=[P['call'][0][2]+0.1, D('call')], box=box(78,580,512,744), label='+962 6 534 9797'),
]
for h in HL:
    s=S_[h['seg']]
    if 't' not in h:  # derive from src range within segment
        for p in pieces:
            if p['o']>=s['start']-1e-6 and p['o']<s['start']+s['dur'] and p['a']<=h['src'][0]<=p['b'] and p['b']>p['a']:
                f=lambda x:p['o']-s['start']+(x-p['a'])/(p['b']-p['a'])*p['d']
                h['t']=[f(h['src'][0]),min(f(h['src'][1]),s['dur'])]; break
    h['t']=[s['start']+h['t'][0], s['start']+h['t'][1]]
    if 'tap' in h: h['tap']+=s['start']
    h.pop('src',None)
# word-synced chips
def chip(seg,word,text,side=None): return dict(t=S_[seg]['start']+wi(seg,word), seg=seg, text=text, side=side)
CH=[chip('lang','الإنجليزية','🇬🇧 English'),chip('lang','الصينية','🇨🇳 中文'),chip('lang','الكورية','🇰🇷 한국어'),
    chip('lang','التركية','🇹🇷 Türkçe'),chip('lang','الروسية','🇷🇺 Русский'),
    chip('cats','الأكثر','🔥 الأكثر مبيعاً'),chip('cats','المطبقات','🫓 المطبّقات'),chip('cats','البيتزا','🍕 البيتزا'),
    chip('cats','الشاورما','🌯 الشاورما'),chip('cats','السناكات','🍟 السناكات'),chip('cats','المناقيش','🥙 المناقيش'),
    chip('cats','الصحون','🥗 الصحون'),chip('cats','كشبكة','▦ شبكة'),chip('cats','كقائمة','☰ قائمة')]
TITLES={'home':('🏠','الصفحة الرئيسية'),'lang':('🌐','تغيير اللغة'),'cats':('📂','أقسام المنيو'),
 'items':('🍽️','تصفّح الأصناف'),'tabs':('↔️','التنقّل السريع'),'contact':('💬','تواصل معنا'),'call':('📞','اطلب بمكالمة')}
# captions: absolute word times, grouped in lines
CAP=[]
for s in segs:
    ws=W[s['key']]['words']; line=[]
    for i,x in enumerate(ws):
        line.append({'w':strip(x['w']),'t':s['start']+LEAD+x['t'],'e':s['start']+LEAD+x['t']+x['d']})
        nxt=ws[i+1] if i+1<len(ws) else None
        gap= (nxt['t']-(x['t']+x['d'])) if nxt else 9
        if len(line)>=5 or gap>0.28 or len(' '.join(w['w'] for w in line))>26 or not nxt:
            CAP.append(line); line=[]
for i,l in enumerate(CAP):
    l_end = CAP[i+1][0]['t']-0.05 if i+1<len(CAP) else TOTAL
    # keep line up until next line or 0.9s after last word (whichever first)
    CAP[i]={'words':l,'start':l[0]['t']-0.15,'end':min(l_end,l[-1]['e']+0.9)}
TL=dict(fps=FPS,total=TOTAL,segs=segs,hl=HL,chips=CH,titles=TITLES,caps=CAP,
        phone=dict(x=PX,y=PY,w=PW,h=PH,r=46),
        intro_reveal=S_['intro']['start']+wi('intro','المنيو')-0.2, outro_start=S_['outro']['start'])
json.dump(TL,open('timeline.json','w'),ensure_ascii=False,indent=1)
json.dump(pieces,open('pieces.json','w'),indent=1)
print('total %.2fs'%TOTAL); [print(s['key'],'%.2f'%s['start'],'%.2f'%s['dur']) for s in segs]

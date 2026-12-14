import asyncio, json, os, re, sys, edge_tts
os.environ.setdefault("SSL_CERT_FILE", "/root/.ccr/ca-bundle.crt")
VOICE = "ar-KW-FahedNeural"
SEGS = [
 ("intro",  "أهلاً وسهلاً بكم في مطعم جوانا! تعالوا نتعرّف معاً على المنيو الإلكتروني، وطريقةِ استخدامه، خطوةً بخطوة."),
 ("home",   "هذه هي الصفحةُ الرئيسية للمنيو. ومن خانةِ البحث، تَصِلُ إلى أيِّ صنفٍ تريده بسرعة."),
 ("lang",   "ولتغيير اللغة، اضغط على زرِّ اللغة في الأعلى، واخترْ من بين تسعِ لغات، مثل الإنجليزية، والصينية، والكورية، والتركية، والروسية."),
 ("cats",   "الأصنافُ مقسّمةٌ إلى أقسامٍ واضحة: الأكثرُ مبيعاً، والمُطَبَّقات، والبيتزا، والشاورما، والسناكات، والمَناقيش، والصُّحون. ويمكنك عرضُها كشبكةٍ أو كقائمة."),
 ("items",  "اضغطْ على أيِّ قسم، لتشاهدَ أصنافَه بالصور، مع المكوّناتِ والأسعار."),
 ("tabs",   "ومن الشريطِ العلوي، تنقّلْ بين الأقسام بلمسةٍ واحدة."),
 ("contact","وفي الأسفل، تجدُ الطلباتِ الإضافية، وروابطَ التواصل: حسابَنا على إنستغرام، وموقعَنا على خرائطِ جوجل."),
 ("call",   "ولطلبٍ سريع، اضغطْ زرَّ الاتصال، وكلّمْنا مباشرةً."),
 ("outro",  "مطعم جوانا… جوانا عايش جوانا. بالعافية!"),
]
async def one(key, text):
    c = edge_tts.Communicate(text, VOICE, rate="-4%", boundary="WordBoundary", proxy=os.environ["HTTPS_PROXY"])
    words = []
    with open(f"{key}.mp3", "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"t": ch["offset"]/1e7, "d": ch["duration"]/1e7, "w": ch["text"]})
    return words
async def main():
    out = {}
    for k, t in SEGS:
        out[k] = {"text": t, "words": await one(k, t)}
        print(k, len(out[k]["words"]), "words")
    json.dump(out, open("words.json", "w"), ensure_ascii=False, indent=1)
asyncio.run(main())

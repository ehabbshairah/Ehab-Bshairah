# Video Studio
أدوات صناعة الفيديو: صوت فهد، تشكيل تلقائي، قاموس نطق، خطوط، وقالب فيديو شرح تطبيقات.

- `bin/arvoice` — تعليق صوتي بأصوات Microsoft العربية (فهد افتراضياً) مع تشكيل تلقائي وترجمة SRT
- `bin/tashkeel` — تشكيل النص العربي تلقائياً (نموذج CATT)
- `voices/tashkeel_dict.txt` — قاموس النطق: أضف أي كلمة تُلفظ خطأ
- `projects/jwana` — فيديو شرح منيو مطعم جوانا (المصدر + السكربتات + الفيديو النهائي)
- `install.sh` — تثبيت الأدوات في أي جلسة جديدة
- `bin/removebg`, `bin/upscale` — إزالة خلفية الصور، وتكبير الصور بجودة عالية
- `bin/transcribe`, `bin/checkvoice` — تحويل الكلام لنص (Whisper)، وفحص نطق التعليق الصوتي
- `templates/promo` — قالب إعلان ريلز/تيك توك من ملف إعدادات (مثال: `templates/promo/example`)
- `templates/captions` — ترجمة متحركة فوق فيديو مصوّر (نمط pop أو box)

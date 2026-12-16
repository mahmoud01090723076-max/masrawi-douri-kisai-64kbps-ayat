# خط 275-299 (دوري الكسائي) — وكيل مستقل

## مرفوع على main
- ص275: 016073-016079 (7 ملفات) — commit aad577b
- ص276: 016080-016087 (8) — 500c60a
- ص277: 016088-016093 (6) — bd43e08
- ص278: 016094-016102 (9) — 0514a28

كل صفحة: keycheck كامل، coverage 100%، pagegate -0.00، ubound2 defect=0، envcheck 0، align نضيف (ما عدا آخر وحدة = أرتيفاكت)، plancheck 0، silcheck نضيف، وتفريغ معزول HEAD2-OK لكل وحدة.

## إعداد البيئة (لو الصندوق اتصفّر)
1. pip install faster-whisper + موديل small في /tmp/models.
2. cp _work/scripts/* /tmp/dk_work/ + _work/build_plan.py + _work/gates.sh.
3. صفحات 274-300: bash prefetch.sh 274 300 6 + مقارنة الحجم بـ/tmp/dk_meta.json (curl من archive.org/metadata).
4. page_lens.json: اتضافت 274-300 من العينات المفكوكة (22050 stereo frames) — الأرقام في page_lens_274_300.json.
5. ptext.json = نص الصفحة من hafsidx (سكربت ptext.py).
6. تفريغات الصفحات + الخطط + المانيفستات محفوظة هنا — انسخها لـ/tmp/dk_work عشان متعيدش ASR.

## ملاحظات
- ص275 بتبدأ عند 0.00 («ويعبدون»، آية 72 خلصت على 274).
- ص278: silcheck ضرب TRAIL 655/730 وLEAD 645 → ظبطت الحدود (016098 نهاية 117.12، 016100 نهاية 145.49/016101 بداية 145.49، 016102 نهاية 190.63) وأعدت ترميز المتأثرين.
- التالي: ص279 (016103…) — p279.json موجود.

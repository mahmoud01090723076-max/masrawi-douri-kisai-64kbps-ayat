# حالة العمل — رواية الدوري عن الكسائي

## المرفوع
- 001: 7 ملفات (001001-001007) ✅
- 002: 002000-002037 (38 ملفًا) ✅ — آخر آية مكتملة: 002037

## التالي
- 002038 يبدأ على صفحة 7 (بعد 002037 اللي خلص على صفحة 6 عند 232.50).
- الفاضل: 002038-002286 (249 آية) ثم 003-114.

## طريقة الشغل لكل صفحة
1. `curl -sL -o /downloads/dk/Page_NNN.mp3 https://archive.org/download/almasrawi-qiraat-douri-kisai/Page_NNN.mp3`
2. **قارن الحجم بميتاداتا archive.org قبل أي حاجة** (`/tmp/dk_meta.json`).
3. `python3 dump_page.py NNN 0 DUR pNNN.json "نص الآيات المتوقعة"`
4. حدّد الحدود = بداية كلمة الآية التالية − 0.3 ث، وافحص بروفايل الطاقة `python3 prof.py NNN a b` لو الحد ضحل.
5. ابنِ خطة: `pages:[NNN]`, `page_offsets:{NNN:0}`, والوحدات بالنص المتوقع من `hafsidx.json` (الفهرس بأرقام آيات حفص — التقسيم واحد في الروايات).
6. `enc.py --plan ... --surahs ... --page-dir /downloads/dk --out /tmp/dk_out --manifest ...`
7. `gates.py` (المتوقع إنه يقول FAIL لعدد الملفات الناقصة لأن السورة لسه مخلصتش — المهم sum_diff و gaps و clip)، `coverage.py` (لازم 100%)، `silcheck.py` (lead/trail < 600ms).
8. `verify.py` على 2-4 ملفات (أول/آخر كلمة + عدد الكلمات).
9. ارفع على main + workstate.

## ملاحظات تقنية محفوظة
- **أوفست الصفحات من عدد العينات المفكوكة** مش ffprobe (فرق 0.15 ث بسبب mp3 padding، و`enc.py` بيرفضه).
- الاستعاذة مش موجودة في الماستر (001001 = بسملة بس) — استثناء موثّق في README.
- الأسلوب متصل: سكوت ضحل بين كتير من الآيات، فـ loud_cuts طبيعية — الحكم النهائي بعدد الكلمات في تحقق small.
- `verify.py` و`gates.py` في /tmp/dk_work مضبوطين على مسارات /downloads/dk و /tmp/dk_out.

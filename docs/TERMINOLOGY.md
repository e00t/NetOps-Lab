# دليل المصطلحات والتحرير | Terminology & Editorial Guide

هذا الدليل مرجع موحد لصياغة النصوص العربية والإنجليزية في NetOps Lab. عند إضافة شاشة أو مهمة أو مختبر، استخدم المصطلحات نفسها لتجنب اختلاف الترجمة بين الأقسام.

## المصطلحات المعتمدة | Preferred terminology

| English | العربية المعتمدة | ملاحظة الاستخدام |
|---|---|---|
| Network Operations | تشغيل الشبكات | اسم المسار |
| Network Topology | طوبولوجيا الشبكة | لا تستخدم «هيكل الشبكة» بالتبادل داخل الواجهة |
| Device | جهاز | الأصل الشبكي في سياق الطوبولوجيا |
| Asset | أصل | يستخدم في التحقيقات الأمنية |
| Interface | واجهة شبكية | ويمكن اختصارها إلى «واجهة» بعد توضيح السياق |
| Link | وصلة | اتصال بين جهازين |
| Packet Loss | فقد الحزم | مصطلح ثابت |
| Latency | زمن الاستجابة | وعند عرض الوحدة تكتب ms |
| Jitter | تذبذب زمن الاستجابة | يوضح تغير التأخير |
| Fault Injection | حقن الأعطال | محاكاة عطل مضبوط داخل المختبر |
| Synthetic Traffic | حركة مرور اصطناعية | لا تعني التقاط حركة حقيقية |
| Flow | تدفق شبكي | سجل تدفق اصطناعي في المحرك الحالي |
| Detection Rule | قاعدة كشف | قاعدة تحليل وليست ضمانًا لاكتشاف كل التهديدات |
| Alert | تنبيه | عنصر ناتج عن قاعدة كشف |
| Triage | فرز أولي | يستخدم في فرز الحوادث والتنبيهات |
| Incident | حادثة | لا تخلط بين الحادثة والتنبيه |
| Root Cause | السبب الجذري | السبب الأساسي للمشكلة |
| Containment | الاحتواء | إجراء يحد من الأثر |
| Evidence | دليل / أدلة | استخدم «الأدلة» عند الإشارة إلى مجموعة |
| Hardening | التحصين | تحسين الإعدادات الأمنية |
| Recovery | الاستعادة | استعادة الخدمة أو النظام |
| Resilience | المرونة التشغيلية | القدرة على الاستمرار والتعافي |
| Restricted Linux Runner | بيئة تنفيذ Linux مقيدة | حاوية مقيدة بقائمة أوامر مسموح بها؛ قد تكون مشتركة بين الجلسات المحلية |
| Learning Path | مسار تعلّم | تسلسل المهارات |
| Skill Tree | شجرة المهارات | اسم مكون الواجهة |
| Mission | مهمة تدريبية | لا تستخدم «مهمة» بمعنى تكليف وظيفي |
| Assessment | تقييم | قياس نتيجة أداء المهمة |
| XP | نقاط خبرة | أبقِ الاختصار XP بعد التسمية العربية |

## قواعد التحرير العربية

1. استخدم العربية الفصحى الواضحة، وتجنب العامية في الواجهة والتوثيق.
2. راعِ الهمزات: «إعدادات»، «إجراءات»، «استجابة»، «إدارة»، «إعادة».
3. استخدم «تحقّق» للفعل و«التحقق» للمصدر.
4. استخدم «المحاكاة» للبيئة الافتراضية، ولا تصف البيانات الاصطناعية بأنها بيانات حقيقية.
5. استخدم «لا يتصل» و«لا ينفّذ» في حدود الأمان، مع تحديد ما الذي لا يتصل به أو لا ينفذه.
6. لا تترجم أسماء البروتوكولات والأوامر والمعرفات التقنية مثل TCP وUDP وSSH وLinux وAPI وNET-001.
7. اترك أوامر الطرفية ومسارات الملفات ومعرفات الأجهزة كما هي؛ ترجم الشرح المحيط بها فقط.
8. تجنب مزج العربية والإنجليزية داخل الجملة إلا للمصطلحات التقنية الضرورية.
9. لا تستخدم تعبيرًا دعائيًا يوحي بميزة غير منفذة أو اعتماد لم يحصل عليه المشروع.
10. عند ظهور نص جديد، أضف مقابله العربي والإنجليزي في المصدر نفسه، ولا تترك لغة افتراضية غير مقصودة.

## English editorial rules

1. Prefer concise, direct UI language and consistent title casing.
2. Distinguish simulated records from live network telemetry.
3. Use “alert” for a detection result and “incident” for an investigated event.
4. Do not describe planned Red Team or Purple Team work as implemented functionality.
5. Preserve protocol names, commands, API routes, identifiers, and file paths.

## مراجعة ما قبل الدمج | Pre-merge language checklist

- [ ] Every user-visible label has Arabic and English text.
- [ ] Arabic copy follows this glossary and has been proofread.
- [ ] Language switching updates document language and text direction.
- [ ] No hard-coded English fallback is visible in Arabic mode.
- [ ] Dates and numbers use the selected locale where appropriate.
- [ ] Images containing embedded text match the selected language.
- [ ] Terminal commands, API routes, protocol names, and asset IDs remain unchanged.
- [ ] The feature is tested in both Arabic RTL and English LTR layouts.

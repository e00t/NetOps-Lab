# NetOps Lab — Project Overview

## English

### Learn by investigating. Practice by doing.

Cybersecurity and network operations are not skills you build by watching dashboards. You build them by asking the right questions, reading evidence, making careful decisions, and verifying the result.

**NetOps Lab** is an open learning workspace designed to make that journey clear and approachable.

It brings four learning paths into one place:

- **Network Operations:** understand infrastructure, inspect topology, troubleshoot service issues, and learn how faults affect a network.
- **Red Team:** learn authorization, scope, reconnaissance, and responsible security assessment inside designated labs.
- **Blue Team / SOC:** examine logs, triage alerts, investigate incidents, preserve evidence, and choose proportionate containment.
- **Recovery & Resilience:** understand backups, validate integrity, restore services, and verify recovery.

### Designed to keep learning moving

- Switch between Arabic and English across the dashboard, skill tree, and mission experience.
- Follow a clear progression from foundations to advanced topics.
- Learn through short, focused missions with evidence, objectives, feedback, and measurable outcomes.
- Practice in a safe-by-default environment with explicit boundaries.
- Understand what is simulated, what is assessed, and what is connected to a real lab.

### Our promise

No language should stop someone from learning. No progress indicator should pretend to prove a skill that has not been tested. Every practical achievement should be backed by an observable result.

**Explore. Investigate. Practice. Verify. Improve.**

## العربية

### تعلّم بالتحقيق، واكتسب المهارة بالممارسة.

مهارات الشبكات والأمن السيبراني لا تُبنى بمشاهدة لوحات المراقبة فقط؛ بل بقراءة الأدلة، وطرح الأسئلة الصحيحة، واتخاذ القرارات، ثم التحقق من النتائج.

**NetOps Lab** مساحة تعلم مفتوحة تهدف إلى جعل هذه الرحلة واضحة وسهلة الوصول.

تجمع المنصة أربعة مسارات تعليمية:

- **تشغيل الشبكات:** فهم البنية التحتية، واستكشاف الطوبولوجيا، وتحليل الأعطال وتأثيرها على الخدمات.
- **الفريق الأحمر:** تعلم التفويض وتحديد النطاق والاستكشاف والتقييم الأمني المسؤول داخل مختبرات مخصصة.
- **الفريق الأزرق ومركز العمليات الأمنية:** قراءة السجلات، وفرز التنبيهات، والتحقيق في الحوادث، وحفظ الأدلة، واختيار الاحتواء المناسب.
- **الاستعادة والمرونة:** فهم النسخ الاحتياطي، والتحقق من سلامة البيانات، واستعادة الخدمات، واختبار نجاح التعافي.

### تجربة مصممة لتسهيل الاستمرار

- التبديل بين العربية والإنجليزية في لوحة التحكم وشجرة المهارات والمهام.
- مسار واضح يبدأ من الأساسيات ويتدرج إلى الموضوعات المتقدمة.
- مهام قصيرة ومركزة تتضمن أدلة وأهدافًا وتغذية راجعة ونتائج قابلة للقياس.
- بيئة آمنة افتراضيًا وحدود واضحة للتدريب.
- توضيح ما هو محاكى، وما يخضع للتقييم، وما يتصل بمختبر حقيقي.

### وعدنا

لا ينبغي أن تكون اللغة عائقًا أمام التعلم. ولا ينبغي لمؤشر التقدم أن يدّعي إثبات مهارة لم تُختبر. كل إنجاز عملي يجب أن يستند إلى نتيجة يمكن ملاحظتها والتحقق منها.

**استكشف. حقق. مارس. تحقق. تطور.**

---

## Current implementation status

The current repository includes a virtual network simulator, bilingual dashboard and learning paths, a deterministic SOC evidence-analysis assessment, and a dedicated local Linux runner that executes exact allowlisted commands inside a disposable container. The runner supports real Linux inspection commands and a controlled SSH configuration hardening/validation task. A separate evaluator checks the resulting configuration and awards XP only after it independently validates. It is a single shared local lab, not a multi-tenant range; it does not start or reload SSH services. Persistent learner accounts, per-attempt isolation, durable evidence, real SIEM integrations, full Red Team execution, VM labs, and production-grade competency records are not implemented yet.

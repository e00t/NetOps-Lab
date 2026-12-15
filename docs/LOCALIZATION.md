# Localization and language behavior

## English

NetOps Lab provides a user-selectable Arabic/English workspace language. Arabic is the default for first-time visitors; a previously saved choice is respected.

- The language selector is displayed directly below the hero illustration.
- The selection is persisted in browser local storage under `netops-language-choice-v2`.
- A first-time visitor is shown the language gate before entering the workspace.
- The selected language controls the document language, page direction, title, and description.
- The selected language is passed from the application shell to the dashboard, Skill Tree, Mission Center, Linux Lab, Traffic Center, and Detection Center.
- The hero, cyber-range, and incident-recovery illustrations have language-specific variants where embedded text requires localization. A neutral hero is used before a selection is made.
- The `labs/` learning guides provide separate Arabic and English README files.

## العربية

توفر NetOps Lab خيارًا للمستخدم لتحديد لغة مساحة العمل: العربية أو الإنجليزية.

- يظهر محدد اللغة مباشرة أسفل الصورة الرئيسية.
- يُحفظ الاختيار في التخزين المحلي للمتصفح بالمفتاح `netops-language-choice-v2`.
- تظهر شاشة اختيار اللغة للزائر الذي لم يسبق له تحديد لغة.
- يضبط الاختيار لغة المستند واتجاه الصفحة وعنوانها ووصفها.
- تمرر اللغة المختارة من التطبيق الرئيسي إلى لوحة التحكم وشجرة المهارات ومركز المهام ومختبر Linux ومركز حركة الشبكة ومركز الكشف.
- تتوفر نسخ لغوية من الصور الرئيسية ورسومات المختبر والاستجابة للحوادث عندما تحتوي الصور على نصوص مدمجة، وتظهر صورة محايدة قبل اختيار اللغة.
- تحتوي أدلة التعلم داخل `labs/` على ملفات README منفصلة بالعربية والإنجليزية.

## Verification boundaries

The language selector and the listed first-party UI modules are localized in the current frontend. This does not automatically translate third-party documentation opened through external links, raw Linux command output, protocol names, device identifiers, or evidence that is intentionally presented in its original technical form. Those values should remain intact where translation would change their technical meaning.

## Current product boundaries

Localization does not imply that every learning path has a fully implemented practical lab. The current product has a virtual network simulator, a deterministic SOC assessment, a dedicated single shared local Linux runner with an exact command allowlist, synthetic traffic generation, and rule-based detection over synthetic flows. Full Red Team execution, Purple Team playbooks, multi-tenant isolation, persistent learner accounts, and production-grade competency records remain future work.

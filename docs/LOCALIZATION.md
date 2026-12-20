# Localization and language behavior

## Product language policy

NetOps Lab is Arabic-first and supports English as a complete alternate workspace language. Arabic is the default for first-time visitors. A returning visitor's saved choice is respected.

- The language selector is displayed directly below the hero illustration.
- The choice is stored in browser local storage under `netops-language-choice-v2`.
- First-time visitors enter in Arabic by default and can switch to English using the selector below the hero illustration; returning visitors keep their saved choice.
- The selected language updates the document language, page direction, title, and description.
- The application shell passes the selected language to the dashboard, Skill Tree, Mission Center, Linux Lab, Traffic Center, and Detection Center.
- Language-specific illustrations follow the active language where artwork contains embedded text.
- Learning guides under `labs/` provide Arabic and English versions.

## العربية

## سياسة اللغة في المنتج

تعتمد NetOps Lab العربية لغةً أساسية، وتوفر الإنجليزية لغةً بديلة لمساحة العمل. تظهر العربية افتراضيًا للزائر الجديد، ويُحترم اختيار الزائر العائد إذا سبق له حفظه.

- يظهر محدد اللغة مباشرة أسفل الصورة الرئيسية.
- يُحفظ الاختيار في التخزين المحلي للمتصفح بالمفتاح `netops-language-choice-v2`.
- تظهر مساحة العمل بالعربية افتراضيًا للزائر الجديد، ويمكنه التبديل إلى الإنجليزية من المحدد أسفل الصورة الرئيسية؛ ويُحترم اختيار الزائر العائد المحفوظ.
- يحدّث الاختيار لغة المستند واتجاه الصفحة والعنوان والوصف.
- يمرر التطبيق اللغة المختارة إلى لوحة التحكم وشجرة المهارات ومركز المهام ومختبر Linux ومركز حركة الشبكة ومركز الكشف.
- تتبع الرسومات اللغة النشطة عندما تحتوي على نصوص مدمجة.
- تتوفر أدلة التعلم داخل `labs/` بنسختين منفصلتين: عربية وإنجليزية.

## Technical language boundaries

The interface localizes first-party labels and learning feedback. It does not translate values whose original form is technically significant, including shell commands, protocol names, API routes, device identifiers, file paths, and raw command output. External documentation opened through provider links is outside the application's localization layer.

A bilingual source file does not by itself prove that every screen has been visually reviewed. Each user-facing change must be checked in both RTL Arabic and LTR English, including narrow mobile layouts, empty states, loading states, validation errors, and success feedback.

## Current implementation boundaries

The current frontend includes the bilingual dashboard, Skill Tree, Mission Center, Linux Lab, Traffic Center, and Detection Center. The platform also includes one multi-stage Purple Team validation exercise. These are implemented training features, not proof of a complete production cyber range.

The Linux runner is a single shared local container protected by a fixed command allowlist and container hardening. It is not a separate environment per learner or attempt. Mission and Purple Team assessment records are stored in SQLite under an anonymous browser profile; they are not registered accounts and cannot be recovered across devices. The synthetic traffic and detection modules are not live network telemetry or a production SIEM.

## Editorial and release checks

- [ ] Every visible user-facing label has Arabic and English wording.
- [ ] Arabic follows the approved terminology guide and receives a human proofreading pass.
- [ ] English is concise, grammatically correct, and technically consistent.
- [ ] Language switching updates text, document language, and direction.
- [ ] No unintended English fallback appears in Arabic mode.
- [ ] No Arabic text is clipped, reversed, or misaligned in RTL.
- [ ] No English text is clipped or misaligned in LTR.
- [ ] Dates, numbers, and units remain readable and unambiguous.
- [ ] Illustrations match the selected language.
- [ ] Commands, API routes, protocol names, identifiers, and paths remain unchanged.
- [ ] Empty, loading, error, success, and disabled states are checked in both languages.
- [ ] Mobile and desktop layouts are checked in both directions.
- [ ] Product copy does not imply unimplemented identity, per-learner isolation, live telemetry, or production certification.

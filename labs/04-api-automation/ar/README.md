# المختبر 04 — أتمتة API

**المستوى:** متوسط · **الوقت:** نحو 20 دقيقة · **الحالة:** متاح

## ماذا ستتعلم

- أتمتة دورة آمنة: تسجيل الحالة ثم محاكاة العطل ثم مراقبة الأحداث ثم إعادة الضبط.
- حفظ استجابات JSON كأدلة.
- إيقاف السكربت عند حدوث خطأ في الأمر أو HTTP.

## الخطوة 1 — إنشاء سكربت Bash

```bash
cat > run_lab.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
BASE="http://127.0.0.1:8000"

echo "== baseline =="
curl --fail --silent --show-error "$BASE/api/v1/devices" -o baseline.json

echo "== inject simulated fault =="
curl --fail --silent --show-error -X POST "$BASE/api/v1/faults" \
  -H "Content-Type: application/json" \
  -d '{"target_id":"srv-app","fault_type":"high_latency","value":120}' \
  -o fault.json

echo "== capture events =="
curl --fail --silent --show-error "$BASE/api/v1/events" -o events.json

echo "== reset simulator =="
curl --fail --silent --show-error -X POST "$BASE/api/v1/lab/reset" -o reset.json

echo "Completed. Evidence saved in JSON files."
EOF
chmod +x run_lab.sh
```

**ماذا يفعل؟** ينشئ سكربتًا يسجل الحالة الأساسية، ويحاكي ارتفاع زمن الاستجابة، ويحفظ الأحداث، ثم يعيد ضبط المحاكي.  
**كيف يعمل؟** تجعل `curl --fail` استجابات HTTP الفاشلة تظهر كأخطاء، وتوقف `set -euo pipefail` السكربت عند فشل أمر أو مسار تنفيذ.

## الخطوة 2 — تشغيل السكربت

```bash
./run_lab.sh
```

## الخطوة 3 — فحص الأدلة

```bash
jq 'length' baseline.json
jq '.[0:5]' events.json
cat fault.json
cat reset.json
```

## النتيجة المتوقعة

إنشاء أربعة ملفات JSON، مع إعادة المحاكي إلى الحالة الأساسية في نهاية التنفيذ.

## تنبيه أمني

شغّل السكربت على واجهة NetOps Lab المحلية فقط. العطل محاكاة داخل الذاكرة ولا يؤثر على شبكة حقيقية.

## التالي

[المختبر 05 — كتاب الهجوم (مخطط للمستقبل)](../05-attack-playbook/)

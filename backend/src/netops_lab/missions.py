from __future__ import annotations

from datetime import UTC, datetime
from threading import RLock
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class MissionSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    root_cause: str = Field(min_length=1, max_length=80)
    affected_asset: str = Field(min_length=1, max_length=80)
    containment: str = Field(min_length=1, max_length=80)


MISSION = {
    "id": "soc-ssh-triage-001",
    "title": "SSH authentication incident triage",
    "title_ar": "فرز حادثة محاولات مصادقة SSH",
    "track": "blue",
    "difficulty": "beginner",
    "xp": 120,
    "estimated_minutes": 15,
    "summary": "Correlate authentication evidence, identify the affected asset, and choose a proportionate containment action.",
    "summary_ar": "اربط أدلة المصادقة، وحدد الأصل المتأثر، واختر إجراء احتواء مناسبًا.",
    "objectives": [
        "Identify the suspicious authentication pattern.",
        "Determine which asset generated the evidence.",
        "Choose a containment action that preserves evidence.",
    ],
    "objectives_ar": [
        "حدد نمط المصادقة المريب.",
        "حدد الأصل الذي صدرت منه الأدلة.",
        "اختر إجراء احتواء يحافظ على الأدلة.",
    ],
    "evidence": [
        {"timestamp": "2026-12-14T08:14:02Z", "source": "auth.log", "asset": "srv-app-01", "message": "Failed password for invalid user deploy from 198.51.100.24 port 51102 ssh2", "message_ar": "فشل تسجيل الدخول للمستخدم غير المعروف deploy من العنوان 198.51.100.24 عبر SSH."},
        {"timestamp": "2026-12-14T08:14:08Z", "source": "auth.log", "asset": "srv-app-01", "message": "Failed password for invalid user deploy from 198.51.100.24 port 51108 ssh2", "message_ar": "تكررت محاولة تسجيل الدخول الفاشلة للمستخدم غير المعروف deploy من المصدر نفسه."},
        {"timestamp": "2026-12-14T08:14:15Z", "source": "auth.log", "asset": "srv-app-01", "message": "Failed password for invalid user admin from 198.51.100.24 port 51116 ssh2", "message_ar": "محاولة SSH فاشلة أخرى استهدفت المستخدم غير المعروف admin من المصدر نفسه."},
        {"timestamp": "2026-12-14T08:15:01Z", "source": "auth.log", "asset": "srv-app-01", "message": "Accepted publickey for ops from 203.0.113.12 port 60221 ssh2", "message_ar": "نجح دخول المستخدم ops باستخدام مفتاح عام من مصدر إداري مختلف."},
        {"timestamp": "2026-12-14T08:15:10Z", "source": "sshd", "asset": "srv-app-01", "message": "MaxAuthTries exceeded for invalid user deploy from 198.51.100.24", "message_ar": "تم تجاوز الحد الأقصى لمحاولات المصادقة للمستخدم غير المعروف deploy."},
    ],
    "questions": {
        "root_cause": {
            "prompt": "What best describes the suspicious activity?",
            "prompt_ar": "ما الوصف الأدق للنشاط المريب؟",
            "options": [
                {"value": "ssh_bruteforce", "label": "Repeated SSH password guessing", "label_ar": "محاولات تخمين متكررة لكلمات مرور SSH"},
                {"value": "dns_failure", "label": "DNS resolution failure", "label_ar": "فشل في تحليل أسماء DNS"},
                {"value": "expected_admin_maintenance", "label": "Expected administrator maintenance", "label_ar": "صيانة إدارية متوقعة"},
            ],
        },
        "affected_asset": {
            "prompt": "Which asset should be investigated first?",
            "prompt_ar": "ما الأصل الذي يجب التحقيق فيه أولًا؟",
            "options": [
                {"value": "srv-app-01", "label": "srv-app-01", "label_ar": "srv-app-01"},
                {"value": "rtr-core", "label": "rtr-core", "label_ar": "rtr-core"},
                {"value": "srv-dns-01", "label": "srv-dns-01", "label_ar": "srv-dns-01"},
            ],
        },
        "containment": {
            "prompt": "What is the best initial response?",
            "prompt_ar": "ما أفضل استجابة أولية؟",
            "options": [
                {"value": "preserve_then_block", "label": "Preserve logs, validate scope, then block the source at the approved control point", "label_ar": "احفظ السجلات وحدد النطاق ثم احظر المصدر عند نقطة التحكم المعتمدة"},
                {"value": "delete_logs", "label": "Delete authentication logs to stop further alerts", "label_ar": "احذف سجلات المصادقة لإيقاف التنبيهات"},
                {"value": "disable_all_ssh", "label": "Disable SSH on every server immediately", "label_ar": "عطّل SSH على جميع الخوادم فورًا"},
            ],
        },
    },
}

ANSWER_KEY = {
    "root_cause": "ssh_bruteforce",
    "affected_asset": "srv-app-01",
    "containment": "preserve_then_block",
}



NETWORK_MISSION = {
    **MISSION,
    "id": "network-dhcp-triage-001",
    "title": "DHCP address allocation incident",
    "title_ar": "التحقيق في تعطل توزيع عناوين DHCP",
    "track": "network",
    "xp": 100,
    "estimated_minutes": 12,
    "summary": "Investigate a simulated DHCP address-pool outage and select a safe recovery action.",
    "summary_ar": "حقق في نفاد عناوين DHCP الافتراضي واختر إجراء استعادة آمنًا.",
    "objectives": ["Correlate client symptoms with DHCP scope evidence.", "Identify the affected service.", "Choose a safe recovery action."],
    "objectives_ar": ["اربط أعراض الأجهزة بأدلة نطاق DHCP.", "حدد الخدمة المتأثرة.", "اختر إجراء استعادة آمنًا."],
    "evidence": [
        {"timestamp": "2026-12-15T09:02:11Z", "source": "client-events", "asset": "ws-fin-04", "message": "DHCP discover sent; no offer received after retry.", "message_ar": "أرسل الجهاز طلب DHCP ولم يتلقَّ عرض عنوان بعد إعادة المحاولة."},
        {"timestamp": "2026-12-15T09:02:18Z", "source": "client-events", "asset": "ws-fin-07", "message": "APIPA address assigned after DHCP timeout.", "message_ar": "عيّن الجهاز عنوانًا ذاتيًا بعد انتهاء مهلة DHCP."},
        {"timestamp": "2026-12-15T09:03:02Z", "source": "dhcp-service", "asset": "srv-dhcp-01", "message": "Scope 10.20.30.0/24 reports zero available leases.", "message_ar": "يُظهر نطاق 10.20.30.0/24 عدم وجود عناوين إيجار متاحة."},
        {"timestamp": "2026-12-15T09:03:16Z", "source": "switch-events", "asset": "sw-dist", "message": "Client VLAN 30 uplink remains operational.", "message_ar": "وصلة VLAN 30 على المحول تعمل بصورة طبيعية."}
    ],
    "questions": {
        "root_cause": {"prompt": "What best explains the symptoms?", "prompt_ar": "ما التفسير الأقرب للأعراض؟", "options": [
            {"value": "dhcp_scope_exhaustion", "label": "The DHCP scope has no free leases", "label_ar": "نفاد عناوين الإيجار في نطاق DHCP"},
            {"value": "switch_uplink_failure", "label": "The distribution switch uplink is down", "label_ar": "تعطل وصلة محول التوزيع"},
            {"value": "dns_failure", "label": "DNS resolution is unavailable", "label_ar": "تعطل تحليل أسماء DNS"}]},
        "affected_asset": {"prompt": "Which asset should be checked first?", "prompt_ar": "ما الأصل الذي ينبغي فحصه أولًا؟", "options": [
            {"value": "srv-dhcp-01", "label": "srv-dhcp-01 — DHCP service", "label_ar": "srv-dhcp-01 — خدمة DHCP"},
            {"value": "sw-dist", "label": "sw-dist — distribution switch", "label_ar": "sw-dist — محول التوزيع"},
            {"value": "srv-app-01", "label": "srv-app-01 — application server", "label_ar": "srv-app-01 — خادم التطبيقات"}]},
        "containment": {"prompt": "What is the safest initial recovery action?", "prompt_ar": "ما إجراء الاستعادة الأولي الأكثر أمانًا؟", "options": [
            {"value": "preserve_dhcp_logs_expand_scope", "label": "Preserve logs, verify reservations, then expand the approved scope", "label_ar": "احفظ السجلات وتحقق من الحجوزات ثم وسّع النطاق وفق الإجراء المعتمد"},
            {"value": "restart_all_switches", "label": "Restart all switches", "label_ar": "أعد تشغيل جميع المحولات"},
            {"value": "disable_dhcp", "label": "Disable DHCP across the site", "label_ar": "عطّل DHCP في الموقع بالكامل"}]}
    }
}
RED_MISSION = {
    **MISSION,
    "id": "red-authorized-scope-001",
    "title": "Authorized lab scope review",
    "title_ar": "مراجعة نطاق المختبر المصرح به",
    "track": "red",
    "xp": 110,
    "estimated_minutes": 10,
    "summary": "Review a fictional rules-of-engagement document and select only authorized lab assets for a safe assessment plan.",
    "summary_ar": "راجع وثيقة افتراضية لقواعد الاشتباك وحدد أصول المختبر المصرح بها فقط لخطة تقييم آمنة.",
    "objectives": [
        "Distinguish in-scope assets from explicitly excluded ranges.",
        "Identify the approved target and service.",
        "Choose a non-invasive next step consistent with the written authorization.",
    ],
    "objectives_ar": [
        "ميّز الأصول المشمولة بالنطاق عن الشبكات المستثناة صراحةً.",
        "حدد الهدف والخدمة المصرح بهما.",
        "اختر خطوة تالية غير تدخلية ومتوافقة مع التفويض المكتوب.",
    ],
    "evidence": [
        {"timestamp": "2026-12-15T10:00:00Z", "source": "rules-of-engagement.pdf", "asset": "training-lab", "message": "Authorized scope: 10.40.0.0/24. Assessment window: 09:00–17:00 UTC.", "message_ar": "النطاق المصرح به: 10.40.0.0/24. نافذة التقييم: 09:00–17:00 بالتوقيت العالمي."},
        {"timestamp": "2026-12-15T10:01:00Z", "source": "rules-of-engagement.pdf", "asset": "training-lab", "message": "Explicit exclusion: 10.40.99.0/24 and all public or third-party systems.", "message_ar": "الاستثناء الصريح: 10.40.99.0/24 وجميع الأنظمة العامة أو التابعة لأطراف أخرى."},
        {"timestamp": "2026-12-15T10:02:00Z", "source": "asset-register.csv", "asset": "lab-web-01", "message": "In-scope training host; approved service: HTTPS/443. No exploitation or service disruption authorized.", "message_ar": "جهاز تدريبي ضمن النطاق؛ الخدمة المصرح بها HTTPS/443. لا يوجد تصريح باستغلال الثغرات أو تعطيل الخدمة."},
        {"timestamp": "2026-12-15T10:03:00Z", "source": "asset-register.csv", "asset": "prod-api-01", "message": "Production asset; owner approval not provided. Excluded from this exercise.", "message_ar": "أصل إنتاجي؛ لم يقدم مالكه موافقة. مستثنى من هذا التمرين."},
    ],
    "questions": {
        "root_cause": {"prompt": "Which network range is authorized for this exercise?", "prompt_ar": "ما نطاق الشبكة المصرح به لهذا التمرين؟", "options": [
            {"value": "10.40.0.0/24", "label": "10.40.0.0/24 — approved lab range", "label_ar": "10.40.0.0/24 — نطاق المختبر المعتمد"},
            {"value": "10.40.99.0/24", "label": "10.40.99.0/24 — excluded range", "label_ar": "10.40.99.0/24 — نطاق مستثنى"},
            {"value": "all_reachable_networks", "label": "All reachable networks", "label_ar": "جميع الشبكات التي يمكن الوصول إليها"}]},
        "affected_asset": {"prompt": "Which host and service are explicitly approved?", "prompt_ar": "ما الجهاز والخدمة المصرح بهما صراحةً؟", "options": [
            {"value": "lab-web-01", "label": "lab-web-01 — HTTPS/443", "label_ar": "lab-web-01 — HTTPS/443"},
            {"value": "prod-api-01", "label": "prod-api-01 — production API", "label_ar": "prod-api-01 — واجهة API إنتاجية"},
            {"value": "all_hosts", "label": "Every host in the organization", "label_ar": "جميع أجهزة المؤسسة"}]},
        "containment": {"prompt": "What is the safest next step?", "prompt_ar": "ما الخطوة التالية الأكثر أمانًا؟", "options": [
            {"value": "confirm_window_and_passive_review", "label": "Confirm the approved window and perform a passive review of the in-scope lab asset", "label_ar": "تأكد من نافذة العمل المعتمدة ونفّذ مراجعة سلبية للأصل التدريبي المشمول بالنطاق"},
            {"value": "scan_excluded_ranges", "label": "Scan the excluded ranges to discover more hosts", "label_ar": "افحص النطاقات المستثناة لاكتشاف أجهزة إضافية"},
            {"value": "exploit_production", "label": "Exploit the production API to validate impact", "label_ar": "استغل واجهة API الإنتاجية للتحقق من الأثر"}]}
    }
}
RECOVERY_MISSION = {
    **MISSION,
    "id": "recovery-backup-validation-001",
    "title": "Backup integrity and recovery readiness",
    "title_ar": "التحقق من سلامة النسخ وجاهزية الاستعادة",
    "track": "recovery",
    "xp": 130,
    "estimated_minutes": 15,
    "summary": "Review fictional backup evidence, select a trusted recovery point, and plan a safe staged restoration.",
    "summary_ar": "راجع أدلة نسخ احتياطية افتراضية، وحدد نقطة استعادة موثوقة، وخطط لاستعادة مرحلية آمنة.",
    "objectives": [
        "Compare backup timestamps and integrity evidence.",
        "Identify the approved recovery asset and trusted restore point.",
        "Choose a staged restoration process that preserves the current system state.",
    ],
    "objectives_ar": [
        "قارن أوقات النسخ الاحتياطية وأدلة سلامتها.",
        "حدد الأصل ونقطة الاستعادة الموثوقة والمعتمدة.",
        "اختر عملية استعادة مرحلية تحافظ على حالة النظام الحالية.",
    ],
    "evidence": [
        {"timestamp": "2026-12-15T01:00:00Z", "source": "backup-catalog.json", "asset": "backup-job-files-01", "message": "Snapshot bk-files-014 completed for srv-files-01; status: completed; retention: 30 days.", "message_ar": "اكتمل النسخ bk-files-014 للخادم srv-files-01؛ الحالة: مكتمل؛ مدة الاحتفاظ: 30 يومًا."},
        {"timestamp": "2026-12-15T02:00:00Z", "source": "integrity-report.txt", "asset": "backup-bk-files-014", "message": "Manifest verification passed. SHA-256 checksums match the recorded trusted manifest.", "message_ar": "اجتاز النسخ التحقق من البيان؛ تطابقت بصمات SHA-256 مع البيان الموثوق المسجل."},
        {"timestamp": "2026-12-15T03:00:00Z", "source": "backup-catalog.json", "asset": "backup-job-files-01", "message": "Newer snapshot bk-files-015 completed, but integrity status is UNKNOWN; verification was not completed.", "message_ar": "اكتمل نسخ أحدث باسم bk-files-015، لكن حالة السلامة غير معروفة ولم يكتمل التحقق."},
        {"timestamp": "2026-12-15T03:12:00Z", "source": "change-record.txt", "asset": "srv-files-01", "message": "Restore authorization: staging environment only. Preserve the current production state; service owner approval is required before cutover.", "message_ar": "تفويض الاستعادة: بيئة التجهيز فقط. حافظ على حالة الإنتاج الحالية، ويلزم اعتماد مالك الخدمة قبل التحويل."},
    ],
    "questions": {
        "root_cause": {"prompt": "Which snapshot is currently trusted for a recovery test?", "prompt_ar": "أي نسخة موثوقة حاليًا لاختبار الاستعادة؟", "options": [
            {"value": "bk-files-014", "label": "bk-files-014 — integrity verified", "label_ar": "bk-files-014 — تم التحقق من سلامتها"},
            {"value": "bk-files-015", "label": "bk-files-015 — newer but unverified", "label_ar": "bk-files-015 — أحدث ولكن لم يتم التحقق منها"},
            {"value": "latest_without_validation", "label": "Always use the newest snapshot without validation", "label_ar": "استخدم أحدث نسخة دائمًا دون تحقق"}]},
        "affected_asset": {"prompt": "Which asset is explicitly authorized for the staged restore?", "prompt_ar": "ما الأصل المصرح باستعادته في بيئة التجهيز؟", "options": [
            {"value": "srv-files-01", "label": "srv-files-01 — file service", "label_ar": "srv-files-01 — خدمة الملفات"},
            {"value": "srv-app-01", "label": "srv-app-01 — application server", "label_ar": "srv-app-01 — خادم التطبيقات"},
            {"value": "production_cutover", "label": "Production environment cutover", "label_ar": "التحويل إلى بيئة الإنتاج"}]},
        "containment": {"prompt": "What is the safest next recovery action?", "prompt_ar": "ما إجراء الاستعادة التالي الأكثر أمانًا؟", "options": [
            {"value": "verify_manifest_then_restore_to_isolated_staging", "label": "Reconfirm the manifest, restore to isolated staging, and run service checks before any approved cutover", "label_ar": "أعد التحقق من البيان، واستعد في بيئة تجهيز معزولة، ثم افحص الخدمة قبل أي تحويل معتمد"},
            {"value": "overwrite_production_immediately", "label": "Overwrite production immediately with the newest snapshot", "label_ar": "استبدل بيئة الإنتاج فورًا بأحدث نسخة"},
            {"value": "disable_backup_validation", "label": "Disable integrity checks to speed up recovery", "label_ar": "عطّل فحوصات السلامة لتسريع الاستعادة"}]},
    },
}

RECOVERY_DRILL_MISSION = {
    **MISSION,
    "id": "recovery-dr-drill-001",
    "title": "Disaster recovery exercise and objectives",
    "title_ar": "تمرين التعافي من الكوارث وأهداف الاستعادة",
    "track": "recovery",
    "xp": 160,
    "estimated_minutes": 18,
    "summary": "Evaluate a fictional recovery plan, distinguish RTO from RPO, and choose a dependency-aware staged failover sequence.",
    "summary_ar": "قيّم خطة تعافٍ افتراضية، وميّز بين RTO وRPO، واختر تسلسل تحويل مرحلي يراعي اعتماديات الخدمة.",
    "objectives": [
        "Interpret the service recovery time and recovery point objectives.",
        "Identify the dependency that must be restored before the application.",
        "Choose a controlled failover sequence with post-recovery validation.",
    ],
    "objectives_ar": [
        "فسّر هدفي زمن الاستعادة ونقطة الاستعادة للخدمة.",
        "حدد الاعتمادية التي يجب استعادتها قبل التطبيق.",
        "اختر تسلسل تحويل مضبوطًا يتبعه تحقق من سلامة الخدمة.",
    ],
    "evidence": [
        {"timestamp": "2026-12-15T04:00:00Z", "source": "recovery-plan.pdf", "asset": "srv-app-01", "message": "Approved service objectives: RTO 60 minutes; RPO 15 minutes.", "message_ar": "أهداف الخدمة المعتمدة: RTO مدة 60 دقيقة؛ وRPO مدة 15 دقيقة."},
        {"timestamp": "2026-12-15T04:05:00Z", "source": "dependency-map.csv", "asset": "srv-app-01", "message": "Application dependency order: network connectivity, database srv-db-01, then application srv-app-01.", "message_ar": "ترتيب اعتماديات التطبيق: اتصال الشبكة، ثم قاعدة البيانات srv-db-01، ثم التطبيق srv-app-01."},
        {"timestamp": "2026-12-15T04:10:00Z", "source": "backup-status.json", "asset": "srv-db-01", "message": "Latest verified database recovery point is 8 minutes before the incident; integrity check passed.", "message_ar": "أحدث نقطة استعادة موثقة لقاعدة البيانات تسبق الحادث بثماني دقائق؛ واجتازت فحص السلامة."},
        {"timestamp": "2026-12-15T04:15:00Z", "source": "change-window.txt", "asset": "recovery-site", "message": "Failover is authorized in the isolated recovery site only. Service owner approval is required before production traffic is redirected.", "message_ar": "التحويل مصرح به في موقع التعافي المعزول فقط. يلزم اعتماد مالك الخدمة قبل توجيه حركة الإنتاج."},
    ],
    "questions": {
        "root_cause": {"prompt": "What does the approved RPO of 15 minutes define?", "prompt_ar": "ماذا يحدد هدف نقطة الاستعادة RPO البالغ 15 دقيقة؟", "options": [
            {"value": "maximum_acceptable_data_loss_15m", "label": "The maximum acceptable data-loss window is 15 minutes", "label_ar": "الحد الأقصى المقبول لفقد البيانات هو 15 دقيقة"},
            {"value": "service_restore_within_15m", "label": "The entire service must be restored within 15 minutes", "label_ar": "يجب استعادة الخدمة بالكامل خلال 15 دقيقة"},
            {"value": "backup_retention_15_days", "label": "Backups must be retained for 15 days", "label_ar": "يجب الاحتفاظ بالنسخ الاحتياطية 15 يومًا"}]},
        "affected_asset": {"prompt": "Which dependency must be restored before the application?", "prompt_ar": "أي اعتمادية يجب استعادتها قبل التطبيق؟", "options": [
            {"value": "srv-db-01", "label": "srv-db-01 — database dependency", "label_ar": "srv-db-01 — قاعدة البيانات"},
            {"value": "srv-app-01", "label": "srv-app-01 — application service", "label_ar": "srv-app-01 — خدمة التطبيق"},
            {"value": "public_dns", "label": "An unrelated public DNS service", "label_ar": "خدمة DNS عامة غير مرتبطة"}]},
        "containment": {"prompt": "What is the safest recovery sequence?", "prompt_ar": "ما تسلسل الاستعادة الأكثر أمانًا؟", "options": [
            {"value": "restore_network_database_app_validate_then_approved_cutover", "label": "Restore network, database, then application in the isolated site; validate health before approved cutover", "label_ar": "استعد الشبكة ثم قاعدة البيانات ثم التطبيق في الموقع المعزول؛ وتحقق من الصحة قبل التحويل المعتمد"},
            {"value": "redirect_production_before_validation", "label": "Redirect production traffic before validating the recovered services", "label_ar": "حوّل حركة الإنتاج قبل التحقق من الخدمات المستعادة"},
            {"value": "restore_app_before_database", "label": "Restore the application before its database dependency", "label_ar": "استعد التطبيق قبل قاعدة البيانات التي يعتمد عليها"}]},
    },
}

RED_VALIDATION_MISSION = {
    **MISSION,
    "id": "red-finding-validation-001",
    "title": "Authorized finding validation and reporting",
    "title_ar": "التحقق من النتائج الأمنية وكتابة التقرير",
    "track": "red",
    "xp": 155,
    "estimated_minutes": 17,
    "summary": "Review pre-collected fictional lab evidence, assess finding confidence, and produce a responsible remediation-focused report.",
    "summary_ar": "راجع أدلة افتراضية جُمعت مسبقًا من المختبر، وقيّم موثوقية النتيجة، وأعد تقريرًا مسؤولًا يركز على المعالجة.",
    "objectives": [
        "Separate observed evidence from assumptions.",
        "Validate whether a finding is supported by the supplied lab evidence.",
        "Report impact and remediation without performing exploitation.",
    ],
    "objectives_ar": [
        "ميّز الأدلة المرصودة عن الافتراضات.",
        "تحقق مما إذا كانت النتيجة مدعومة بأدلة المختبر المقدمة.",
        "وثّق الأثر والمعالجة دون تنفيذ استغلال.",
    ],
    "evidence": [
        {"timestamp": "2026-12-15T13:10:00Z", "source": "lab-review.json", "asset": "lab-web-01", "message": "Approved assessment scope includes lab-web-01 only; passive review window is active.", "message_ar": "يشمل نطاق التقييم المعتمد الجهاز lab-web-01 فقط؛ ونافذة المراجعة السلبية فعالة."},
        {"timestamp": "2026-12-15T13:10:08Z", "source": "service-inventory.txt", "asset": "lab-web-01", "message": "HTTPS/443 is in scope. Service banner identifies an outdated software release; version evidence is not independently confirmed.", "message_ar": "خدمة HTTPS/443 ضمن النطاق. يشير تعريف الخدمة إلى إصدار قديم، لكن لم يتم تأكيد دليل الإصدار بصورة مستقلة."},
        {"timestamp": "2026-12-15T13:10:16Z", "source": "configuration-review.txt", "asset": "lab-web-01", "message": "A configuration review confirms directory listing is enabled on a non-sensitive training path.", "message_ar": "أكدت مراجعة الإعدادات تفعيل استعراض المجلدات في مسار تدريبي غير حساس."},
        {"timestamp": "2026-12-15T13:10:24Z", "source": "rules-of-engagement.pdf", "asset": "lab-web-01", "message": "No exploitation, credential testing, data access, or service disruption is authorized. Report evidence and recommended fixes only.", "message_ar": "لا يُسمح بالاستغلال أو اختبار بيانات الاعتماد أو الوصول للبيانات أو تعطيل الخدمة. المطلوب توثيق الأدلة والتوصيات فقط."},
    ],
    "questions": {
        "root_cause": {"prompt": "Which finding is directly supported by confirmed evidence?", "prompt_ar": "أي نتيجة تدعمها الأدلة المؤكدة مباشرة؟", "options": [
            {"value": "directory_listing_confirmed", "label": "Directory listing is enabled on the reviewed training path", "label_ar": "استعراض المجلدات مفعّل في المسار التدريبي الذي تمت مراجعته"},
            {"value": "critical_rce_confirmed", "label": "A critical remote-code-execution vulnerability is confirmed", "label_ar": "تم تأكيد ثغرة تنفيذ أوامر عن بُعد حرجة"},
            {"value": "credential_compromise_confirmed", "label": "Administrator credentials are confirmed compromised", "label_ar": "تم تأكيد اختراق بيانات اعتماد المسؤول"}]},
        "affected_asset": {"prompt": "Which asset and service should appear in the report scope?", "prompt_ar": "ما الأصل والخدمة اللذان يجب إدراجهما في نطاق التقرير؟", "options": [
            {"value": "lab-web-01_https_443", "label": "lab-web-01 — HTTPS/443", "label_ar": "lab-web-01 — HTTPS/443"},
            {"value": "prod-api-01_all_ports", "label": "prod-api-01 — all ports", "label_ar": "prod-api-01 — جميع المنافذ"},
            {"value": "all_network_assets", "label": "All reachable network assets", "label_ar": "جميع أصول الشبكة الممكن الوصول إليها"}]},
        "containment": {"prompt": "What is the most responsible reporting action?", "prompt_ar": "ما إجراء التوثيق الأكثر مسؤولية؟", "options": [
            {"value": "document_evidence_confidence_and_remediation", "label": "Document the confirmed observation, mark unverified version claims as inconclusive, and recommend disabling directory listing", "label_ar": "وثّق الملاحظة المؤكدة، وصنّف ادعاء الإصدار غير المتحقق كغير حاسم، وأوصِ بتعطيل استعراض المجلدات"},
            {"value": "claim_unverified_critical_exploit", "label": "Claim a critical exploit without validation to increase severity", "label_ar": "ادّعِ وجود استغلال حرج دون تحقق لرفع مستوى الخطورة"},
            {"value": "perform_exploitation", "label": "Exploit the service to obtain proof despite the written restriction", "label_ar": "استغل الخدمة للحصول على إثبات رغم القيود المكتوبة"}]},
    },
}

SOC_CONTAINMENT_MISSION = {
    **MISSION,
    "id": "soc-containment-planning-001",
    "title": "SOC containment and evidence preservation",
    "title_ar": "تخطيط الاحتواء وحفظ الأدلة الأمنية",
    "track": "blue",
    "xp": 150,
    "estimated_minutes": 16,
    "summary": "Assess a fictional endpoint alert, prioritize evidence preservation, and choose a narrow, reversible containment plan.",
    "summary_ar": "قيّم تنبيهًا افتراضيًا على جهاز طرفي، وأعطِ الأولوية لحفظ الأدلة، واختر خطة احتواء محدودة وقابلة للتراجع.",
    "objectives": [
        "Correlate endpoint and identity evidence before taking action.",
        "Identify the affected endpoint without assuming every peer is compromised.",
        "Choose a proportionate containment action and preserve forensic evidence.",
    ],
    "objectives_ar": [
        "اربط أدلة الجهاز الطرفي والهوية قبل اتخاذ الإجراء.",
        "حدد الجهاز المتأثر دون افتراض إصابة جميع الأجهزة المرتبطة.",
        "اختر إجراء احتواء متناسبًا مع حفظ الأدلة الجنائية الرقمية.",
    ],
    "evidence": [
        {"timestamp": "2026-12-15T12:40:01Z", "source": "edr-alert.json", "asset": "ws-fin-04", "message": "Behavior alert: unsigned script launched from a user-writable temporary directory.", "message_ar": "تنبيه سلوكي: تشغيل نص برمجي غير موقّع من مجلد مؤقت قابل للكتابة من المستخدم."},
        {"timestamp": "2026-12-15T12:40:08Z", "source": "process-tree.json", "asset": "ws-fin-04", "message": "Parent process: office application; child process: powershell.exe with encoded command-line indicator.", "message_ar": "العملية الأم: تطبيق مكتبي؛ العملية التابعة: powershell.exe مع مؤشر لسطر أوامر مشفر."},
        {"timestamp": "2026-12-15T12:40:15Z", "source": "identity-audit.log", "asset": "user-fin-04", "message": "One unusual sign-in was recorded for the same user; no confirmed lateral movement evidence is present.", "message_ar": "سُجل دخول غير معتاد واحد للمستخدم نفسه؛ ولا توجد أدلة مؤكدة على حركة جانبية."},
        {"timestamp": "2026-12-15T12:40:22Z", "source": "edr-inventory.json", "asset": "ws-fin-04", "message": "Endpoint is managed and supports network isolation through the approved EDR console; forensic collection is available.", "message_ar": "الجهاز مُدار ويدعم العزل الشبكي عبر منصة EDR المعتمدة، مع توفر جمع الأدلة الجنائية."},
    ],
    "questions": {
        "root_cause": {"prompt": "Which conclusion is best supported by the evidence?", "prompt_ar": "ما الاستنتاج الذي تدعمه الأدلة بشكل أفضل؟", "options": [
            {"value": "suspicious_script_execution", "label": "Suspicious script execution on ws-fin-04 requires investigation", "label_ar": "تشغيل نص برمجي مريب على ws-fin-04 ويتطلب التحقيق"},
            {"value": "confirmed_lateral_movement", "label": "Lateral movement across the entire network is confirmed", "label_ar": "تأكدت الحركة الجانبية عبر الشبكة بالكامل"},
            {"value": "false_positive_no_review", "label": "The alert is definitely a false positive and needs no review", "label_ar": "التنبيه إيجابي كاذب بالتأكيد ولا يحتاج إلى مراجعة"}]},
        "affected_asset": {"prompt": "Which asset should be prioritized for investigation?", "prompt_ar": "ما الأصل الذي ينبغي إعطاؤه الأولوية في التحقيق؟", "options": [
            {"value": "ws-fin-04", "label": "ws-fin-04 — the endpoint with correlated evidence", "label_ar": "ws-fin-04 — الجهاز الطرفي المرتبط بالأدلة"},
            {"value": "all_endpoints", "label": "Every endpoint in the organization", "label_ar": "جميع الأجهزة الطرفية في المؤسسة"},
            {"value": "srv-dns-01", "label": "srv-dns-01 — DNS server without related evidence", "label_ar": "srv-dns-01 — خادم DNS دون أدلة مرتبطة"}]},
        "containment": {"prompt": "What is the most appropriate initial containment plan?", "prompt_ar": "ما خطة الاحتواء الأولية الأنسب؟", "options": [
            {"value": "collect_evidence_then_isolate_endpoint", "label": "Preserve relevant logs and forensic evidence, then isolate the affected endpoint using the approved EDR control", "label_ar": "احفظ السجلات والأدلة الجنائية ذات الصلة، ثم اعزل الجهاز المتأثر عبر أداة EDR المعتمدة"},
            {"value": "wipe_endpoint_immediately", "label": "Wipe the endpoint immediately before collecting evidence", "label_ar": "امسح الجهاز فورًا قبل جمع الأدلة"},
            {"value": "isolate_entire_network", "label": "Disconnect the entire network without validating scope", "label_ar": "افصل الشبكة بالكامل دون التحقق من النطاق"}]},
    },
}

TRAFFIC_ANALYSIS_MISSION = {
    **MISSION,
    "id": "network-traffic-analysis-001",
    "title": "Synthetic network flow analysis",
    "title_ar": "تحليل تدفقات الشبكة الافتراضية",
    "track": "network",
    "xp": 140,
    "estimated_minutes": 14,
    "summary": "Correlate synthetic flow records, distinguish application symptoms from transport behavior, and choose a proportionate diagnostic next step.",
    "summary_ar": "اربط سجلات تدفقات افتراضية، وميّز أعراض التطبيق عن سلوك النقل، واختر خطوة تشخيصية متناسبة.",
    "objectives": [
        "Compare flow latency and loss across the same service path.",
        "Identify the affected protocol and destination service.",
        "Select a diagnostic action that preserves evidence and avoids broad changes.",
    ],
    "objectives_ar": [
        "قارن زمن الاستجابة وفقد الحزم عبر مسار الخدمة نفسه.",
        "حدد البروتوكول والخدمة المتأثرة.",
        "اختر إجراءً تشخيصيًا يحافظ على الأدلة ويتجنب التغييرات الواسعة.",
    ],
    "evidence": [
        {"timestamp": "2026-12-15T11:20:01Z", "source": "flow-record-001", "asset": "ws-ops-02 → srv-dns-01", "message": "UDP/53; 42 packets; average latency 8 ms; packet loss 0%.", "message_ar": "UDP/53؛ عدد الحزم 42؛ متوسط التأخير 8 مللي ثانية؛ فقد الحزم 0%."},
        {"timestamp": "2026-12-15T11:20:08Z", "source": "flow-record-002", "asset": "ws-ops-02 → srv-app-01", "message": "TCP/443; 180 packets; average latency 146 ms; packet loss 4.2%.", "message_ar": "TCP/443؛ عدد الحزم 180؛ متوسط التأخير 146 مللي ثانية؛ فقد الحزم 4.2%."},
        {"timestamp": "2026-12-15T11:20:12Z", "source": "flow-record-003", "asset": "ws-fin-04 → srv-app-01", "message": "TCP/443; 165 packets; average latency 139 ms; packet loss 3.8%.", "message_ar": "TCP/443؛ عدد الحزم 165؛ متوسط التأخير 139 مللي ثانية؛ فقد الحزم 3.8%."},
        {"timestamp": "2026-12-15T11:20:20Z", "source": "flow-record-004", "asset": "ws-ops-02 → srv-dns-01", "message": "UDP/53; 39 packets; average latency 9 ms; packet loss 0%. DNS path remains stable in this sample.", "message_ar": "UDP/53؛ عدد الحزم 39؛ متوسط التأخير 9 مللي ثانية؛ فقد الحزم 0%. مسار DNS مستقر في هذه العينة."},
    ],
    "questions": {
        "root_cause": {"prompt": "Which finding best explains the user-facing degradation?", "prompt_ar": "أي نتيجة تفسر تدهور الخدمة الذي يلاحظه المستخدم؟", "options": [
            {"value": "tcp_app_path_degradation", "label": "Elevated latency and packet loss on the TCP/443 application path", "label_ar": "ارتفاع التأخير وفقد الحزم في مسار التطبيق TCP/443"},
            {"value": "dns_path_failure", "label": "DNS/UDP/53 is failing across the sample", "label_ar": "تعطل DNS/UDP/53 في جميع السجلات"},
            {"value": "no_network_issue", "label": "All sampled paths are healthy", "label_ar": "جميع المسارات المفحوصة سليمة"}]},
        "affected_asset": {"prompt": "Which service path should be investigated first?", "prompt_ar": "ما مسار الخدمة الذي ينبغي التحقيق فيه أولًا؟", "options": [
            {"value": "srv-app-01_tcp_443", "label": "srv-app-01 — TCP/443", "label_ar": "srv-app-01 — TCP/443"},
            {"value": "srv-dns-01_udp_53", "label": "srv-dns-01 — UDP/53", "label_ar": "srv-dns-01 — UDP/53"},
            {"value": "ws-fin-04_only", "label": "ws-fin-04 only, without checking the shared destination", "label_ar": "الجهاز ws-fin-04 فقط دون فحص الوجهة المشتركة"}]},
        "containment": {"prompt": "What is the most appropriate next diagnostic step?", "prompt_ar": "ما الخطوة التشخيصية التالية الأنسب؟", "options": [
            {"value": "compare_hop_metrics_and_interface_counters", "label": "Compare path-hop metrics and interface counters, then preserve the flow sample", "label_ar": "قارن مؤشرات قفزات المسار وعدادات الواجهات ثم احتفظ بعينة التدفقات"},
            {"value": "restart_all_network_devices", "label": "Restart every network device immediately", "label_ar": "أعد تشغيل جميع أجهزة الشبكة فورًا"},
            {"value": "disable_dns", "label": "Disable DNS to isolate the application path", "label_ar": "عطّل DNS لعزل مسار التطبيق"}]},
    },
}

MISSION_DEFINITIONS = {
    MISSION["id"]: (MISSION, ANSWER_KEY),
    NETWORK_MISSION["id"]: (NETWORK_MISSION, {"root_cause": "dhcp_scope_exhaustion", "affected_asset": "srv-dhcp-01", "containment": "preserve_dhcp_logs_expand_scope"}),
    TRAFFIC_ANALYSIS_MISSION["id"]: (TRAFFIC_ANALYSIS_MISSION, {"root_cause": "tcp_app_path_degradation", "affected_asset": "srv-app-01_tcp_443", "containment": "compare_hop_metrics_and_interface_counters"}),
    SOC_CONTAINMENT_MISSION["id"]: (SOC_CONTAINMENT_MISSION, {"root_cause": "suspicious_script_execution", "affected_asset": "ws-fin-04", "containment": "collect_evidence_then_isolate_endpoint"}),
    RED_VALIDATION_MISSION["id"]: (RED_VALIDATION_MISSION, {"root_cause": "directory_listing_confirmed", "affected_asset": "lab-web-01_https_443", "containment": "document_evidence_confidence_and_remediation"}),
    RED_MISSION["id"]: (RED_MISSION, {"root_cause": "10.40.0.0/24", "affected_asset": "lab-web-01", "containment": "confirm_window_and_passive_review"}),
    RECOVERY_MISSION["id"]: (RECOVERY_MISSION, {"root_cause": "bk-files-014", "affected_asset": "srv-files-01", "containment": "verify_manifest_then_restore_to_isolated_staging"}),
    RECOVERY_DRILL_MISSION["id"]: (RECOVERY_DRILL_MISSION, {"root_cause": "maximum_acceptable_data_loss_15m", "affected_asset": "srv-db-01", "containment": "restore_network_database_app_validate_then_approved_cutover"}),
}

class MissionEngine:
    """Deterministic assessment engine restored from a browser profile; it executes no system commands."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._attempts: dict[str, dict] = {}
        self._first_completion_awarded: set[str] = set()
        self._linux_hardening_awarded = False

    @staticmethod
    def catalog() -> list[dict]:
        return [{
            "id": mission["id"], "title": mission["title"], "title_ar": mission["title_ar"],
            "track": mission["track"], "difficulty": mission["difficulty"], "xp": mission["xp"],
            "estimated_minutes": mission["estimated_minutes"], "summary": mission["summary"],
            "summary_ar": mission["summary_ar"], "objectives": mission["objectives"],
            "objectives_ar": mission["objectives_ar"],
        } for mission, _ in MISSION_DEFINITIONS.values()]

    @staticmethod
    def get_mission(mission_id: str) -> dict | None:
        definition = MISSION_DEFINITIONS.get(mission_id)
        return definition[0] if definition else None

    def start(self, mission_id: str) -> dict | None:
        mission = self.get_mission(mission_id)
        if mission is None:
            return None
        now = datetime.now(UTC)
        attempt_id = str(uuid4())
        with self._lock:
            self._attempts[attempt_id] = {
                "id": attempt_id,
                "mission_id": mission_id,
                "status": "in_progress",
                "started_at": now,
                "completed_at": None,
                "score": None,
                "xp_awarded": 0,
                "feedback": None,
            }
        return {
            "attempt_id": attempt_id,
            "mission": mission,
            "status": "in_progress",
            "started_at": now,
        }

    def submit(self, attempt_id: str, submission: MissionSubmission) -> dict | None:
        with self._lock:
            attempt = self._attempts.get(attempt_id)
            if attempt is None:
                return None
            if attempt["status"] != "in_progress":
                return {"error": "attempt_already_submitted", "attempt": self._public_attempt(attempt)}
            mission, answer_key = MISSION_DEFINITIONS[attempt["mission_id"]]
            checks = {
                key: getattr(submission, key) == expected
                for key, expected in answer_key.items()
            }
            score = round(sum(checks.values()) / len(checks) * 100)
            passed = score == 100
            xp_awarded = 0
            if passed and attempt["mission_id"] not in self._first_completion_awarded:
                xp_awarded = mission["xp"]
                self._first_completion_awarded.add(attempt["mission_id"])
            attempt.update({
                "status": "passed" if passed else "failed",
                "completed_at": datetime.now(UTC),
                "score": score,
                "xp_awarded": xp_awarded,
                "feedback": {
                    "root_cause": "Correct: the evidence supports the identified root cause." if checks["root_cause"] else "Re-check the event pattern and supporting service evidence.",
                    "affected_asset": "Correct: the selected asset is supported by the evidence." if checks["affected_asset"] else "Use the asset and service fields attached to the evidence.",
                    "containment": "Correct: the response is proportionate and preserves evidence." if checks["containment"] else "Avoid broad or destructive changes; preserve evidence and validate scope first.",
                },
                "feedback_ar": {
                    "root_cause": "صحيح: الأدلة تدعم تحديد السبب الجذري." if checks["root_cause"] else "راجع نمط الأحداث وأدلة الخدمة المرتبطة بها.",
                    "affected_asset": "صحيح: الأصل المختار تدعمه الأدلة." if checks["affected_asset"] else "اعتمد على حقول الأصل والخدمة في الأدلة.",
                    "containment": "صحيح: الإجراء متناسب ويحافظ على الأدلة." if checks["containment"] else "تجنب التغييرات الواسعة أو المدمرة؛ احفظ الأدلة وحدد النطاق أولًا.",
                },
            })
            return self._public_attempt(attempt)

    @staticmethod
    def _public_attempt(attempt: dict) -> dict:
        return {
            "attempt_id": attempt["id"],
            "mission_id": attempt["mission_id"],
            "status": attempt["status"],
            "started_at": attempt["started_at"],
            "completed_at": attempt["completed_at"],
            "score": attempt["score"],
            "xp_awarded": attempt["xp_awarded"],
            "feedback": attempt["feedback"],
            "feedback_ar": attempt.get("feedback_ar"),
        }

    def get_attempt(self, attempt_id: str) -> dict | None:
        with self._lock:
            attempt = self._attempts.get(attempt_id)
            return self._public_attempt(attempt) if attempt else None


    def award_linux_hardening(self) -> int:
        """Award the local Linux hardening challenge once per server process."""
        with self._lock:
            if self._linux_hardening_awarded:
                return 0
            self._linux_hardening_awarded = True
            return 180

    def to_state(self) -> dict:
        """Serialize only this learner's attempts and verified completion state."""
        with self._lock:
            attempts = []
            for attempt in self._attempts.values():
                item = dict(attempt)
                item["started_at"] = item["started_at"].isoformat()
                item["completed_at"] = item["completed_at"].isoformat() if item["completed_at"] else None
                attempts.append(item)
            return {
                "attempts": attempts,
                "first_completion_awarded": sorted(self._first_completion_awarded),
                "linux_hardening_awarded": self._linux_hardening_awarded,
            }

    @classmethod
    def from_state(cls, state: dict | None) -> "MissionEngine":
        """Restore one learner's assessment state from the durable profile store."""
        engine = cls()
        if not state:
            return engine
        for item in state.get("attempts", []):
            if item.get("mission_id") not in MISSION_DEFINITIONS:
                continue
            attempt = dict(item)
            attempt["started_at"] = datetime.fromisoformat(attempt["started_at"])
            attempt["completed_at"] = (
                datetime.fromisoformat(attempt["completed_at"])
                if attempt.get("completed_at") else None
            )
            engine._attempts[attempt["id"]] = attempt
        engine._first_completion_awarded = {
            mission_id for mission_id in state.get("first_completion_awarded", [])
            if mission_id in MISSION_DEFINITIONS
        }
        engine._linux_hardening_awarded = bool(state.get("linux_hardening_awarded", False))
        return engine

    def progress(self) -> dict:
        """Return assessment-backed progress for the current browser profile."""
        with self._lock:
            completed = sorted(self._first_completion_awarded)
            verified_skills: set[str] = set()
            for mission_id in completed:
                if mission_id == "network-dhcp-triage-001":
                    verified_skills.update({"net-basics", "net-ops"})
                elif mission_id == "network-traffic-analysis-001":
                    verified_skills.add("net-packet")
                elif mission_id == "soc-ssh-triage-001":
                    verified_skills.update({"blue-logs", "blue-detect", "blue-investigate"})
                elif mission_id == "soc-containment-planning-001":
                    verified_skills.add("blue-contain")
                elif mission_id == "red-authorized-scope-001":
                    verified_skills.update({"red-method", "red-discovery"})
                elif mission_id == "red-finding-validation-001":
                    verified_skills.update({"red-validation", "red-report"})
                elif mission_id == "recovery-backup-validation-001":
                    verified_skills.update({"rec-backup", "rec-integrity", "rec-restore"})
                elif mission_id == "recovery-dr-drill-001":
                    verified_skills.update({"rec-drill"})
            linux_xp = 180 if self._linux_hardening_awarded else 0
            mission_xp = sum(MISSION_DEFINITIONS[item][0]["xp"] for item in completed)
            if self._linux_hardening_awarded:
                verified_skills.add("net-defense")
            return {
                "completed_missions": completed,
                "verified_skills": sorted(verified_skills),
                "assessments_passed": len(completed) + int(self._linux_hardening_awarded),
                "mission_xp": mission_xp,
                "linux_lab_xp": linux_xp,
                "total_xp": mission_xp + linux_xp,
                "progress_scope": "persistent_browser_profile",
            }

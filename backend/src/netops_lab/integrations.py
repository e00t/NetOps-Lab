"""Informational catalog for optional external network lab platforms."""

INTEGRATIONS = [
    {
        "id": "containerlab",
        "name": "Containerlab",
        "summary": "Build container-based network topologies and manage lab lifecycle on a Linux host.",
        "summary_ar": "أنشئ طوبولوجيا شبكات باستخدام الحاويات وأدر دورة حياة المختبر على مضيف Linux.",
        "mode": "optional_external_lab",
        "status": "not_connected",
        "docs_url": "https://containerlab.dev/",
        "capabilities": ["Topology as code", "Container-based nodes", "Lab lifecycle"],
        "capabilities_ar": ["الطوبولوجيا البرمجية", "عُقد بالحاويات", "إدارة المختبر"],
    },
    {
        "id": "gns3",
        "name": "GNS3",
        "summary": "Design and emulate multi-vendor network topologies with a graphical lab workspace.",
        "summary_ar": "صمّم وحاكِ طوبولوجيا شبكات متعددة الشركات المصنّعة ضمن بيئة مختبر رسومية.",
        "mode": "optional_external_lab",
        "status": "not_connected",
        "docs_url": "https://docs.gns3.com/",
        "capabilities": ["Visual topology", "Network emulation", "Packet-level labs"],
        "capabilities_ar": ["طوبولوجيا مرئية", "محاكاة الشبكات", "مختبرات تحليل الحزم"],
    },
    {
        "id": "eve-ng",
        "name": "EVE-NG",
        "summary": "Run advanced multi-vendor network emulation scenarios in a dedicated lab environment.",
        "summary_ar": "شغّل سيناريوهات محاكاة متقدمة لشبكات متعددة الشركات ضمن بيئة مختبر مخصصة.",
        "mode": "optional_external_lab",
        "status": "not_connected",
        "docs_url": "https://www.eve-ng.net/",
        "capabilities": ["Multi-vendor labs", "Virtual appliances", "Advanced scenarios"],
        "capabilities_ar": ["مختبرات متعددة الشركات", "أجهزة افتراضية", "سيناريوهات متقدمة"],
    },
]

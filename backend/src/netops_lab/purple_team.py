from __future__ import annotations

from datetime import UTC, datetime
from threading import RLock

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from .state_store import get_profile_state, set_profile_state

router = APIRouter(prefix="/api/v1/purple", tags=["Purple Team"])

SCENARIO = {
    "id": "purple-ssh-detection-validation-001",
    "title": "Purple Team: validate SSH detection coverage",
    "title_ar": "الفريق البنفسجي: التحقق من تغطية كشف SSH",
    "simulation_only": True,
    "summary": "Correlate a fictional authorized test record with a defensive alert, then choose a measurable validation step.",
    "summary_ar": "اربط سجل اختبار افتراضيًا ومصرحًا به بتنبيه دفاعي، ثم اختر خطوة تحقق قابلة للقياس.",
    "evidence": [
        {"id": "RED-TEST-014", "source": "red-team-exercise", "asset": "lab-linux-01", "message": "Approved SSH authentication test recorded in the isolated training range; no password was accepted.", "message_ar": "سُجل اختبار مصادقة SSH معتمد داخل المختبر المعزول؛ لم تُقبل أي كلمة مرور."},
        {"id": "BLUE-ALERT-021", "source": "mini-siem", "asset": "lab-linux-01", "message": "Rule NET-001 generated a medium-severity alert for a synthetic TCP flow targeting SSH/22.", "message_ar": "أنشأت القاعدة NET-001 تنبيهًا متوسط الخطورة لتدفق TCP اصطناعي يستهدف SSH/22."},
        {"id": "CONTROL-SSH-003", "source": "control-register", "asset": "lab-linux-01", "message": "SSH password authentication is disabled; key-based administration remains approved for the exercise.", "message_ar": "مصادقة SSH بكلمة المرور معطلة؛ وتظل الإدارة بالمفاتيح معتمدة لهذا التمرين."},
        {"id": "CHANGE-REQ-008", "source": "change-record", "asset": "training-range", "message": "The exercise permits evidence review and configuration validation only. No live blocking or production changes are authorized.", "message_ar": "يسمح التمرين بمراجعة الأدلة والتحقق من الإعدادات فقط؛ ولا يسمح بالحظر المباشر أو تعديل الإنتاج."},
    ],
    "questions": {
        "red_finding": {
            "prompt": "Which Red Team record should be correlated with the alert?",
            "prompt_ar": "أي سجل من الفريق الأحمر ينبغي ربطه بالتنبيه؟",
            "options": [
                {"value": "RED-TEST-014", "label": "RED-TEST-014 — approved isolated SSH test", "label_ar": "RED-TEST-014 — اختبار SSH معتمد ومعزول"},
                {"value": "CHANGE-REQ-008", "label": "CHANGE-REQ-008 — change authorization", "label_ar": "CHANGE-REQ-008 — تفويض التغيير"},
                {"value": "CONTROL-SSH-003", "label": "CONTROL-SSH-003 — SSH control register", "label_ar": "CONTROL-SSH-003 — سجل ضوابط SSH"},
            ],
        },
        "blue_detection": {
            "prompt": "Which defensive rule detected the synthetic SSH activity?",
            "prompt_ar": "أي قاعدة دفاعية كشفت نشاط SSH الاصطناعي؟",
            "options": [
                {"value": "NET-001", "label": "NET-001 — synthetic TCP to SSH/22", "label_ar": "NET-001 — تدفق TCP اصطناعي إلى SSH/22"},
                {"value": "NET-002", "label": "NET-002 — latency or packet loss threshold", "label_ar": "NET-002 — حد التأخير أو فقد الحزم"},
                {"value": "NET-003", "label": "NET-003 — multi-asset reach", "label_ar": "NET-003 — الوصول إلى عدة أصول"},
            ],
        },
        "validation_action": {
            "prompt": "What is the safest way to close the Purple Team validation loop?",
            "prompt_ar": "ما الطريقة الأكثر أمانًا لإغلاق حلقة التحقق للفريق البنفسجي؟",
            "options": [
                {"value": "correlate_evidence_and_retest_in_isolated_range", "label": "Correlate both records, document coverage, and repeat the approved test in isolation", "label_ar": "اربط السجلين ووثق التغطية وكرر الاختبار المعتمد داخل البيئة المعزولة"},
                {"value": "block_source_in_production", "label": "Block the source in production immediately", "label_ar": "احظر المصدر في بيئة الإنتاج فورًا"},
                {"value": "disable_detection_rule", "label": "Disable the detection rule to remove the alert", "label_ar": "عطّل قاعدة الكشف لإزالة التنبيه"},
            ],
        },
    },
}

PURPLE_XP = 175
PURPLE_CLOSEOUT_XP = 75
_progress_lock = RLock()


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _load_profile_progress(session_hash: str) -> dict:
    return get_profile_state(session_hash, "purple_team") or {
        "completed": False, "closed_out": False,
        "validation_report": None, "closeout_report": None,
    }


def purple_progress(session_hash: str) -> dict:
    state = _load_profile_progress(session_hash)
    completed = bool(state["completed"])
    closed_out = bool(state["closed_out"])
    return {
        "completed_scenarios": [SCENARIO["id"]] if completed else [],
        "purple_xp": (PURPLE_XP if completed else 0) + (PURPLE_CLOSEOUT_XP if closed_out else 0),
        "assessments_passed": int(completed) + int(closed_out),
        "purple_closeout_completed": closed_out,
    }


ANSWER_KEY = {
    "red_finding": "RED-TEST-014",
    "blue_detection": "NET-001",
    "validation_action": "correlate_evidence_and_retest_in_isolated_range",
}


class PurpleSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    red_finding: str = Field(min_length=1, max_length=80)
    blue_detection: str = Field(min_length=1, max_length=80)
    validation_action: str = Field(min_length=1, max_length=80)


@router.get("/scenarios")
def list_purple_scenarios():
    return {"simulation_only": True, "scenarios": [{
        "id": SCENARIO["id"],
        "title": SCENARIO["title"],
        "title_ar": SCENARIO["title_ar"],
        "summary": SCENARIO["summary"],
        "summary_ar": SCENARIO["summary_ar"],
    }]}


@router.get("/scenarios/{scenario_id}")
def get_purple_scenario(scenario_id: str):
    if scenario_id != SCENARIO["id"]:
        raise HTTPException(status_code=404, detail="Purple Team scenario not found.")
    return SCENARIO


@router.post("/scenarios/{scenario_id}/validate")
def validate_purple_scenario(scenario_id: str, submission: PurpleSubmission, request: Request):
    if scenario_id != SCENARIO["id"]:
        raise HTTPException(status_code=404, detail="Purple Team scenario not found.")
    checks = {
        key: getattr(submission, key) == expected
        for key, expected in ANSWER_KEY.items()
    }
    score = round(sum(checks.values()) / len(checks) * 100)
    passed = score == 100
    xp_awarded = 0
    session_hash = request.state.session_hash
    with _progress_lock:
        state = _load_profile_progress(session_hash)
        state["validation_report"] = {
            "completed_at": _utc_now(), "status": "passed" if passed else "needs_review",
            "score": score, "checks": checks,
        }
        if passed and not state["completed"]:
            state["completed"] = True
            xp_awarded = PURPLE_XP
        set_profile_state(session_hash, "purple_team", state)
    return {
        "scenario_id": scenario_id,
        "simulation_only": True,
        "status": "passed" if passed else "needs_review",
        "score": score,
        "xp_awarded": xp_awarded,
        "checks": checks,
        "feedback": {
            "red_finding": "Correlated the authorized Red Team evidence." if checks["red_finding"] else "Use the approved exercise record, not the change or control register.",
            "blue_detection": "Matched the SSH activity to NET-001." if checks["blue_detection"] else "Review the detection rule descriptions and destination service.",
            "validation_action": "The validation remains isolated, evidence-led, and measurable." if checks["validation_action"] else "Do not change production or disable defensive controls; validate only in the isolated range.",
        },
        "feedback_ar": {
            "red_finding": "تم ربط دليل الفريق الأحمر المعتمد." if checks["red_finding"] else "استخدم سجل الاختبار المعتمد، وليس سجل التغيير أو الضوابط.",
            "blue_detection": "تمت مطابقة نشاط SSH مع القاعدة NET-001." if checks["blue_detection"] else "راجع أوصاف قواعد الكشف والخدمة المستهدفة.",
            "validation_action": "ظل التحقق معزولًا ومعتمدًا على الأدلة وقابلًا للقياس." if checks["validation_action"] else "لا تعدّل الإنتاج ولا تعطّل الضوابط؛ نفّذ التحقق داخل المختبر المعزول فقط.",
        },
    }

 
CLOSEOUT_ANSWER_KEY = {
    "containment": "preserve_evidence_then_isolate_in_lab",
    "recovery_check": "verify_service_health_and_detection_retest",
    "report_status": "document_timeline_evidence_and_residual_risk",
}


class PurpleCloseoutSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    containment: str = Field(min_length=1, max_length=80)
    recovery_check: str = Field(min_length=1, max_length=80)
    report_status: str = Field(min_length=1, max_length=80)


@router.post("/scenarios/{scenario_id}/closeout")
def closeout_purple_scenario(scenario_id: str, submission: PurpleCloseoutSubmission, request: Request):
    if scenario_id != SCENARIO["id"]:
        raise HTTPException(status_code=404, detail="Purple Team scenario not found.")
    session_hash = request.state.session_hash
    with _progress_lock:
        state = _load_profile_progress(session_hash)
        if not state["completed"]:
            raise HTTPException(status_code=409, detail="Complete the validation stage first.")
    checks = {
        key: getattr(submission, key) == expected
        for key, expected in CLOSEOUT_ANSWER_KEY.items()
    }
    score = round(sum(checks.values()) / len(checks) * 100)
    xp_awarded = 0
    with _progress_lock:
        state = _load_profile_progress(session_hash)
        state["closeout_report"] = {
            "completed_at": _utc_now(), "status": "passed" if score == 100 else "needs_review",
            "score": score, "checks": checks,
        }
        if score == 100 and not state["closed_out"]:
            state["closed_out"] = True
            xp_awarded = PURPLE_CLOSEOUT_XP
        set_profile_state(session_hash, "purple_team", state)
    feedback = {
        "containment": "Preserve evidence before isolating the affected training asset." if checks["containment"] else "Preserve relevant evidence first; any isolation remains inside the lab.",
        "recovery_check": "Verify service health and repeat the detection test in isolation." if checks["recovery_check"] else "Confirm service health and repeat the approved detection test before closure.",
        "report_status": "The report captures timeline, evidence, actions, and residual risk." if checks["report_status"] else "Record the timeline, evidence, decisions, and any residual risk.",
    }
    feedback_ar = {
        "containment": "احفظ الأدلة أولًا ثم اعزل الأصل التدريبي المتأثر." if checks["containment"] else "احفظ الأدلة ذات الصلة أولًا، واجعل العزل داخل المختبر فقط.",
        "recovery_check": "تحقق من سلامة الخدمة وأعد اختبار الكشف داخل البيئة المعزولة." if checks["recovery_check"] else "تحقق من سلامة الخدمة وكرر اختبار الكشف المعتمد قبل الإغلاق.",
        "report_status": "يوثق التقرير التسلسل الزمني والأدلة والإجراءات والمخاطر المتبقية." if checks["report_status"] else "وثّق التسلسل الزمني والأدلة والقرارات وأي مخاطر متبقية.",
    }
    return {
        "scenario_id": scenario_id,
        "simulation_only": True,
        "status": "passed" if score == 100 else "needs_review",
        "score": score,
        "xp_awarded": xp_awarded,
        "checks": checks,
        "feedback": feedback,
        "feedback_ar": feedback_ar,
        "closeout_completed": state["closed_out"],
    }



@router.get("/scenarios/{scenario_id}/report")
def purple_exercise_report(scenario_id: str, request: Request):
    """Build a bilingual report from this browser profile's stored assessment results only."""
    if scenario_id != SCENARIO["id"]:
        raise HTTPException(status_code=404, detail="Purple Team scenario not found.")
    with _progress_lock:
        state = _load_profile_progress(request.state.session_hash)
        validation = dict(state["validation_report"]) if state["validation_report"] else None
        closeout = dict(state["closeout_report"]) if state["closeout_report"] else None
        completed = bool(state["completed"])
        closed_out = bool(state["closed_out"])

    if validation is None:
        status = "not_started"
    elif validation["status"] != "passed" or closeout and closeout["status"] != "passed":
        status = "needs_review"
    elif completed and closed_out:
        status = "completed"
    elif completed:
        status = "awaiting_closeout"
    else:
        status = "needs_review"

    recommendations = []
    recommendations_ar = []
    if validation is None:
        recommendations.append("Run the validation stage to create an assessment record.")
        recommendations_ar.append("نفّذ مرحلة التحقق لإنشاء سجل تقييم.")
    elif validation["status"] != "passed":
        recommendations.append("Review failed validation checks and repeat the approved isolated exercise.")
        recommendations_ar.append("راجع نقاط التحقق غير المجتازة وأعد التمرين المعتمد داخل البيئة المعزولة.")
    elif closeout and closeout["status"] != "passed":
        recommendations.append("Review failed closeout checks; preserve evidence and verify recovery before closure.")
        recommendations_ar.append("راجع نقاط الإغلاق غير المجتازة؛ واحفظ الأدلة وتحقق من الاستعادة قبل الإغلاق.")
    elif not closed_out:
        recommendations.append("Complete containment, recovery verification, and evidence-based reporting.")
        recommendations_ar.append("أكمل الاحتواء والتحقق من الاستعادة وإعداد التقرير المستند إلى الأدلة.")
    else:
        recommendations.append("Retain the evidence references and repeat the isolated detection test after relevant control changes.")
        recommendations_ar.append("احتفظ بمراجع الأدلة وكرر اختبار الكشف المعزول بعد أي تغيير ذي صلة بالضوابط.")

    timeline = []
    if validation:
        timeline.append({"stage": "validation", "stage_ar": "التحقق", **validation})
    if closeout:
        timeline.append({"stage": "closeout", "stage_ar": "الإغلاق", **closeout})

    return {
        "scenario_id": scenario_id,
        "title": SCENARIO["title"],
        "title_ar": SCENARIO["title_ar"],
        "simulation_only": True,
        "report_status": status,
        "report_status_ar": {
            "not_started": "لم يبدأ", "needs_review": "يتطلب المراجعة",
            "awaiting_closeout": "بانتظار إكمال الإغلاق", "completed": "مكتمل",
        }[status],
        "generated_at": _utc_now(),
        "persistence": "sqlite_browser_profile",
        "persistence_ar": "محفوظ في قاعدة SQLite ضمن ملف المتصفح المجهول",
        "evidence_references": [item["id"] for item in SCENARIO["evidence"]],
        "evidence_references_ar": [item["id"] for item in SCENARIO["evidence"]],
        "timeline": timeline,
        "xp_awarded": (PURPLE_XP if completed else 0) + (PURPLE_CLOSEOUT_XP if closed_out else 0),
        "recommendations": recommendations,
        "recommendations_ar": recommendations_ar,
        "scope_note": "This report contains assessment answers and timestamps only; it is not a live telemetry, SIEM, or production incident report.",
        "scope_note_ar": "يعرض هذا التقرير نتائج التقييم وتوقيتها فقط؛ ولا يمثل قياسات تشغيل حية أو تقرير SIEM أو حادث إنتاج.",
    }

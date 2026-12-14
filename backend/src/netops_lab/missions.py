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


class MissionEngine:
    """In-memory, deterministic assessment engine; it does not execute system commands."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._attempts: dict[str, dict] = {}
        self._first_completion_awarded: set[str] = set()
        self._linux_hardening_awarded = False

    @staticmethod
    def catalog() -> list[dict]:
        return [{
            "id": MISSION["id"],
            "title": MISSION["title"],
            "title_ar": MISSION["title_ar"],
            "track": MISSION["track"],
            "difficulty": MISSION["difficulty"],
            "xp": MISSION["xp"],
            "estimated_minutes": MISSION["estimated_minutes"],
            "summary": MISSION["summary"],
            "summary_ar": MISSION["summary_ar"],
            "objectives": MISSION["objectives"],
            "objectives_ar": MISSION["objectives_ar"],
        }]

    @staticmethod
    def get_mission(mission_id: str) -> dict | None:
        if mission_id != MISSION["id"]:
            return None
        return MISSION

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
            checks = {
                key: getattr(submission, key) == expected
                for key, expected in ANSWER_KEY.items()
            }
            score = round(sum(checks.values()) / len(checks) * 100)
            passed = score == 100
            xp_awarded = 0
            if passed and attempt["mission_id"] not in self._first_completion_awarded:
                xp_awarded = MISSION["xp"]
                self._first_completion_awarded.add(attempt["mission_id"])
            attempt.update({
                "status": "passed" if passed else "failed",
                "completed_at": datetime.now(UTC),
                "score": score,
                "xp_awarded": xp_awarded,
                "feedback": {
                    "root_cause": "Correct: repeated invalid SSH login attempts indicate password guessing." if checks["root_cause"] else "Review the repeated failed SSH authentication events.",
                    "affected_asset": "Correct: the evidence identifies srv-app-01." if checks["affected_asset"] else "Use the asset field attached to the authentication events.",
                    "containment": "Correct: preserve evidence and validate scope before applying a targeted block." if checks["containment"] else "Avoid destructive actions; preserve evidence and use proportionate containment.",
                },
                "feedback_ar": {
                    "root_cause": "صحيح: تكرار محاولات SSH الفاشلة يشير إلى تخمين كلمات المرور." if checks["root_cause"] else "راجع تكرار أحداث فشل المصادقة عبر SSH.",
                    "affected_asset": "صحيح: الأدلة تحدد الخادم srv-app-01." if checks["affected_asset"] else "اعتمد على حقل الأصل المرتبط بأحداث المصادقة.",
                    "containment": "صحيح: احفظ الأدلة وحدد النطاق قبل تطبيق الحظر المستهدف." if checks["containment"] else "تجنب الإجراءات المدمرة؛ احفظ الأدلة واختر احتواءً متناسبًا.",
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

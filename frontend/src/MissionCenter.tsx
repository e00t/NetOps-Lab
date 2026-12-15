import { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, ClipboardList, Play, ShieldAlert } from "lucide-react";\nimport PurpleTeamPanel from "./PurpleTeamPanel";

type Language = "en" | "ar";
type Option = { value: string; label: string; label_ar: string };
type Question = { prompt: string; prompt_ar: string; options: Option[] };
type Mission = {
  id: string; title: string; title_ar: string; track: string; difficulty: string;
  xp: number; estimated_minutes: number; summary: string; summary_ar: string;
  objectives: string[]; objectives_ar: string[];
  evidence: { timestamp: string; source: string; asset: string; message: string; message_ar?: string }[];
  questions: Record<"root_cause" | "affected_asset" | "containment", Question>;
};
type AttemptResult = {
  attempt_id: string; mission_id: string; status: string; score: number;
  xp_awarded: number; feedback: Record<string, string> | null; feedback_ar?: Record<string, string> | null;
};
type StartResponse = { attempt_id: string; mission: Mission; status: string };
type MissionSummary = Pick<Mission, "id" | "title" | "title_ar" | "track" | "difficulty" | "xp" | "estimated_minutes" | "summary" | "summary_ar" | "objectives" | "objectives_ar">;

const API = "/api/v1";
const labels = {
  en: {
    eyebrow: "HANDS-ON ASSESSMENTS", title: "Mission center",
    subtitle: "Investigate evidence, make decisions, and earn XP through graded assessments.",
    start: "Start mission", starting: "Preparing mission…", evidence: "Collected evidence",
    submit: "Submit assessment", submitting: "Evaluating…", choose: "Select an answer",
    passed: "Assessment passed", failed: "Not passed — review the evidence and try another attempt.",
    score: "Score", awarded: "XP awarded", retry: "Start another attempt",
    lockedNote: "Missions are deterministic assessments using provided evidence sets. They do not execute commands or connect to external systems.",
    error: "Unable to load the mission. Check that the API is running.",
    loadingCatalog: "Loading available missions…", available: "Available missions", network: "NETWORK OPERATIONS", blue: "BLUE TEAM / SOC", red: "RED TEAM / AUTHORIZATION", recovery: "RECOVERY & RESILIENCE",
  },
  ar: {
    eyebrow: "تقييمات عملية", title: "مركز المهام",
    subtitle: "حلّل الأدلة، واتخذ قرارات مدروسة، واكسب نقاط الخبرة من خلال تقييمات تُصحَّح تلقائيًا.",
    start: "ابدأ المهمة", starting: "جارٍ تجهيز المهمة…", evidence: "الأدلة المجمعة",
    submit: "إرسال التقييم", submitting: "جارٍ التقييم…", choose: "اختر إجابة",
    passed: "اجتزت التقييم", failed: "لم تجتز التقييم — راجع الأدلة وحاول مجددًا.",
    score: "النتيجة", awarded: "نقاط الخبرة المكتسبة", retry: "ابدأ محاولة أخرى",
    lockedNote: "تعتمد المهام على أدلة افتراضية وتقييمات محددة النتائج. لا تُنفّذ أوامر ولا تتصل بأنظمة خارجية.",
    error: "تعذر تحميل المهمة. تحقق من تشغيل واجهة API.",
    loadingCatalog: "جارٍ تحميل المهام المتاحة…", available: "المهام المتاحة", network: "تشغيل الشبكات", blue: "الفريق الدفاعي / مركز العمليات", red: "الفريق الهجومي / التفويض والنطاق", recovery: "الاستعادة والمرونة",
  },
};

export default function MissionCenter({lang:appLang}:{lang?:Language}={}) {
  const [localLang,setLocalLang] = useState<Language>("ar");
  const lang=appLang??localLang;
  const [mission, setMission] = useState<Mission | null>(null);
  const [catalog, setCatalog] = useState<MissionSummary[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [attemptId, setAttemptId] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<AttemptResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const t = labels[lang];
  const rtl = lang === "ar";

  useEffect(() => {
    let active = true;
    fetch(`${API}/missions`).then(response => {
      if (!response.ok) throw new Error("catalog");
      return response.json() as Promise<MissionSummary[]>;
    }).then(items => { if (active) setCatalog(items); })
      .catch(() => { if (active) setError(true); })
      .finally(() => { if (active) setCatalogLoading(false); });
    return () => { active = false; };
  }, []);

  async function startMission(missionId: string) {
    setBusy(true); setError(false); setResult(null); setAnswers({});
    try {
      const response = await fetch(`${API}/missions/${missionId}/attempts`, { method: "POST" });
      if (!response.ok) throw new Error(t.error);
      const data = await response.json() as StartResponse;
      setMission(data.mission); setAttemptId(data.attempt_id);
    } catch {
      setError(true);
    } finally { setBusy(false); }
  }

  async function submit() {
    if (!attemptId || !mission) return;
    setBusy(true); setError(false);
    try {
      const response = await fetch(`${API}/attempts/${attemptId}/submit`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(answers),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(t.error);
      setResult(data as AttemptResult);
      if ((data as AttemptResult).status === "passed") window.dispatchEvent(new Event("netops-progress-updated"));
    } catch {
      setError(true);
    } finally { setBusy(false); }
  }

  const questionKeys = ["root_cause", "affected_asset", "containment"] as const;
  return <section className="mission-center" dir={rtl ? "rtl" : "ltr"}>
    <div className="mission-heading">
      <div><span className="eyebrow">{t.eyebrow}</span><h2>{t.title}</h2><p>{t.subtitle}</p></div>
      {appLang===undefined&&<div className="mission-language"><button className={lang === "en" ? "chosen" : ""} onClick={() => setLocalLang("en")}>EN</button><button className={lang === "ar" ? "chosen" : ""} onClick={() => setLocalLang("ar")}>عربي</button></div>}
    </div>
    {!mission ? <div className="mission-catalog">
      <div className="mission-catalog-heading"><b>{t.available}</b><span>{catalog.length} {rtl ? "مهام" : "missions"}</span></div>
      {catalogLoading ? <p className="mission-loading">{t.loadingCatalog}</p> : catalog.map(item => <article className="mission-card" key={item.id}>
        <div className="mission-card-icon"><ShieldAlert size={22}/></div>
        <div className="mission-card-body">
          <div className="mission-meta"><span>{item.track === "network" ? t.network : item.track === "red" ? t.red : item.track === "recovery" ? t.recovery : t.blue}</span><span>{rtl ? (item.difficulty === "beginner" ? "مبتدئ" : item.difficulty) : item.difficulty.toUpperCase()}</span><span>{item.estimated_minutes} {rtl ? "دقيقة" : "MIN"}</span><span>{item.xp} XP</span></div>
          <h3>{rtl ? item.title_ar : item.title}</h3>
          <p>{rtl ? item.summary_ar : item.summary}</p>
          <button className="mission-primary" disabled={busy} onClick={() => void startMission(item.id)}><Play size={14}/>{busy ? t.starting : t.start}</button>
        </div>
      </article>)}
    </div> : <div className="mission-workspace">
      <div className="mission-workspace-head"><div><span className="eyebrow">{mission.track === "network" ? (rtl ? "تشغيل الشبكات / تحليل الأعطال" : "NETWORK OPERATIONS / INCIDENT ANALYSIS") : mission.track === "red" ? (rtl ? "الفريق الهجومي / مراجعة التفويض" : "RED TEAM / SCOPE REVIEW") : mission.track === "recovery" ? (rtl ? "الاستعادة والمرونة / التحقق من النسخ" : "RECOVERY & RESILIENCE / BACKUP VALIDATION") : (rtl ? "مركز العمليات / فرز الحوادث" : "SOC / INCIDENT TRIAGE")}</span><h3>{rtl ? mission.title_ar : mission.title}</h3></div><span className="mission-xp">{mission.xp} XP</span></div>
      <div className="mission-objectives"><b><ClipboardList size={14}/>{rtl ? "أهداف المهمة" : "Mission objectives"}</b>
        {(rtl ? mission.objectives_ar : mission.objectives).map((item, i) => <span key={i}>{i + 1}. {item}</span>)}
      </div>
      <div className="evidence-block"><b><BookOpen size={14}/>{t.evidence}</b>
        {mission.evidence.map((item, i) => <div className="evidence-row" key={i}><span>{item.timestamp}</span><code>{item.source}</code><strong>{item.asset}</strong><p>{rtl?(item.message_ar||item.message):item.message}</p></div>)}
      </div>
      {!result ? <div className="mission-questions">
        {questionKeys.map(key => <fieldset key={key}><legend>{rtl ? mission.questions[key].prompt_ar : mission.questions[key].prompt}</legend>
          {mission.questions[key].options.map(option => <label key={option.value} className={answers[key] === option.value ? "selected" : ""}>
            <input type="radio" name={key} value={option.value} checked={answers[key] === option.value} onChange={() => setAnswers(old => ({...old, [key]: option.value}))}/>
            <span>{rtl ? option.label_ar : option.label}</span>
          </label>)}
        </fieldset>)}
        <button className="mission-primary" disabled={busy || questionKeys.some(key => !answers[key])} onClick={() => void submit()}><CheckCircle2 size={15}/>{busy ? t.submitting : t.submit}</button>
      </div> : <div className={`mission-result ${result.status}`}>
        <h4>{result.status === "passed" ? t.passed : t.failed}</h4>
        <div className="mission-result-stats"><span>{t.score}<b>{result.score}%</b></span><span>{t.awarded}<b>{result.xp_awarded} XP</b></span></div>
        {(rtl?result.feedback_ar:result.feedback) && Object.entries((rtl?result.feedback_ar:result.feedback) || {}).map(([key, value]) => <p key={key}><b>{rtl?(({root_cause:"السبب الجذري",affected_asset:"الأصل المتأثر",containment:"الاحتواء"} as Record<string,string>)[key]||key):key.replace("_", " ")}:</b> {value}</p>)}
        <button className="mission-primary" onClick={() => {setMission(null);setAttemptId("");setResult(null);setAnswers({});}}>{t.retry}</button>
      </div>}
    </div>}
    <PurpleTeamPanel lang={lang}/>\n    {error && <p className="mission-error">{t.error}</p>}
    <div className="mission-safety"><ShieldAlert size={15}/><span>{t.lockedNote}</span></div>
  </section>;
}

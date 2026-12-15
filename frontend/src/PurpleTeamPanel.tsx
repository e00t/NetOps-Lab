import { useEffect, useState } from "react";
import { CheckCircle2, ChevronDown, ShieldCheck, Sparkles } from "lucide-react";

type Lang = "ar" | "en";
type PurpleOption = { value: string; label: string; label_ar: string };
type PurpleQuestion = { prompt: string; prompt_ar: string; options: PurpleOption[] };
type PurpleScenario = {
  id: string; title: string; title_ar: string; summary: string; summary_ar: string;
  simulation_only: boolean;
  evidence: { id: string; source: string; asset: string; message: string; message_ar: string }[];
  questions: Record<"red_finding" | "blue_detection" | "validation_action", PurpleQuestion>;
};
type PurpleResult = { status: string; score: number; xp_awarded: number; checks: Record<string, boolean>; feedback: Record<string, string>; feedback_ar: Record<string, string> };
const scenarioId = "purple-ssh-detection-validation-001";
const copy = {
  ar: {
    eyebrow: "PURPLE TEAM · تمرين تكاملي", title: "التحقق المشترك بين الفريقين",
    description: "اربط دليل الاختبار المصرح به بتنبيه الكشف، ثم قيّم التغطية وأغلق حلقة التحقق داخل المختبر.",
    load: "جارٍ تحميل السيناريو…", evidence: "الأدلة الافتراضية", submit: "تحقق من الإجابات",
    submitting: "جارٍ التحقق…", passed: "اجتزت تمرين الفريق البنفسجي", review: "تحتاج بعض الإجابات إلى مراجعة",
    score: "النتيجة", xp: "نقاط الخبرة", retry: "إعادة المحاولة", safety: "محاكاة فقط: لا يتم تنفيذ فحص أو حظر أو تغيير على أي نظام حقيقي.",
    error: "تعذر تحميل السيناريو أو إرسال الإجابات. تحقق من تشغيل API.",
    questions: { red_finding: "دليل الفريق الأحمر", blue_detection: "قاعدة الكشف الدفاعية", validation_action: "خطوة التحقق الآمنة" },
  },
  en: {
    eyebrow: "PURPLE TEAM · INTEGRATED EXERCISE", title: "Cross-team validation",
    description: "Correlate authorized test evidence with a detection alert, validate coverage, and close the loop inside the lab.",
    load: "Loading scenario…", evidence: "Synthetic evidence", submit: "Validate answers",
    submitting: "Validating…", passed: "Purple Team exercise passed", review: "Some answers need review",
    score: "Score", xp: "XP awarded", retry: "Try again", safety: "Simulation only: no scanning, blocking, or changes are performed on real systems.",
    error: "Unable to load the scenario or submit answers. Check that the API is running.",
    questions: { red_finding: "Red Team evidence", blue_detection: "Blue Team detection rule", validation_action: "Safe validation step" },
  },
};
export default function PurpleTeamPanel({ lang }: { lang: Lang }) {
  const rtl = lang === "ar";
  const t = copy[lang];
  const [scenario, setScenario] = useState<PurpleScenario | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<PurpleResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    fetch(`/api/v1/purple/scenarios/${scenarioId}`)
      .then(response => { if (!response.ok) throw new Error("scenario"); return response.json() as Promise<PurpleScenario>; })
      .then(data => { if (active) setScenario(data); })
      .catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, []);

  async function submit() {
    setBusy(true); setError(false);
    try {
      const response = await fetch(`/api/v1/purple/scenarios/${scenarioId}/validate`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(answers),
      });
      if (!response.ok) throw new Error("validation");
      const data = await response.json() as PurpleResult;
      setResult(data);
      if (data.status === "passed") window.dispatchEvent(new Event("netops-progress-updated"));
    } catch { setError(true); } finally { setBusy(false); }
  }

  const keys = ["red_finding", "blue_detection", "validation_action"] as const;
  return <section className="purple-panel" dir={rtl ? "rtl" : "ltr"}>
    <header className="purple-heading">
      <div className="purple-mark"><ShieldCheck size={21}/></div>
      <div><span className="eyebrow">{t.eyebrow}</span><h3>{t.title}</h3><p>{t.description}</p></div>
      <span className="purple-xp"><Sparkles size={14}/>175 XP</span>
    </header>
    {!scenario ? <p className="purple-loading">{error ? t.error : t.load}</p> : <>
      <div className="purple-evidence-heading"><b>{t.evidence}</b><span>{scenario.evidence.length} {rtl ? "سجلات" : "records"}</span></div>
      <div className="purple-evidence">
        {scenario.evidence.map(item => <article key={item.id}>
          <div><code>{item.id}</code><span>{item.source}</span></div>
          <b>{item.asset}</b><p>{rtl ? item.message_ar : item.message}</p>
        </article>)}
      </div>
      {!result ? <div className="purple-questions">
        {keys.map(key => <fieldset key={key}>
          <legend>{t.questions[key]}</legend>
          <p>{rtl ? scenario.questions[key].prompt_ar : scenario.questions[key].prompt}</p>
          {scenario.questions[key].options.map(option => <label key={option.value} className={answers[key] === option.value ? "selected" : ""}>
            <input type="radio" name={key} value={option.value} checked={answers[key] === option.value} onChange={() => setAnswers(old => ({ ...old, [key]: option.value }))}/>
            <span>{rtl ? option.label_ar : option.label}</span>
          </label>)}
        </fieldset>)}
        <button className="mission-primary" disabled={busy || keys.some(key => !answers[key])} onClick={() => void submit()}><CheckCircle2 size={15}/>{busy ? t.submitting : t.submit}</button>
      </div> : <div className={`purple-result ${result.status}`}>
        <h4>{result.status === "passed" ? t.passed : t.review}</h4>
        <div className="purple-result-stats"><span>{t.score}<b>{result.score}%</b></span><span>{t.xp}<b>{result.xp_awarded} XP</b></span></div>
        {Object.entries(rtl ? result.feedback_ar : result.feedback).map(([key, value]) => <p key={key}><b>{t.questions[key as keyof typeof t.questions]}:</b> {value}</p>)}
        <button className="mission-primary" onClick={() => { setAnswers({}); setResult(null); }}>{t.retry}</button>
      </div>}
    </>}
    {error && scenario && <p className="mission-error">{t.error}</p>}
    <div className="purple-safety"><ShieldCheck size={14}/>{t.safety}</div>
  </section>;
}

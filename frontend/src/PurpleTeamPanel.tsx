import { useEffect, useState } from "react";
import { CheckCircle2, ShieldCheck, Sparkles } from "lucide-react";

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
type CloseoutResult = PurpleResult & { closeout_completed: boolean };
type ExerciseReport = {
  report_status: string; report_status_ar: string; generated_at: string;
  xp_awarded: number; persistence_ar: string; evidence_references: string[];
  timeline: { stage: string; stage_ar: string; completed_at: string; score: number; status: string; checks: Record<string, boolean> }[];
  recommendations: string[]; recommendations_ar: string[]; scope_note: string; scope_note_ar: string;
};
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
    closeout: "مرحلة الاحتواء والاستعادة والتقرير", closeoutSubmit: "اعتماد الإغلاق", closeoutDone: "اكتمل التمرين والتقرير",
    reportTitle: "تقرير ما بعد التمرين", viewReport: "إنشاء وعرض التقرير", downloadReport: "تنزيل التقرير بصيغة JSON",
    reportStatus: "حالة التقرير", reportTimeline: "التسلسل الزمني", recommendations: "التوصيات",
  },
  en: {
    eyebrow: "PURPLE TEAM · INTEGRATED EXERCISE", title: "Cross-team validation",
    description: "Correlate authorized test evidence with a detection alert, validate coverage, and close the loop inside the lab.",
    load: "Loading scenario…", evidence: "Synthetic evidence", submit: "Validate answers",
    submitting: "Validating…", passed: "Purple Team exercise passed", review: "Some answers need review",
    score: "Score", xp: "XP awarded", retry: "Try again", safety: "Simulation only: no scanning, blocking, or changes are performed on real systems.",
    error: "Unable to load the scenario or submit answers. Check that the API is running.",
    questions: { red_finding: "Red Team evidence", blue_detection: "Blue Team detection rule", validation_action: "Safe validation step" },
    closeout: "Containment, recovery & reporting", closeoutSubmit: "Submit closeout", closeoutDone: "Exercise and report completed",
    reportTitle: "Post-exercise report", viewReport: "Generate and view report", downloadReport: "Download JSON report",
    reportStatus: "Report status", reportTimeline: "Timeline", recommendations: "Recommendations",
  },
};
export default function PurpleTeamPanel({ lang }: { lang: Lang }) {
  const rtl = lang === "ar";
  const t = copy[lang];
  const [scenario, setScenario] = useState<PurpleScenario | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<PurpleResult | null>(null);
  const [closeoutAnswers, setCloseoutAnswers] = useState<Record<string, string>>({});
  const [closeoutResult, setCloseoutResult] = useState<CloseoutResult | null>(null);
  const [report, setReport] = useState<ExerciseReport | null>(null);
  const [reportBusy, setReportBusy] = useState(false);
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


  async function submitCloseout() {
    setBusy(true); setError(false);
    try {
      const response = await fetch(`/api/v1/purple/scenarios/${scenarioId}/closeout`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(closeoutAnswers),
      });
      if (!response.ok) throw new Error("closeout");
      const data = await response.json() as CloseoutResult;
      setCloseoutResult(data);
      if (data.status === "passed") window.dispatchEvent(new Event("netops-progress-updated"));
    } catch { setError(true); } finally { setBusy(false); }
  }

  async function loadReport() {
    setReportBusy(true); setError(false);
    try {
      const response = await fetch(`/api/v1/purple/scenarios/${scenarioId}/report`);
      if (!response.ok) throw new Error("report");
      setReport(await response.json() as ExerciseReport);
    } catch { setError(true); } finally { setReportBusy(false); }
  }

  function downloadReport() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "netops-lab-purple-exercise-report.json";
    link.click();
    URL.revokeObjectURL(url);
  }

  const closeoutQuestions = [
    { key: "containment", title: rtl ? "قرار الاحتواء" : "Containment decision", options: [
      ["preserve_evidence_then_isolate_in_lab", rtl ? "حفظ الأدلة ثم عزل الأصل داخل المختبر" : "Preserve evidence, then isolate the asset in the lab"],
      ["block_source_in_production", rtl ? "حظر المصدر في الإنتاج" : "Block the source in production"],
    ]},
    { key: "recovery_check", title: rtl ? "التحقق من الاستعادة" : "Recovery verification", options: [
      ["verify_service_health_and_detection_retest", rtl ? "فحص سلامة الخدمة وإعادة اختبار الكشف" : "Verify service health and repeat the detection test"],
      ["close_without_retest", rtl ? "إغلاق الحادث دون إعادة الاختبار" : "Close without retesting"],
    ]},
    { key: "report_status", title: rtl ? "التقرير النهائي" : "Final report", options: [
      ["document_timeline_evidence_and_residual_risk", rtl ? "توثيق التسلسل الزمني والأدلة والمخاطر المتبقية" : "Document timeline, evidence, and residual risk"],
      ["report_only_success", rtl ? "تسجيل النجاح فقط" : "Record success only"],
    ]},
  ] as const;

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

        <button className="mission-primary" onClick={() => { setAnswers({}); setResult(null); setCloseoutAnswers({}); setCloseoutResult(null); }}>{t.retry}</button>
        {result.status === "passed" && <div className="purple-closeout">
          <h4>{t.closeout}</h4>
          {!closeoutResult ? <>
            {closeoutQuestions.map(question => <fieldset key={question.key}>
              <legend>{question.title}</legend>
              {question.options.map(([value, label]) => <label key={value} className={closeoutAnswers[question.key] === value ? "selected" : ""}>
                <input type="radio" name={question.key} checked={closeoutAnswers[question.key] === value} onChange={() => setCloseoutAnswers(old => ({ ...old, [question.key]: value }))}/>
                <span>{label}</span>
              </label>)}
            </fieldset>)}
            <button className="mission-primary" disabled={busy || closeoutQuestions.some(q => !closeoutAnswers[q.key])} onClick={() => void submitCloseout()}>{busy ? t.submitting : t.closeoutSubmit}</button>
          </> : <div className={`purple-result ${closeoutResult.status}`}>
            <h4>{closeoutResult.status === "passed" ? t.closeoutDone : t.review}</h4>
            <div className="purple-result-stats"><span>{t.score}<b>{closeoutResult.score}%</b></span><span>{t.xp}<b>{closeoutResult.xp_awarded} XP</b></span></div>
            {Object.entries(rtl ? closeoutResult.feedback_ar : closeoutResult.feedback).map(([key, value]) => <p key={key}><b>{key}:</b> {value}</p>)}
            {closeoutResult.status === "passed" && <div className="purple-report">
              <h4>{t.reportTitle}</h4>
              <button className="mission-primary" disabled={reportBusy} onClick={() => void loadReport()}>{reportBusy ? t.submitting : t.viewReport}</button>
              {report && <>
                <p><b>{t.reportStatus}:</b> {rtl ? report.report_status_ar : report.report_status}</p>
                <p><b>{rtl ? "وقت الإنشاء" : "Generated"}:</b> <time dateTime={report.generated_at}>{new Date(report.generated_at).toLocaleString(rtl ? "ar-SA" : "en-US")}</time></p>
                <p><b>{rtl ? "مراجع الأدلة" : "Evidence references"}:</b> {report.evidence_references.join(" · ")}</p>
                <h5>{t.reportTimeline}</h5>
                {report.timeline.map((stage, index) => <article key={stage.stage}>
                  <b>{rtl ? stage.stage_ar : stage.stage}</b>
                  <span>{new Date(stage.completed_at).toLocaleString(rtl ? "ar-SA" : "en-US")} · {stage.score}%</span>
                  <span>{Object.entries(stage.checks).map(([key, passed]) => `${key}: ${passed ? "✓" : "✕"}`).join(" · ")}</span>
                </article>)}
                <h5>{t.recommendations}</h5>
                {(rtl ? report.recommendations_ar : report.recommendations).map(item => <p key={item}>{item}</p>)}
                <p className="purple-report-note">{rtl ? report.scope_note_ar : report.scope_note}</p>
                <p className="purple-report-note">{report.persistence_ar}</p>
                <button className="mission-primary" onClick={downloadReport}>{t.downloadReport}</button>
              </>}
            </div>}
          </div>}
        </div>}
      </div>}
    </>}
    {error && scenario && <p className="mission-error">{t.error}</p>}
    <div className="purple-safety"><ShieldCheck size={14}/>{t.safety}</div>
  </section>;
}

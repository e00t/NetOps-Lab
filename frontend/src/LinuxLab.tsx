import { useEffect, useState } from "react";
import { CheckCircle2, Play, RefreshCw, RotateCcw, ShieldCheck, TerminalSquare } from "lucide-react";

type Language = "en" | "ar";
type LabCommand = { command: string; description: string; description_ar: string };
type CommandResult = { command: string; stdout: string; stderr: string; exit_code: number };
type VerificationResult = { passed: boolean; xp_awarded: number; state: { permit_root_login: string; password_authentication: string; public_key_authentication: string; config_valid: boolean; hardened: boolean } };
type LabError = "unavailable" | "unknown" | "timeout";
const API = "/api/v1/lab";
const copy = {
  en: {
    eyebrow: "SHARED RESTRICTED LINUX LAB", title: "Linux practice terminal",
    subtitle: "Run approved Linux commands in the local restricted container. This runner is shared by local sessions, not isolated per learner or attempt.",
    status: "SHARED RESTRICTED CONTAINER", offline: "RUNNER UNAVAILABLE", commandList: "APPROVED COMMANDS",
    placeholder: "Choose a command below or type an exact approved command…",
    run: "Run command", running: "Running…", refresh: "Reconnect",
    safety: "Shared local runner: do not use it for concurrent or sensitive workloads. No shell, pipes, redirects, arbitrary paths, or host access; only exact allowlisted commands are executed.",
    result: "COMMAND OUTPUT", exit: "Exit code", success: "Completed", failed: "Command returned an error.", noOutput: "[no output]", commandFailed: "[command failed]",
    unavailable: "The isolated runner is not reachable. Start the project with Docker Compose and try again.",
    unknown: "The command was rejected. Choose one of the approved commands.", timeout: "The command exceeded its execution time limit.",
    intro: "Start by reading the SSH authentication log, then inspect the SSH configuration. Apply the hardening action and validate it.",
    reset: "Reset lab", verify: "Verify hardening", verifying: "Verifying…", verified: "Challenge passed — configuration is hardened and valid.", notVerified: "Not passed yet. Apply the hardening command and validate the configuration.", xp: "XP awarded", rootLogin: "Root login", passwordAuth: "Password authentication", disabled: "Disabled", enabled: "Enabled", config: "Configuration", valid: "Valid", invalid: "Invalid",
  },
  ar: {
    eyebrow: "مختبر Linux مقيد ومشترك", title: "طرفية تدريب Linux",
    subtitle: "نفّذ أوامر Linux المعتمدة داخل حاوية محلية مقيدة. هذه الحاوية مشتركة بين الجلسات المحلية، ولا توفر عزلًا مستقلًا لكل متدرب أو محاولة.",
    status: "حاوية مقيدة مشتركة", offline: "المختبر غير متاح", commandList: "الأوامر المعتمدة",
    placeholder: "اختر أمرًا من القائمة أو اكتب أمرًا معتمدًا بالكامل…",
    run: "تنفيذ الأمر", running: "جارٍ التنفيذ…", refresh: "إعادة الاتصال",
    safety: "المختبر المحلي مشترك؛ لا تستخدمه لبيانات حساسة أو لمحاولات متزامنة. لا يُسمح بفتح صدفة أو استخدام الأنابيب أو إعادة توجيه المخرجات أو الوصول إلى مسارات عشوائية أو الجهاز المضيف. لا تُنفّذ إلا الأوامر المحددة في القائمة المعتمدة.",
    result: "مخرجات الأمر", exit: "رمز الخروج", success: "اكتمل التنفيذ", failed: "أعاد الأمر نتيجة خطأ.", noOutput: "[لا توجد مخرجات]", commandFailed: "[فشل الأمر]",
    unavailable: "تعذر الوصول إلى المختبر المقيد. شغّل المشروع باستخدام Docker Compose ثم أعد المحاولة.",
    unknown: "تم رفض الأمر. اختر أمرًا من القائمة المعتمدة.", timeout: "تجاوز الأمر الحد الزمني المسموح للتنفيذ.",
    intro: "ابدأ بقراءة سجل مصادقة SSH، ثم افحص الإعدادات. طبّق التحصين وتحقق من صحة الإعدادات.",
    reset: "إعادة ضبط المختبر", verify: "تحقق من التحصين", verifying: "جارٍ التحقق…", verified: "اجتزت التحدي — الإعدادات محصنة وصحيحة.", notVerified: "لم تجتز التحدي بعد. طبّق أمر التحصين ثم تحقق من الإعدادات.", xp: "نقاط الخبرة المكتسبة", rootLogin: "دخول root", passwordAuth: "المصادقة بكلمة المرور", disabled: "معطل", enabled: "مفعل", config: "الإعدادات", valid: "صحيحة", invalid: "غير صحيحة",
  },
};

export default function LinuxLab({ lang = "en" }: { lang?: Language }) {
  const t = copy[lang];
  const rtl = lang === "ar";
  const [commands, setCommands] = useState<LabCommand[]>([]);
  const [command, setCommand] = useState("cat /tmp/netops-lab/auth.log");
  const [result, setResult] = useState<CommandResult | null>(null);
  const [verification, setVerification] = useState<VerificationResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [available, setAvailable] = useState(false);
  const [error, setError] = useState<LabError | "">("");

  async function loadCommands() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API}/commands`);
      if (!response.ok) throw new Error(t.unavailable);
      const data = await response.json() as LabCommand[];
      setCommands(data);
      setAvailable(true);
    } catch {
      setAvailable(false);
      setError("unavailable");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => { void loadCommands(); }, []);

  async function runCommand(value = command) {
    if (!value.trim()) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API}/command`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: value.trim() }),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(response.status === 422 ? "unknown" : response.status === 504 ? "timeout" : "unavailable");
        return;
      }
      setResult(data as CommandResult);
      if (value.trim() === "reset-lab") setVerification(null);
      setAvailable(true);
    } catch {
      setError("unavailable");
    } finally {
      setBusy(false);
    }
  }


  async function verifyHardening() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch(API + "/verify", { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(t.unavailable);
      setVerification(data as VerificationResult);
      if ((data as VerificationResult).passed) window.dispatchEvent(new Event("netops-progress-updated"));
    } catch (e) {
      setError("unavailable");
    } finally {
      setBusy(false);
    }
  }

  return <section className="linux-lab" dir={rtl ? "rtl" : "ltr"}>
    <div className="linux-lab-heading">
      <div><span className="eyebrow">{t.eyebrow}</span><h2>{t.title}</h2><p>{t.subtitle}</p></div>
      <div className={`linux-lab-status ${available ? "ready" : "offline"}`}><i/>{available ? t.status : t.offline}</div>
    </div>
    <div className="linux-lab-intro"><ShieldCheck size={16}/><span>{t.intro}</span></div>
    <div className="linux-terminal">
      <div className="linux-terminal-top"><div><i/><i/><i/></div><span><TerminalSquare size={13}/> {rtl?"نت أوبس لاب / طرفية المتدرب":"netops-lab / learner shell"}</span><button onClick={() => void loadCommands()} disabled={busy} aria-label={t.refresh}><RefreshCw size={14}/></button></div>
      <div className="linux-command-list"><b>{t.commandList}</b><div>{commands.map(item=><button key={item.command} className={command===item.command?"chosen":""} onClick={()=>setCommand(item.command)} disabled={!available||busy} title={rtl?item.description_ar:item.description}>{item.command}</button>)}</div></div>
      <form className="linux-command-form" onSubmit={event=>{event.preventDefault();void runCommand();}}>
        <span className="linux-prompt">learner@netops-lab:~$</span>
        <input value={command} onChange={event=>setCommand(event.target.value)} placeholder={t.placeholder} spellCheck={false} autoComplete="off" aria-label={t.placeholder} disabled={!available||busy}/>
        <button type="submit" disabled={!available||busy||!command.trim()}><Play size={13}/>{busy?t.running:t.run}</button>
      </form>
      {result&&<div className="linux-output">
        <div className="linux-output-head"><b>{t.result}</b><span className={result.exit_code===0?"ok":"bad"}>{t.exit}: {result.exit_code} · {result.exit_code===0?t.success:t.failed}</span></div>
        <div className="linux-output-command"><span>$</span> {result.command}</div>
        <pre>{[result.stdout,result.stderr].filter(Boolean).join("\n") || (result.exit_code===0?t.noOutput:t.commandFailed)}</pre>
      </div>}

      {verification&&<div className={"linux-verification "+(verification.passed?"passed":"pending")}>
        <div><b>{verification.passed?t.verified:t.notVerified}</b><span>{t.rootLogin}: {verification.state.permit_root_login==="no"?t.disabled:t.enabled} · {t.passwordAuth}: {verification.state.password_authentication==="no"?t.disabled:t.enabled} · {t.config}: {verification.state.config_valid?t.valid:t.invalid}</span></div>
        <strong>{t.xp}: +{verification.xp_awarded} XP</strong>
      </div>}
      {error&&<div className="linux-error">{t[error]}</div>}
    </div>
    <div className="linux-lab-foot"><span><ShieldCheck size={14}/>{t.safety}</span><div className="linux-lab-actions"><button className="verify-button" onClick={()=>void verifyHardening()} disabled={!available||busy}><CheckCircle2 size={13}/>{busy?t.verifying:t.verify}</button><button onClick={()=>{setCommand("reset-lab");void runCommand("reset-lab");}} disabled={!available||busy}><RotateCcw size={13}/>{t.reset}</button></div></div>
  </section>;
}

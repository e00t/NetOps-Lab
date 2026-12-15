import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Eye, RefreshCw, ShieldCheck } from "lucide-react";

type Alert = {
  id: string; rule_id: string; rule_name: string; rule_name_ar: string;
  severity: string; status: string; flow_id: string; evidence: string; evidence_ar?: string;
  simulation_only: boolean;
};
type Metrics = {
  total_alerts: number; analyses: number; status_counts: Record<string, number>;
  severity_counts: Record<string, number>; simulation_only: boolean;
};
type Props = { lang: "en" | "ar" };
const API = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init, headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Detection request failed");
  }
  return response.json() as Promise<T>;
}

export default function DetectionCenter({ lang }: Props) {
  const ar = lang === "ar";
  const number = new Intl.NumberFormat(ar ? "ar-SA" : "en-US");
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [filter, setFilter] = useState("all");

  const labels = ar ? {
    eyebrow: "الفريق الدفاعي / نظام إدارة معلومات وأحداث الأمن", title: "مركز كشف التهديدات",
    description: "حلّل التدفقات الافتراضية، راجع الأدلة، وتابع دورة حياة التنبيه.",
    analyze: "تحليل التدفقات", refresh: "تحديث", total: "إجمالي التنبيهات",
    new: "جديد", investigating: "قيد التحقيق", resolved: "تم الحل",
    alerts: "قائمة التنبيهات", all: "الكل", acknowledged: "تم الاستلام",
    high: "مرتفع", medium: "متوسط", low: "منخفض", evidence: "الدليل",
    source: "معرّف التدفق", empty: "لا توجد تنبيهات. ولّد تدفقات من محرك الحركة ثم ابدأ التحليل.",
    acknowledge: "استلام", investigate: "بدء التحقيق", resolve: "حل التنبيه",
    error: "تعذر تنفيذ الطلب", safe: "بيانات تدريب اصطناعية فقط. لا يوجد حظر تلقائي أو اتصال خارجي.",
    rules: "قواعد الكشف", analyses: "عمليات التحليل",
  } : {
    eyebrow: "BLUE TEAM / MINI SIEM", title: "Detection & Investigation Center",
    description: "Analyze synthetic flows, review evidence, and manage alert lifecycle.",
    analyze: "Analyze flows", refresh: "Refresh", total: "Total alerts",
    new: "New", investigating: "Investigating", resolved: "Resolved",
    alerts: "Alert queue", all: "All", acknowledged: "Acknowledged",
    high: "High", medium: "Medium", low: "Low", evidence: "Evidence",
    source: "Flow ID", empty: "No alerts yet. Generate flows in Traffic Center, then run analysis.",
    acknowledge: "Acknowledge", investigate: "Investigate", resolve: "Resolve",
    error: "Unable to complete request", safe: "Synthetic training data only. No automated blocking or external connections.",
    rules: "Detection rules", analyses: "Analysis runs",
  };

  const refresh = useCallback(async () => {
    try {
      const [alertData, summary] = await Promise.all([
        request<{ alerts: Alert[] }>(`${API}/detection/alerts`),
        request<Metrics>(`${API}/detection/metrics`),
      ]);
      setAlerts(alertData.alerts);
      setMetrics(summary);
      setError(false);
    } catch {
      setError(true);
    }
  }, [labels.error]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function run(action: () => Promise<unknown>) {
    setBusy(true); setError(false);
    try { await action(); await refresh(); }
    catch { setError(true); }
    finally { setBusy(false); }
  }

  const filtered = filter === "all" ? alerts : alerts.filter(alert => alert.status === filter);
  const statusLabel = (status: string) => ({
    new: labels.new, acknowledged: labels.acknowledged,
    investigating: labels.investigating, resolved: labels.resolved,
  }[status] || status);
  const severityLabel = (severity: string) => ({
    high: labels.high, medium: labels.medium, low: labels.low,
  }[severity] || severity);

  return <section className="panel detection-center" id="detection" dir={ar ? "rtl" : "ltr"}>
    <div className="panel-head">
      <div><span className="eyebrow">{labels.eyebrow}</span><h2>{labels.title}</h2><p>{labels.description}</p></div>
      <span className="detection-mark"><ShieldCheck size={19}/></span>
    </div>
    <div className="detection-banner">
      <div className="detection-banner-icon"><AlertCircle size={25}/></div>
      <div><b>{ar ? "مراقبة وتحليل دفاعي" : "Defensive monitoring & analysis"}</b><span>{labels.safe}</span></div>
      <div className="detection-actions">
        <button disabled={busy} onClick={() => void run(() => request(`${API}/detection/analyze`, { method: "POST" }))}><Eye size={15}/>{labels.analyze}</button>
        <button className="secondary" disabled={busy} onClick={() => void refresh()} aria-label={labels.refresh}><RefreshCw size={15}/></button>
      </div>
    </div>
    {error && <div className="traffic-error">{labels.error}</div>}
    <div className="detection-metrics">
      <div><small>{labels.total}</small><strong>{number.format(metrics?.total_alerts ?? 0)}</strong></div>
      <div><small>{labels.new}</small><strong>{number.format(metrics?.status_counts.new ?? 0)}</strong></div>
      <div><small>{labels.investigating}</small><strong>{number.format(metrics?.status_counts.investigating ?? 0)}</strong></div>
      <div><small>{labels.analyses}</small><strong>{number.format(metrics?.analyses ?? 0)}</strong></div>
    </div>
    <div className="detection-list-head">
      <b>{labels.alerts}</b>
      <select value={filter} onChange={event => setFilter(event.target.value)} aria-label={labels.alerts}>
        <option value="all">{labels.all}</option><option value="new">{labels.new}</option>
        <option value="acknowledged">{labels.acknowledged}</option>
        <option value="investigating">{labels.investigating}</option><option value="resolved">{labels.resolved}</option>
      </select>
    </div>
    {filtered.length ? <div className="detection-alerts">
      {filtered.map(alert => <article className="detection-alert" key={alert.id}>
        <div className="detection-alert-top">
          <span className={`severity severity-${alert.severity}`}>{severityLabel(alert.severity)}</span>
          <span className={`alert-status status-${alert.status}`}>{statusLabel(alert.status)}</span>
          <code>{alert.rule_id}</code>
        </div>
        <h3>{ar ? alert.rule_name_ar : alert.rule_name}</h3>
        <p>{ar?(alert.evidence_ar||alert.evidence):alert.evidence}</p>
        <small>{labels.source}: <code>{alert.flow_id.slice(0, 12)}</code></small>
        {alert.status !== "resolved" && <div className="detection-alert-actions">
          {alert.status === "new" && <button disabled={busy} onClick={() => void run(() => request(`${API}/detection/alerts/${alert.id}/status`, { method: "POST", body: JSON.stringify({ status: "acknowledged" }) }))}>{labels.acknowledge}</button>}
          {alert.status !== "investigating" && <button className="secondary" disabled={busy} onClick={() => void run(() => request(`${API}/detection/alerts/${alert.id}/status`, { method: "POST", body: JSON.stringify({ status: "investigating" }) }))}>{labels.investigate}</button>}
          <button className="resolve" disabled={busy} onClick={() => void run(() => request(`${API}/detection/alerts/${alert.id}/status`, { method: "POST", body: JSON.stringify({ status: "resolved" }) }))}><CheckCircle2 size={14}/>{labels.resolve}</button>
        </div>}
      </article>)}
    </div> : <div className="traffic-empty"><ShieldCheck size={18}/>{labels.empty}</div>}
    <div className="detection-rule-foot"><span>{labels.rules}: NET-001 · NET-002 · NET-003</span><span>{labels.resolved}: {number.format(metrics?.status_counts.resolved ?? 0)}</span></div>
  </section>;
}

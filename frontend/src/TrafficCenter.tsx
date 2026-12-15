import { useCallback, useEffect, useState } from "react";
import { Activity, Play, RefreshCw, Square, Waves } from "lucide-react";

type Flow = {
  id: string; timestamp: string; source_asset: string; destination_asset: string;
  protocol: string; destination_port: number; packets: number; bytes: number;
  latency_ms: number; jitter_ms: number; packet_loss_percent: number;
  simulation_only: boolean;
};
type Metrics = {
  simulation_only: boolean; flow_count: number; protocol_counts: Record<string, number>;
  average_latency_ms: number; average_packet_loss_percent: number;
};
type Props = { lang: "en" | "ar" };
const API = "/api/v1";

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Traffic service request failed");
  }
  return response.json() as Promise<T>;
}

export default function TrafficCenter({ lang }: Props) {
  const ar = lang === "ar";
  const number = new Intl.NumberFormat(ar ? "ar-SA" : "en-US", { maximumFractionDigits: 2 });
  const [enabled, setEnabled] = useState(false);
  const [flows, setFlows] = useState<Flow[]>([]);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [status, records, summary] = await Promise.all([
        call<{ enabled: boolean }>(`${API}/traffic/status`),
        call<{ flows: Flow[] }>(`${API}/traffic/flows`),
        call<Metrics>(`${API}/traffic/metrics`),
      ]);
      setEnabled(status.enabled);
      setFlows(records.flows);
      setMetrics(summary);
      setError(false);
    } catch {
      setError(true);
    }
  }, [ar]);

  useEffect(() => { void refresh(); }, [refresh]);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(false);
    try { await action(); await refresh(); }
    catch { setError(true); }
    finally { setBusy(false); }
  }

  const labels = ar ? {
    eyebrow: "محرك محاكاة / حركة الشبكة", title: "محرك حركة الشبكة",
    description: "أنشئ تدفقات افتراضية قابلة للتحليل بين أصول المختبر دون إرسال أي حزم إلى الشبكة.",
    start: "تشغيل المحرك", stop: "إيقاف المحرك", generate: "توليد دفعة تدفقات",
    refresh: "تحديث", flows: "التدفقات المسجلة", count: "عدد التدفقات",
    latency: "متوسط التأخير", loss: "متوسط فقد الحزم", protocol: "البروتوكولات",
    source: "المصدر", destination: "الوجهة", traffic: "الحركة", details: "تفاصيل التدفق",
    empty: "لا توجد تدفقات بعد. شغّل المحرك ثم ولّد دفعة جديدة.",
    active: "المحرك يعمل", inactive: "المحرك متوقف",
    note: "بيانات اصطناعية داخل الذاكرة فقط — لا توجد حزم حقيقية أو اتصالات خارجية.", error: "تعذر تنفيذ عملية حركة الشبكة. تحقق من واجهة API وحاول مجددًا.",
  } : {
    eyebrow: "REALISM ENGINE / NETWORK TRAFFIC", title: "Synthetic traffic engine",
    description: "Generate analyzable virtual flows between lab assets without sending packets to any network.",
    start: "Start engine", stop: "Stop engine", generate: "Generate flow batch",
    refresh: "Refresh", flows: "Recorded flows", count: "Flow count",
    latency: "Average latency", loss: "Average packet loss", protocol: "Protocols",
    source: "Source", destination: "Destination", traffic: "Traffic", details: "Flow details",
    empty: "No flows yet. Start the engine, then generate a new batch.",
    active: "Engine running", inactive: "Engine stopped",
    note: "Synthetic in-memory data only — no real packets or external connections.", error: "Unable to complete the traffic operation. Check the API and try again.",
  };

  return <section className="panel traffic-center" id="traffic" dir={ar ? "rtl" : "ltr"}>
    <div className="panel-head">
      <div><span className="eyebrow">{labels.eyebrow}</span><h2>{labels.title}</h2><p>{labels.description}</p></div>
      <span className={`traffic-state ${enabled ? "is-active" : ""}`}><i />{enabled ? labels.active : labels.inactive}</span>
    </div>
    <div className="traffic-visual">
      <img src={ar?"/cyber-range-ar.svg":"/cyber-range.svg"} alt={ar ? "رسم توضيحي لمختبر شبكات وأمن سيبراني معزول" : "Isolated network and cybersecurity lab illustration"} />
      <div className="traffic-visual-copy"><b>{ar ? "من البيانات إلى الرؤية" : "From flows to insight"}</b><span>{labels.note}</span></div>
      <div className="traffic-controls">
        {!enabled
          ? <button disabled={busy} onClick={() => void run(() => call(`${API}/traffic/generator/start`, { method: "POST", body: JSON.stringify({ seed: 2026, flows_per_read: 5, base_latency_ms: 8, jitter_ms: 2, base_packet_loss_percent: 0.2, congestion_factor: 0.15 }) }))}><Play size={15}/>{labels.start}</button>
          : <button className="stop" disabled={busy} onClick={() => void run(() => call(`${API}/traffic/generator/stop`, { method: "POST" }))}><Square size={14}/>{labels.stop}</button>}
        <button className="secondary" disabled={busy || !enabled} onClick={() => void run(() => call(`${API}/traffic/flows/generate`, { method: "POST" }))}><Waves size={15}/>{labels.generate}</button>
        <button className="icon-button" disabled={busy} onClick={() => void refresh()} aria-label={labels.refresh}><RefreshCw size={16}/></button>
      </div>
    </div>
    {error && <div className="traffic-error">{labels.error}</div>}
    <div className="traffic-metrics">
      <div><small>{labels.count}</small><strong>{metrics?.flow_count ?? 0}</strong></div>
      <div><small>{labels.latency}</small><strong>{number.format(metrics?.average_latency_ms ?? 0)}<em> ms</em></strong></div>
      <div><small>{labels.loss}</small><strong>{number.format(metrics?.average_packet_loss_percent ?? 0)}<em>%</em></strong></div>
      <div><small>{labels.protocol}</small><strong>{Object.keys(metrics?.protocol_counts ?? {}).length}</strong></div>
    </div>
    <div className="traffic-table-wrap">
      <div className="traffic-table-title"><b>{labels.flows}</b><span>{flows.length} / 100</span></div>
      {flows.length ? <div className="traffic-table">
        <div className="traffic-table-head"><span>{labels.source}</span><span>{labels.destination}</span><span>{labels.traffic}</span><span>{labels.details}</span></div>
        {flows.slice(0, 8).map(flow => <div className="traffic-row" key={flow.id}>
          <b>{flow.source_asset}</b><b>{flow.destination_asset}</b>
          <span>{flow.protocol}:{flow.destination_port} · {number.format(flow.packets)} {ar?"حزمة":"packets"}</span>
          <span>{number.format(flow.latency_ms)} ms · {number.format(flow.packet_loss_percent)}% {ar?"فقد الحزم":"packet loss"}</span>
        </div>)}
      </div> : <div className="traffic-empty"><Activity size={18}/>{labels.empty}</div>}
    </div>
  </section>;
}

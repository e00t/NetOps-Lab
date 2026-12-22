import { useCallback, useEffect, useMemo, useState } from "react";
import { Activity, AlertTriangle, CheckCircle2, Clock3, Gauge, RadioTower, RefreshCw, ShieldCheck, Zap } from "lucide-react";

type Lang = "ar" | "en";
type Bus = { id:string; city_id:string; city:string; city_ar:string; voltage_level_kv:number; voltage_pu:number; angle_degree:number; frequency_hz:number; in_service:boolean };
type City = { id:string; name:string; name_ar:string };
type Generator = { id:string; in_service:boolean; p_mw:number; q_mvar:number; voltage_pu:number };
type Line = { id:string; in_service:boolean; p_from_mw:number; q_from_mvar:number; current_ka:number; loading_percent:number };
type Transformer = { id:string; in_service:boolean; p_hv_mw:number; q_hv_mvar:number; current_hv_ka:number; loading_percent:number };
type Load = { id:string; p_mw:number; q_mvar:number; in_service:boolean };
type Breaker = { id:string; asset_id:string; asset_type:string; closed:boolean };
type Alarm = { alarm_id:number; relay:string; condition:string; target_id:string; severity:string; state:string; measured:number; threshold:number; unit:string; first_raised:string; last_seen:string; acknowledged_by?:string|null; acknowledged_at?:string|null };
type Sample = { recorded_at:string; value:number; unit:string; quality:string };
type Audit = { audit_id:number; occurred_at:string; actor:string; command:string; target_id:string|null; outcome:string; reason:string };
type RTU = { rtu_id:string; city_id:string; city:string; city_ar:string; gateway_id:string; path_links:string[]; connected:boolean; status:"connected"|"degraded"|"disconnected"; quality:"GOOD"|"UNCERTAIN"|"BAD"; reason:string|null; last_good_at:string|null; data_age_seconds:number|null };
type Communications = { simulation_only:boolean; source:string; source_available:boolean; gateway_id:string; gateway_status:"connected"|"degraded"|"disconnected"; connected_rtus:number; total_rtus:number; endpoints:RTU[]; alarms:{alarm_id:string;target_id:string;condition:string;severity:string;quality:string;state:string}[]; observed_at:string };
type Snapshot = { simulation_only:boolean; topology_profile:string; nominal_frequency_hz:number; solver:{converged:boolean;algorithm:string;total_load_mw:number;total_load_mvar:number;total_line_losses_mw:number;total_transformer_losses_mw:number}; operational_status:string; communications:Communications; cities:City[]; buses:Bus[]; generators:Generator[]; lines:Line[]; transformers:Transformer[]; loads:Load[]; breakers:Breaker[]; alarms:Alarm[] };
const api="/api/v1/scada";
async function call<T>(path:string,init?:RequestInit):Promise<T>{
  const response=await fetch(path,{...init,headers:{"Content-Type":"application/json",...init?.headers}});
  if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail||"SCADA request failed");}
  return response.json() as Promise<T>;
}
const words={
 ar:{title:"مركز التحكم الكهربائي",sub:"SCADA · نظام مراقبة وتحكم تدريبي لشبكة كهربائية افتراضية",simulation:"محاكاة فقط · غير متصل بأي بنية كهربائية حقيقية",refresh:"تحديث",normal:"الحالة مستقرة",attention:"تتطلب الانتباه",solver:"حل تدفق الأحمال",converged:"متقارب",failed:"غير متقارب",frequency:"التردد الاسمي",load:"إجمالي الحمل",losses:"خسائر الخطوط",transformerLoss:"خسائر المحولات",cities:"المدن والمحطات",sld:"المخطط الأحادي للشبكة",sldHint:"اختر معدة من القائمة لعرض قياساتها والتحكم بالقاطع المرتبط بها.",generation:"التوليد",transmission:"النقل",distribution:"التوزيع",equipment:"المعدات",bus:"قضبان التوزيع",line:"خط نقل",transformer:"محول",generator:"مولد",consumer:"حمل",closed:"مغلق",open:"مفتوح",inService:"في الخدمة",outService:"خارج الخدمة",selected:"المعدة المحددة",choose:"اختر معدة",voltage:"الجهد",loading:"نسبة التحميل",power:"القدرة الفعالة",current:"التيار",breaker:"القاطع المرتبط",openBreaker:"فتح القاطع",closeBreaker:"إغلاق القاطع",interlock:"يُتحقق من تشابكات الحماية قبل قبول أمر الإغلاق. قد يُرفض الأمر تلقائيًا.",alarms:"مركز الإنذارات",noAlarms:"لا توجد إنذارات ضمن هذا العرض.",ack:"إقرار الإنذار",acknowledged:"تم الإقرار",active:"نشط",cleared:"تمت المعالجة",alarmAll:"الكل",alarmActive:"نشط",alarmAcknowledged:"تم الإقرار",alarmCleared:"تمت المعالجة",critical:"حرج",warning:"تحذير",historian:"المسجل التاريخي",trend:"منحنى القياسات",tag:"نقطة القياس",measurement:"القياس",noSamples:"لا توجد عينات بعد. حدّث القياسات لتكوين سجل تاريخي.",audit:"سجل أوامر المشغل",noAudit:"لا توجد أوامر مسجلة.",actor:"المشغل",command:"الأمر",result:"النتيجة",target:"المعدة",time:"الوقت",accepted:"مقبول",rejected:"مرفوض",failedOutcome:"فشل",loadControl:"تغيير الحمل التدريبي",selectLoad:"اختر الحمل",factor:"معامل الحمل",apply:"تطبيق التغيير",safety:"بيئة تدريب معزولة. لا تستخدم هذه الواجهة للتحكم في محطات أو معدات حقيقية.",loadingData:"جارٍ تحميل بيانات SCADA…",loadError:"تعذر تحميل بيانات SCADA. تحقق من تشغيل API.",actionError:"تعذر تنفيذ الأمر. راجع سجل الأوامر والإنذارات.",noEquipment:"لا توجد معدات متاحة.",mw:"ميجاواط",mvar:"ميجافار",kv:"كيلوفولت",pu:"لكل وحدة",percent:"٪",refreshing:"جارٍ التحديث",lastUpdate:"آخر تحديث",topology:"شبكة تدريب خيالية للمنطقة الغربية · خمس مدن",overview:"نظرة عامة",historyCount:"عينة",communications:"اتصالات المحطات",gateway:"بوابة SCADA",rtuConnected:"متصل",rtuDegraded:"اتصال متدهور",rtuDisconnected:"فقد الاتصال",dataQuality:"جودة البيانات",lastGood:"آخر قياس سليم",unknownPath:"مسار اتصال غير معروف",commAlarms:"إنذارات الاتصالات",activeCommAlarms:"إنذار نشط",qualityGood:"سليمة",qualityUncertain:"غير مؤكدة",qualityBad:"سيئة",age:"عمر آخر قياس",linkDown:"انقطاع رابط الشبكة",qualityCritical:"تدهور حرج في الاتصال",qualityDegraded:"تدهور جودة الاتصال"}
,en:{title:"POWER SYSTEM CONTROL ROOM",sub:"SCADA · Supervisory monitoring and control for a virtual training grid",simulation:"SIMULATION ONLY · NOT CONNECTED TO REAL POWER INFRASTRUCTURE",refresh:"Refresh",normal:"System normal",attention:"Attention required",solver:"Load-flow solver",converged:"Converged",failed:"Not converged",frequency:"Nominal frequency",load:"Total demand",losses:"Line losses",transformerLoss:"Transformer losses",cities:"Cities & substations",sld:"Single-line diagram",sldHint:"Select equipment to inspect live measurements and its associated breaker.",generation:"GENERATION",transmission:"TRANSMISSION",distribution:"DISTRIBUTION",equipment:"Equipment",bus:"Busbar",line:"Transmission line",transformer:"Transformer",generator:"Generator",consumer:"Load",closed:"CLOSED",open:"OPEN",inService:"IN SERVICE",outService:"OUT OF SERVICE",selected:"Selected equipment",choose:"Select equipment",voltage:"Voltage",loading:"Loading",power:"Active power",current:"Current",breaker:"Associated breaker",openBreaker:"Open breaker",closeBreaker:"Close breaker",interlock:"Protection interlocks are checked before a close command is accepted. Unsafe commands may be rejected.",alarms:"Alarm management",noAlarms:"No alarms in this view.",ack:"Acknowledge",acknowledged:"Acknowledged",active:"Active",cleared:"Cleared",alarmAll:"All",alarmActive:"Active",alarmAcknowledged:"Acknowledged",alarmCleared:"Cleared",critical:"Critical",warning:"Warning",historian:"Historian",trend:"Measurement trend",tag:"Tag",measurement:"Measurement",noSamples:"No samples yet. Refresh measurements to build a historical series.",audit:"Operator command audit",noAudit:"No operator commands recorded.",actor:"Operator",command:"Command",result:"Result",target:"Target",time:"Time",accepted:"Accepted",rejected:"Rejected",failedOutcome:"Failed",loadControl:"Training load adjustment",selectLoad:"Select load",factor:"Load factor",apply:"Apply change",safety:"Isolated training environment. Never use this interface to control real substations or equipment.",loadingData:"Loading SCADA data…",loadError:"Unable to load SCADA data. Check that the API is running.",actionError:"Command failed. Review the audit log and alarms.",noEquipment:"No equipment available.",mw:"MW",mvar:"Mvar",kv:"kV",pu:"p.u.",percent:"%",refreshing:"Refreshing",lastUpdate:"Last update",topology:"Fictional Western Region training grid · Five cities",overview:"Overview",historyCount:"samples",communications:"Substation communications",gateway:"SCADA gateway",rtuConnected:"Connected",rtuDegraded:"Degraded",rtuDisconnected:"Disconnected",dataQuality:"Data quality",lastGood:"Last good sample",unknownPath:"Unknown communication path",commAlarms:"Communication alarms",activeCommAlarms:"active alarms",qualityGood:"GOOD",qualityUncertain:"UNCERTAIN",qualityBad:"BAD",age:"Last sample age",linkDown:"Network link down",qualityCritical:"Critical communication degradation",qualityDegraded:"Degraded communication quality"}
};

export default function ScadaCenter({lang}:{lang:Lang}){
 const t=words[lang],rtl=lang==="ar";
 const [snapshot,setSnapshot]=useState<Snapshot|null>(null);
 const [alarms,setAlarms]=useState<Alarm[]>([]);
 const [alarmFilter,setAlarmFilter]=useState<"active"|"acknowledged"|"cleared"|"all">("active");
 const [audit,setAudit]=useState<Audit[]>([]);
 const [samples,setSamples]=useState<Sample[]>([]);
 const [selected,setSelected]=useState("");
 const [selectedLoad,setSelectedLoad]=useState("");
 const [factor,setFactor]=useState("1.10");
 const [measurement,setMeasurement]=useState("voltage_pu");
 const [busy,setBusy]=useState(false);
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState("");
 const [updated,setUpdated]=useState("");
 const refresh=useCallback(async()=>{
  try{
   const [s,a,h]=await Promise.all([call<Snapshot>(api+"/snapshot"),call<{alarms:Alarm[]}>(api+"/alarms?limit=50"),call<{entries:Audit[]}>(api+"/audit?limit=20")]);
   setSnapshot(s);setAlarms(a.alarms);setAudit(h.entries);setSelected(current=>current||s.buses[0]?.id||"");setSelectedLoad(current=>current||s.loads[0]?.id||"");setUpdated(new Date().toISOString());setError("");
  }catch{setError("load");}finally{setLoading(false);}
 },[]);
 useEffect(()=>{void refresh();const timer=window.setInterval(()=>void refresh(),5000);return()=>window.clearInterval(timer);},[refresh]);
 const equipment=useMemo(()=>{
  if(!snapshot)return [];
  return [
   ...snapshot.generators.map(item=>({id:item.id,type:"generator",item,name:item.id})),
   ...snapshot.lines.map(item=>({id:item.id,type:"line",item,name:item.id})),
   ...snapshot.transformers.map(item=>({id:item.id,type:"transformer",item,name:item.id})),
   ...snapshot.buses.map(item=>({id:item.id,type:"bus",item,name:item.id})),
   ...snapshot.loads.map(item=>({id:item.id,type:"load",item,name:item.id}))
  ];
 },[snapshot]);
 const picked=equipment.find(item=>item.id===selected);
 const breaker=picked?snapshot?.breakers.find(item=>item.asset_id===picked.id):undefined;
 const targetOptions=useMemo(()=>{
  if(!snapshot)return [];
  if(measurement==="voltage_pu")return snapshot.buses.map(x=>({id:x.id,label:x.id}));
  if(measurement==="loading_percent")return [...snapshot.lines,...snapshot.transformers].map(x=>({id:x.id,label:x.id}));
  if(measurement==="p_mw")return [...snapshot.generators,...snapshot.loads].map(x=>({id:x.id,label:x.id}));
  return snapshot.buses.map(x=>({id:x.id,label:x.id}));
 },[snapshot,measurement]);
 const [historianTarget,setHistorianTarget]=useState("");
 useEffect(()=>{if(targetOptions.length&&!targetOptions.some(x=>x.id===historianTarget))setHistorianTarget(targetOptions[0].id);},[targetOptions,historianTarget]);
 const loadSeries=useCallback(async()=>{
  if(!historianTarget)return;
  try{const result=await call<{points:Sample[]}>(api+"/historian/series?"+new URLSearchParams({target_id:historianTarget,measurement,limit:"120"}));setSamples(result.points);}catch{setSamples([]);}
 },[historianTarget,measurement]);
 useEffect(()=>{void loadSeries();const timer=window.setInterval(()=>void loadSeries(),10000);return()=>window.clearInterval(timer);},[loadSeries,updated]);
 async function operate(path:string){
  setBusy(true);setError("");
  try{await call(path,{method:"POST",body:JSON.stringify({actor:"local-operator"})});await refresh();await loadSeries();}
  catch{setError("action");await refresh();}
  finally{setBusy(false);}
 }
 async function acknowledge(alarmId:number){
  setBusy(true);setError("");
  try{await call(api+"/alarms/"+alarmId+"/acknowledge",{method:"POST",body:JSON.stringify({actor:"local-operator"})});await refresh();}
  catch{setError("action");}
  finally{setBusy(false);}
 }
 async function changeLoad(){
  if(!selectedLoad)return;
  setBusy(true);setError("");
  try{await call(api+"/loads/"+selectedLoad+"/factor",{method:"POST",body:JSON.stringify({factor:Number(factor),actor:"local-operator"})});await refresh();await loadSeries();}
  catch{setError("action");}
  finally{setBusy(false);}
 }
 const fmt=(n:number,d=2)=>Number(n).toLocaleString(rtl?"ar-SA":"en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
 const cityName=(city:City)=>rtl?city.name_ar:city.name;
 const visibleAlarms=alarms.filter(alarm=>alarmFilter==="all"||(alarmFilter==="cleared"?alarm.state==="cleared":alarmFilter==="acknowledged"?alarm.state==="active"&&Boolean(alarm.acknowledged_at):alarm.state==="active"&&!alarm.acknowledged_at));
 const selectedBus=snapshot?.buses.find(x=>x.id===selected);
 const selectedLine=snapshot?.lines.find(x=>x.id===selected);
 const selectedTransformer=snapshot?.transformers.find(x=>x.id===selected);
 const selectedGenerator=snapshot?.generators.find(x=>x.id===selected);
 const selectedLoadData=snapshot?.loads.find(x=>x.id===selected);
 const value=selectedBus?selectedBus.voltage_pu:selectedLine?.loading_percent??selectedTransformer?.loading_percent??selectedGenerator?.p_mw??selectedLoadData?.p_mw??0;
 const valueLabel=selectedBus?t.voltage:selectedLine||selectedTransformer?t.loading:t.power;
 const valueUnit=selectedBus?t.pu:selectedLine||selectedTransformer?t.percent:t.mw;
 const linePoints=samples.length?samples.map((p,i)=>{const x=samples.length===1?50:i/(samples.length-1)*940+30;return [x,p.value] as [number,number];}):[];
 const min=linePoints.length?Math.min(...linePoints.map(p=>p[1])):0,max=linePoints.length?Math.max(...linePoints.map(p=>p[1])):1;
 const points=linePoints.map(([x,y])=>`${x},${350-(max===min?0.5:(y-min)/(max-min))*270}`).join(" ");
 const cities=snapshot?.cities||[];
 const cityX=(index:number)=>100+index*200;
 const cityBus=(cityId:string,level:string)=>snapshot?.buses.find(b=>b.city_id===cityId&&String(b.voltage_level_kv)===level);
 const breakerFor=(assetId:string)=>snapshot?.breakers.find(b=>b.asset_id===assetId);
 const lineStatus=(lineId:string)=>{const br=breakerFor(lineId);return br?.closed&&snapshot?.lines.find(x=>x.id===lineId)?.in_service;};
 const equipmentLabel=(type:string)=>(({bus:t.bus,line:t.line,transformer:t.transformer,generator:t.generator,load:t.consumer} as Record<string,string>)[type]||type);
 if(loading&&!snapshot)return <section className="scada-center"><p className="scada-loading">{t.loadingData}</p></section>;
 return <section className="scada-center" dir={rtl?"rtl":"ltr"} lang={lang}>
  <header className="scada-heading">
   <div><div className="scada-kicker"><RadioTower size={14}/> {rtl?"منظومة التشغيل والتحكم":"POWER SYSTEM OPERATIONS"}</div><h2>{t.title}</h2><p>{t.sub}</p></div>
   <div className="scada-heading-actions"><span className="scada-live"><i/> {t.simulation}</span><button className="scada-refresh" onClick={()=>void refresh()} disabled={busy}><RefreshCw size={14}/>{t.refresh}</button></div>
  </header>
  {error&&<div className="scada-error" role="alert"><AlertTriangle size={15}/>{error==="load"?t.loadError:t.actionError}</div>}
  {snapshot&&<>
   <div className="scada-status-strip"><span className={snapshot.operational_status==="normal"?"healthy":"attention"}><i/>{snapshot.operational_status==="normal"?t.normal:t.attention}</span><span><ShieldCheck size={14}/>{t.solver}: {snapshot.solver.converged?t.converged:t.failed}</span><span><Clock3 size={14}/>{t.lastUpdate}: {updated?new Date(updated).toLocaleTimeString(rtl?"ar-SA":"en-US"): "—"}</span></div>
   <section className="scada-comms-panel" aria-label={t.communications}>
    <div className="scada-comms-heading"><div><span>COMMUNICATIONS / RTU</span><h3>{t.communications}</h3></div><b className={snapshot.communications.gateway_status}>{t.gateway} · {snapshot.communications.gateway_status==="connected"?t.rtuConnected:snapshot.communications.gateway_status==="degraded"?t.rtuDegraded:t.rtuDisconnected}</b></div>
    <div className="scada-comms-summary"><strong>{snapshot.communications.connected_rtus}/{snapshot.communications.total_rtus}</strong><span>{t.rtuConnected}</span><small>{snapshot.communications.alarms.length} {t.activeCommAlarms}</small><small>{snapshot.communications.source_available? t.lastUpdate+": "+new Date(snapshot.communications.observed_at).toLocaleTimeString(rtl?"ar-SA":"en-US"):t.unknownPath}</small></div>
    {snapshot.communications.alarms.length>0&&<div className="scada-comms-alarms"><b>{t.commAlarms}</b>{snapshot.communications.alarms.map(alarm=><span key={alarm.alarm_id} className={alarm.severity}><AlertTriangle size={12}/>{alarm.target_id} · {alarm.condition}</span>)}</div>}
    <div className="scada-rtu-grid">{snapshot.communications.endpoints.map(endpoint=><article key={endpoint.rtu_id} className={"scada-rtu "+endpoint.status}><span>{rtl?endpoint.city_ar:endpoint.city}</span><b>{endpoint.rtu_id}</b><em>{endpoint.status==="connected"?t.rtuConnected:endpoint.status==="degraded"?t.rtuDegraded:t.rtuDisconnected}</em><small>{t.dataQuality}: {endpoint.quality==="GOOD"?t.qualityGood:endpoint.quality==="UNCERTAIN"?t.qualityUncertain:t.qualityBad}</small>{endpoint.reason&&<small>{endpoint.reason==="link_down"?t.linkDown:endpoint.reason==="communication_quality_critical"?t.qualityCritical:t.qualityDegraded}</small>}{endpoint.last_good_at&&<small>{t.lastGood}: {new Date(endpoint.last_good_at).toLocaleTimeString(rtl?"ar-SA":"en-US")}</small>}{endpoint.data_age_seconds!==null&&<small>{t.age}: {fmt(endpoint.data_age_seconds,1)} s</small>}</article>)}</div>
   </section>
   <div className="scada-kpis">
    <article><span><Gauge size={15}/>{t.load}</span><b>{fmt(snapshot.solver.total_load_mw,1)} <small>{t.mw}</small></b><i>{fmt(snapshot.solver.total_load_mvar,1)} {t.mvar}</i></article>
    <article><span><Zap size={15}/>{t.frequency}</span><b>{fmt(snapshot.nominal_frequency_hz,1)} <small>Hz</small></b><i>{rtl?"القيمة الاسمية للنموذج":"Model nominal value"}</i></article>
    <article><span><Activity size={15}/>{t.losses}</span><b>{fmt(snapshot.solver.total_line_losses_mw,2)} <small>{t.mw}</small></b><i>{t.solver} · AC Newton–Raphson</i></article>
    <article><span><Activity size={15}/>{t.transformerLoss}</span><b>{fmt(snapshot.solver.total_transformer_losses_mw,2)} <small>{t.mw}</small></b><i>{snapshot.lines.length} {t.line} · {snapshot.transformers.length} {t.transformer}</i></article>
   </div>
   <div className="scada-section-title"><div><span>01 / {t.overview}</span><h3>{t.cities}</h3></div><small>{t.topology}</small></div>
   <div className="scada-city-grid">{cities.map(city=>{const bus=cityBus(city.id,"33");const gen=snapshot.generators.find(g=>g.id.toLowerCase().includes(city.id));return <button key={city.id} className="scada-city" onClick={()=>bus&&setSelected(bus.id)}><span>{cityName(city)}</span><b>{bus?fmt(bus.voltage_pu,3):"—"} <small>p.u.</small></b><i>{bus?.in_service?t.inService:t.outService}</i><em>{gen?fmt(gen.p_mw,1)+" "+t.mw:"—"}</em></button>;})}</div>
   <div className="scada-section-title"><div><span>02 / SLD</span><h3>{t.sld}</h3></div><small>{t.transmission} · 380 kV</small></div>
   <div className="scada-sld-wrap">
    <div className="scada-sld-legend"><span><i className="energized"/> 380 kV</span><span><i className="energized mid"/> 110 kV</span><span><i className="energized low"/> 33 kV</span><span><i className="deenergized"/> {rtl?"مفصول":"De-energized"}</span></div>
    <svg className="scada-sld" viewBox="0 0 1000 460" role="img" aria-label={t.sld}>
     {cities.slice(0,5).map((city,i)=>{const x=cityX(i),b380=cityBus(city.id,"380"),b110=cityBus(city.id,"110"),b33=cityBus(city.id,"33"),gen=snapshot.generators.find(g=>g.id.toLowerCase().includes(city.id));return <g key={city.id}>
      {i>0&&<g><line x1={x-200+34} y1="100" x2={x-34} y2="100" className={lineStatus(snapshot.lines[i-1]?.id)?"scada-line":"scada-line off"}/><line x1={x-200+30} y1="155" x2={x-30} y2="155" className={lineStatus(snapshot.lines[5+i-1]?.id)?"scada-line mid":"scada-line off"}/></g>}
      <line x1={x} y1="100" x2={x} y2="155" className="scada-line"/><line x1={x} y1="155" x2={x} y2="160" className="scada-line mid"/><line x1={x} y1="160" x2={x} y2="215" className="scada-line mid"/><line x1={x} y1="215" x2={x} y2="270" className="scada-line low"/>
      <line x1={x-34} y1="100" x2={x+34} y2="100" className={b380?.in_service?"scada-bus":"scada-bus off"}/><line x1={x-30} y1="155" x2={x+30} y2="155" className={b110?.in_service?"scada-bus mid":"scada-bus off"}/><line x1={x-26} y1="215" x2={x+26} y2="215" className={b33?.in_service?"scada-bus low":"scada-bus off"}/>
      <rect x={x-11} y="174" width="22" height="22" rx="3" className="scada-transformer"/><text x={x+17} y="190" className="scada-svg-tiny">T</text>
      <text x={x} y="43" textAnchor="middle" className="scada-svg-city">{cityName(city)}</text><text x={x} y="62" textAnchor="middle" className="scada-svg-label">380 kV</text>{gen&&<g><line x1={x} y1="70" x2={x} y2="96" className="scada-line"/><circle cx={x} cy="70" r="9" className="scada-generator"/><text x={x} y="73" textAnchor="middle" className="scada-svg-tiny">G</text></g>}<text x={x} y="146" textAnchor="middle" className="scada-svg-tiny">110 kV</text><text x={x} y="207" textAnchor="middle" className="scada-svg-tiny">33 kV</text>
      <circle cx={x} cy="100" r="4" className="scada-node"/><circle cx={x} cy="155" r="4" className="scada-node mid"/><circle cx={x} cy="215" r="4" className="scada-node low"/>
      <text x={x} y="300" textAnchor="middle" className="scada-svg-label">{rtl?"حمل المدينة":"City load"}</text><rect x={x-23} y="310" width="46" height="28" rx="4" className="scada-load"/><text x={x} y="328" textAnchor="middle" className="scada-svg-tiny">{fmt(snapshot.loads[i]?.p_mw||0,0)} MW</text>
      <text x={x} y="366" textAnchor="middle" className="scada-svg-tiny">{b33?fmt(b33.voltage_pu,3)+" p.u.":"—"}</text>
      <circle cx={x} cy="155" r="9" fill="transparent" className="scada-hit" onClick={()=>b110&&setSelected(b110.id)}/>
      <circle cx={x} cy="100" r="9" fill="transparent" className="scada-hit" onClick={()=>b380&&setSelected(b380.id)}/>
      <circle cx={x} cy="215" r="9" fill="transparent" className="scada-hit" onClick={()=>b33&&setSelected(b33.id)}/>
     </g>;})}
     <path d="M 900 100 L 965 100 L 965 16 L 35 16 L 35 100 L 100 100" className={lineStatus(snapshot.lines[4]?.id)?"scada-line":"scada-line off"}/>
     <path d="M 900 155 L 975 155 L 975 400 L 25 400 L 25 155 L 100 155" className={lineStatus(snapshot.lines[9]?.id)?"scada-line mid":"scada-line off"}/>
     <text x="28" y="445" className="scada-svg-label">{rtl?"رسم تدريبي توضيحي — ليس مخطط تشغيل حقيقي":"Training schematic — not an operational one-line diagram"}</text>
    </svg>
    <p className="scada-sld-hint">{t.sldHint}</p>
   </div>
   <div className="scada-equipment-layout">
    <section className="scada-panel"><div className="scada-panel-head"><div><span>03 / {t.equipment}</span><h3>{t.selected}</h3></div><select value={selected} onChange={e=>setSelected(e.target.value)} aria-label={t.choose}><option value="">{t.choose}</option>{equipment.map(item=><option key={item.id} value={item.id}>{equipmentLabel(item.type)} · {item.id}</option>)}</select></div>
     {picked?<><div className="scada-selected-title"><b>{picked.id}</b><span className={("in_service" in picked.item&&picked.item.in_service)?"is-on":"is-off"}>{("in_service" in picked.item&&picked.item.in_service)?t.inService:t.outService}</span></div>
      <div className="scada-measure-grid"><div><small>{valueLabel}</small><b>{fmt(value,3)} <i>{valueUnit}</i></b></div>
       {selectedBus&&<div><small>{t.voltage}</small><b>{fmt(selectedBus.voltage_level_kv,0)} <i>{t.kv}</i></b></div>}
       {selectedLine&&<div><small>{t.current}</small><b>{fmt(selectedLine.current_ka,3)} <i>kA</i></b></div>}
       {selectedTransformer&&<div><small>{t.current}</small><b>{fmt(selectedTransformer.current_hv_ka,3)} <i>kA</i></b></div>}
       {selectedGenerator&&<div><small>{t.power}</small><b>{fmt(selectedGenerator.q_mvar,2)} <i>{t.mvar}</i></b></div>}
       {selectedLoadData&&<div><small>{t.power}</small><b>{fmt(selectedLoadData.q_mvar,2)} <i>{t.mvar}</i></b></div>}
      </div>
      {breaker&&<div className="scada-breaker-row"><div><small>{t.breaker}</small><b>{breaker.id} · {breaker.closed?t.closed:t.open}</b></div><div><button disabled={busy||!breaker.closed} onClick={()=>void operate(api+"/breakers/"+breaker.id+"/open")}>{t.openBreaker}</button><button disabled={busy||breaker.closed} onClick={()=>void operate(api+"/breakers/"+breaker.id+"/close")}>{t.closeBreaker}</button></div></div>}
      <p className="scada-interlock"><ShieldCheck size={14}/>{t.interlock}</p>
     </>:<p className="scada-empty">{t.noEquipment}</p>}
    </section>
    <section className="scada-panel scada-load-panel"><div className="scada-panel-head"><div><span>04 / {rtl?"التحكم":"CONTROL"}</span><h3>{t.loadControl}</h3></div><Zap size={18}/></div>
     <label>{t.selectLoad}<select value={selectedLoad} onChange={e=>setSelectedLoad(e.target.value)}>{snapshot.loads.map(item=><option key={item.id} value={item.id}>{item.id}</option>)}</select></label>
     <label>{t.factor}<b>{fmt(Number(factor),2)}×</b><input type="range" min="0" max="2" step="0.05" value={factor} onChange={e=>setFactor(e.target.value)}/></label>
     <button className="scada-action" disabled={busy||!selectedLoad} onClick={()=>void changeLoad()}>{busy?t.refreshing:t.apply}</button>
     <p>{rtl?"يعيد المحرك حساب تدفق الطاقة بعد تغيير الحمل.":"The power-flow solver recalculates after the load changes."}</p>
    </section>
   </div>
   <div className="scada-bottom-grid">
    <section className="scada-panel"><div className="scada-panel-head"><div><span>05 / ALARMS</span><h3>{t.alarms}</h3></div><b className="scada-count">{visibleAlarms.length}</b></div>
     <div className="scada-alarm-filters"><button className={alarmFilter==="active"?"selected":""} onClick={()=>setAlarmFilter("active")}>{t.alarmActive}</button><button className={alarmFilter==="acknowledged"?"selected":""} onClick={()=>setAlarmFilter("acknowledged")}>{t.alarmAcknowledged}</button><button className={alarmFilter==="cleared"?"selected":""} onClick={()=>setAlarmFilter("cleared")}>{t.alarmCleared}</button><button className={alarmFilter==="all"?"selected":""} onClick={()=>setAlarmFilter("all")}>{t.alarmAll}</button></div>
     {visibleAlarms.length?visibleAlarms.map(alarm=><article className="scada-alarm" key={alarm.alarm_id}><span className={alarm.severity==="critical"?"critical":"warning"}><AlertTriangle size={14}/></span><div><b>{alarm.relay} · {alarm.condition}</b><small>{alarm.target_id} · {fmt(alarm.measured,3)} {alarm.unit} / {fmt(alarm.threshold,3)} {alarm.unit}</small><small>{new Date(alarm.first_raised).toLocaleString(rtl?"ar-SA":"en-US")}</small></div><div>{alarm.state==="cleared"?<em>{t.alarmCleared}</em>:alarm.acknowledged_at?<em>{t.alarmAcknowledged}</em>:<button disabled={busy} onClick={()=>void acknowledge(alarm.alarm_id)}>{t.ack}</button>}</div></article>):<p className="scada-empty"><CheckCircle2 size={16}/>{t.noAlarms}</p>}
    </section>
    <section className="scada-panel"><div className="scada-panel-head"><div><span>06 / HISTORIAN</span><h3>{t.historian}</h3></div><Activity size={18}/></div>
     <div className="scada-trend-controls"><label>{t.measurement}<select value={measurement} onChange={e=>setMeasurement(e.target.value)}><option value="voltage_pu">{t.voltage} (p.u.)</option><option value="loading_percent">{t.loading} (%)</option><option value="p_mw">{t.power} (MW)</option></select></label><label>{t.tag}<select value={historianTarget} onChange={e=>setHistorianTarget(e.target.value)}>{targetOptions.map(x=><option key={x.id} value={x.id}>{x.label}</option>)}</select></label></div>
     <div className="scada-chart"><svg viewBox="0 0 1000 400" preserveAspectRatio="none" role="img" aria-label={t.trend}><line x1="30" y1="80" x2="970" y2="80"/><line x1="30" y1="215" x2="970" y2="215"/><line x1="30" y1="350" x2="970" y2="350"/>{points&&<polyline points={points} fill="none" className="scada-chart-line"/>}</svg>{samples.length?<div className="scada-chart-meta"><b>{fmt(samples[samples.length-1].value,4)} {samples[samples.length-1].unit}</b><span>{samples.length} {t.historyCount}</span></div>:<p>{t.noSamples}</p>}</div>
    </section>
   </div>
   <section className="scada-panel scada-audit"><div className="scada-panel-head"><div><span>07 / AUDIT TRAIL</span><h3>{t.audit}</h3></div><span className="scada-count">{audit.length}</span></div>
    {audit.length?<div className="scada-table"><div className="scada-table-head"><span>{t.time}</span><span>{t.actor}</span><span>{t.command}</span><span>{t.target}</span><span>{t.result}</span></div>{audit.slice(0,12).map(item=><div className="scada-table-row" key={item.audit_id}><span>{new Date(item.occurred_at).toLocaleString(rtl?"ar-SA":"en-US")}</span><span>{item.actor}</span><span>{item.command}</span><span>{item.target_id||"—"}</span><span className={item.outcome}>{item.outcome==="accepted"?t.accepted:item.outcome==="rejected"?t.rejected:t.failedOutcome}</span></div>)}</div>:<p className="scada-empty">{t.noAudit}</p>}
   </section>
   <footer className="scada-safety"><ShieldCheck size={16}/>{t.safety}</footer>
  </>}
 </section>;
}

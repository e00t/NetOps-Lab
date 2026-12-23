import { useCallback, useEffect, useMemo, useState } from "react";
import type { ChangeEvent, ReactNode } from "react";
import SkillTree from "./SkillTree";
import MissionCenter from "./MissionCenter";
import LinuxLab from "./LinuxLab";
import TrafficCenter from "./TrafficCenter";
import DetectionCenter from "./DetectionCenter";
import ScadaCenter from "./ScadaCenter";
import { Activity, AlertTriangle, CheckCircle2, Cpu, Network, RefreshCw, Router, Server, Shield, Zap, Cable, ExternalLink, Languages } from "lucide-react";

type Device = { id:string; name:string; type:string; role:string; role_ar?:string; site:string; site_ar?:string; name_ar?:string; status:string; cpu_percent:number; memory_percent:number; interfaces:{id:string;name:string;name_ar?:string;status:string}[] };
type Link = { id:string; source:string; target:string; status:string; latency_ms:number; packet_loss_percent:number };
type Event = { id:string; timestamp:string; severity:string; category:string; message:string; message_ar?:string };
type Incident = { id:string; title:string; title_ar?:string; severity:string; status:string; device_id:string|null };
type Fault = { id:string; target_id:string; fault_type:string; interface_id?:string; value?:number };
type Topology = { devices:Device[]; links:Link[]; faults:Fault[] };
type Integration = { id:string; name:string; summary:string; summary_ar?:string; mode:string; status:string; docs_url:string; capabilities:string[]; capabilities_ar?:string[] };
type ContainerlabStatus = { provider:string; configured:boolean; connected:boolean; message:string; labs:{name:string;status:string}[] };
const API="/api/v1";

async function request<T>(path:string, init?:RequestInit):Promise<T>{
  const response=await fetch(path,{...init,headers:{"Content-Type":"application/json",...init?.headers}});
  if(!response.ok){const body=await response.json().catch(()=>({}));throw new Error(body.detail||"API request failed");}
  return response.json() as Promise<T>;
}
function Icon({type}:{type:string}){
  const props={size:18,strokeWidth:1.8};
  if(type==="router")return <Router {...props}/>;
  if(type==="switch")return <Network {...props}/>;
  if(type==="firewall")return <Shield {...props}/>;
  return <Server {...props}/>;
}
const translations = {
en:{workspace:"WORKSPACE",overview:"Overview",topology:"Topology",incidents:"Incidents",faultSim:"Fault simulator",simMode:"SIMULATION MODE",simNote:"All devices and faults are virtual. No real network traffic is generated.",eyebrow:"OPERATIONS CENTER / OVERVIEW",title:"Network overview",intro:"Monitor your virtual infrastructure and investigate simulated incidents.",live:"LIVE LAB",total:"TOTAL DEVICES",online:"ONLINE",degraded:"DEGRADED",offline:"OFFLINE",totalDetail:"In current topology",onlineDetail:"Healthy endpoints",link:"LINK",nodes:"NODES",cpu:"CPU utilization",memory:"Memory utilization",interfaces:"INTERFACES",ports:"PORTS",up:"UP",down:"DOWN",active:"ACTIVE",degradedDetail:"Partial service impact",offlineDetail:"Unavailable devices",rangeEyebrow:"YOUR CYBER TRAINING WORKSPACE",rangeTitle:"Learn by investigating. Practice by doing.",rangeText:"Build real skills through structured missions, network operations, security analysis, and recovery exercises.",featureRed:"Authorized security assessment",featureBlue:"Detection and incident response",featureRecovery:"Recovery and service verification",integrationsEyebrow:"EXTEND YOUR WORKSPACE",integrations:"Lab integrations",integrationsText:"Connect professional network emulators when you are ready. Integrations stay disconnected until you configure them.",connectors:"03 CONNECTORS",safe:"Safe by default.",safeText:"Containerlab checks are opt-in and read-only. GNS3 and EVE-NG are documentation links only; no credentials or lab commands are stored or executed.",topoTitle:"Infrastructure topology",topoSub:"Interactive simulated network · Select a node to inspect it",details:"Device details",detailsSub:"Selected asset information",selectDevice:"Select a device from the topology.",faultTitle:"Fault injection",faultSub:"Introduce a controlled fault into the virtual lab.",sandbox:"SANDBOX",target:"Target device",faultType:"Fault type",unavailable:"Device unavailable",interfaceDown:"Interface down",packetLoss:"Packet loss",latency:"High latency",interface:"Interface",loss:"Loss (%)",latencyMs:"Latency (ms)",inject:"Inject simulated fault",activeFaults:"ACTIVE FAULTS",restore:"Restore lab",noFaults:"No active faults. Lab is at baseline.",timeline:"Event timeline",timelineSub:"Latest simulator activity",latest:"LATEST",queue:"Incident queue",queueSub:"Issues created by simulated faults",incident:"INCIDENT",asset:"ASSET",severity:"SEVERITY",status:"STATUS",clear:"No active incidents. Your virtual network is clear.",reset:"Reset entire lab",footer:"Built for safe, hands-on network operations learning.",refresh:"Refresh",docs:"Official documentation",notConnected:"NOT CONNECTED",connected:"CONNECTED",check:"Check connection",language:"Choose language",loadError:"Unable to load workspace data. Check that the API is running.",actionError:"The operation failed. Please try again.",pulse:"LAB PULSE",health:"Healthy devices",linksTotal:"Network links",incidentCount:"Open incidents",faultCount:"Active simulated faults",healthHint:"Based on the current virtual topology.",linkHealth:"Selected device links",latencyAvg:"Average latency",lossAvg:"Average packet loss",noLinks:"No connected links"},
ar:{workspace:"مساحة العمل",overview:"نظرة عامة",topology:"طوبولوجيا الشبكة",incidents:"الحوادث",faultSim:"محاكي الأعطال",simMode:"وضع المحاكاة",simNote:"جميع الأجهزة والأعطال افتراضية. لا يتم إنشاء حركة مرور على شبكات حقيقية.",eyebrow:"مركز العمليات / نظرة عامة",title:"نظرة عامة على الشبكة",intro:"راقب البنية الافتراضية وتحقق من الحوادث المحاكية.",live:"المختبر يعمل",total:"إجمالي الأجهزة",online:"متصل",degraded:"متأثر جزئيًا",offline:"متوقف",totalDetail:"في الطوبولوجيا الحالية",onlineDetail:"أجهزة تعمل بصورة سليمة",link:"رابط",nodes:"أجهزة",cpu:"استخدام المعالج",memory:"استخدام الذاكرة",interfaces:"الواجهات",ports:"منافذ",up:"يعمل",down:"متوقف",active:"نشط",degradedDetail:"تأثر جزئي بالخدمة",offlineDetail:"أجهزة غير متاحة",rangeEyebrow:"مساحة التدريب السيبراني",rangeTitle:"تعلّم بالتحقيق، واكتسب المهارة بالممارسة.",rangeText:"ابنِ مهارات حقيقية عبر مهام منظمة وتشغيل الشبكات والتحليل الأمني وتمارين الاستعادة.",featureRed:"تقييم أمني ضمن نطاق مصرح",featureBlue:"الكشف والاستجابة للحوادث",featureRecovery:"استعادة الخدمات والتحقق منها",integrationsEyebrow:"وسّع مساحة عملك",integrations:"تكاملات المختبرات",integrationsText:"اربط محاكيات الشبكات الاحترافية عند الحاجة. تبقى التكاملات غير متصلة حتى تضبطها بنفسك.",connectors:"٣ موصلات",safe:"آمن افتراضيًا.",safeText:"فحص Containerlab اختياري وللقراءة فقط. أما GNS3 وEVE-NG فهما روابط توثيق فقط؛ لا تُخزّن بيانات اعتماد ولا تُنفّذ أوامر مختبر.",topoTitle:"طوبولوجيا البنية التحتية",topoSub:"شبكة افتراضية تفاعلية · اختر جهازًا لفحصه",details:"تفاصيل الجهاز",detailsSub:"معلومات الأصل المحدد",selectDevice:"اختر جهازًا من الطوبولوجيا.",faultTitle:"حقن الأعطال",faultSub:"أدخل عطلًا متحكمًا به في المختبر الافتراضي.",sandbox:"بيئة معزولة",target:"الجهاز المستهدف",faultType:"نوع العطل",unavailable:"توقف الجهاز",interfaceDown:"تعطل الواجهة",packetLoss:"فقد الحزم",latency:"زمن استجابة مرتفع",interface:"الواجهة",loss:"نسبة الفقد (%)",latencyMs:"زمن الاستجابة (مللي ثانية)",inject:"حقن عطل محاكى",activeFaults:"الأعطال النشطة",restore:"استعادة المختبر",noFaults:"لا توجد أعطال نشطة. المختبر في حالته الأساسية.",timeline:"سجل الأحداث",timelineSub:"أحدث أنشطة المحاكي",latest:"الأحدث",queue:"قائمة الحوادث",queueSub:"المشكلات الناتجة عن الأعطال المحاكية",incident:"الحادثة",asset:"الأصل",severity:"الخطورة",status:"الحالة",clear:"لا توجد حوادث نشطة. الشبكة الافتراضية سليمة.",reset:"إعادة ضبط المختبر بالكامل",footer:"صُمم للتعلم العملي الآمن في تشغيل الشبكات.",refresh:"تحديث",docs:"التوثيق الرسمي",notConnected:"غير متصل",connected:"متصل",check:"فحص الاتصال",language:"اختر اللغة",loadError:"تعذر تحميل بيانات مساحة العمل. تحقق من تشغيل واجهة API.",actionError:"تعذر تنفيذ العملية. حاول مرة أخرى.",pulse:"مؤشرات المختبر",health:"الأجهزة السليمة",linksTotal:"روابط الشبكة",incidentCount:"الحوادث المفتوحة",faultCount:"الأعطال المحاكية النشطة",healthHint:"استنادًا إلى الطوبولوجيا الافتراضية الحالية.",linkHealth:"روابط الجهاز المحدد",latencyAvg:"متوسط زمن الاستجابة",lossAvg:"متوسط فقد الحزم",noLinks:"لا توجد روابط متصلة"}
};
export default function App(){
  const [activeSection,setActiveSection]=useState<"home"|"network"|"training"|"security"|"scada"|"integrations">("home");
  const [lang,setLang]=useState<"en"|"ar"|null>(()=>{try{const saved=window.localStorage.getItem("netops-language-choice-v2");return saved==="ar"||saved==="en"?saved:"ar";}catch{return null;}});
  const activeLang=lang??"ar";
  const t=translations[activeLang]; const rtl=activeLang==="ar";
  useEffect(()=>{try{if(lang)window.localStorage.setItem("netops-language-choice-v2",lang);}catch{/* Keep the current session language. */}document.documentElement.lang=activeLang;document.documentElement.dir=rtl?"rtl":"ltr";document.title=lang===null?"اختر اللغة | Choose language — NetOps Lab":rtl?"نت أوبس لاب | تشغيل الشبكات":"NetOps Lab | Network Operations";const description=document.querySelector<HTMLMetaElement>('meta[name="description"]');if(description)description.content=lang===null?"Choose Arabic or English to explore the complete NetOps Lab workspace. / اختر العربية أو الإنجليزية لاستكشاف مساحة العمل كاملة.":rtl?"مساحة تدريب عملية لتشغيل الشبكات والتحليل الأمني والاستجابة للحوادث، باللغة العربية.":"A hands-on workspace for network operations, security analysis, and incident response.";},[lang,activeLang,rtl]);
  const [devices,setDevices]=useState<Device[]>([]);
  const [links,setLinks]=useState<Link[]>([]);
  const [events,setEvents]=useState<Event[]>([]);
  const [incidents,setIncidents]=useState<Incident[]>([]);
  const [faults,setFaults]=useState<Fault[]>([]);
  const [integrations,setIntegrations]=useState<Integration[]>([]);
  const [containerlabStatus,setContainerlabStatus]=useState<ContainerlabStatus|null>(null);
  const [selected,setSelected]=useState("rtr-core");
  const [faultType,setFaultType]=useState("device_down");
  const [faultValue,setFaultValue]=useState("35");
  const [interfaceId,setInterfaceId]=useState("eth0");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState<""|"load"|"action">("");
  const refresh=useCallback(async()=>{
    try{
      const [topology,ev,inc,tools]=await Promise.all([
        request<Topology>(`${API}/topology`),
        request<Event[]>(`${API}/events`),request<Incident[]>(`${API}/incidents`),request<Integration[]>(`${API}/integrations`)
      ]);
      setDevices(topology.devices);setLinks(topology.links);setFaults(topology.faults);setEvents(ev);setIncidents(inc);setIntegrations(tools);setError("");
    }catch{setError("load");}
  },[rtl]);
  useEffect(()=>{void refresh();const timer=window.setInterval(()=>void refresh(),5000);return()=>window.clearInterval(timer);},[refresh]);
  const selectedDevice=devices.find(d=>d.id===selected);
  const counts=useMemo(()=>({online:devices.filter(d=>d.status==="online").length,degraded:devices.filter(d=>d.status==="degraded").length,offline:devices.filter(d=>d.status==="offline").length}),[devices]);
  const activeIncidents=incidents.filter(i=>i.status!=="resolved");
  const selectedLinks=links.filter(link=>link.source===selected||link.target===selected);
  const averageLatency=selectedLinks.length?Math.round(selectedLinks.reduce((sum,link)=>sum+link.latency_ms,0)/selectedLinks.length):0;
  const averageLoss=selectedLinks.length?Number((selectedLinks.reduce((sum,link)=>sum+link.packet_loss_percent,0)/selectedLinks.length).toFixed(1)):0;
  async function run(action:()=>Promise<unknown>){setBusy(true);setError("");try{await action();await refresh();}catch{setError("action");}finally{setBusy(false);}}
  async function inject(){
    if(!selectedDevice)return;
    const body:Record<string,unknown>={target_id:selected,fault_type:faultType};
    if(faultType==="interface_down")body.interface_id=interfaceId;
    if(faultType==="packet_loss"||faultType==="high_latency")body.value=Number(faultValue);
    await run(()=>request(`${API}/faults`,{method:"POST",body:JSON.stringify(body)}));
  }
  return <div className={lang===null?"shell language-unselected":"shell"} dir={rtl?"rtl":"ltr"} lang={activeLang}>
    {lang!==null&&<aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Activity size={21}/></div><div><b>NETOPS LAB</b><small>{rtl?"تشغيل الشبكات":"NETWORK OPERATIONS"}</small></div></div>
      <div className="nav-label">{rtl?"الأقسام":"WORKSPACES"}</div>
      <button className={`nav ${activeSection==="home"?"active":""}`} onClick={()=>setActiveSection("home")}><Activity size={17}/>{rtl?"الرئيسية":"Home"}</button>
      <button className={`nav ${activeSection==="network"?"active":""}`} onClick={()=>setActiveSection("network")}><Network size={17}/>{rtl?"تشغيل الشبكات":"Network Ops"}</button>
      <button className={`nav ${activeSection==="training"?"active":""}`} onClick={()=>setActiveSection("training")}><Cpu size={17}/>{rtl?"التدريب والمهارات":"Training"}</button>
      <button className={`nav ${activeSection==="security"?"active":""}`} onClick={()=>setActiveSection("security")}><Shield size={17}/>{rtl?"الأمن السيبراني":"Security"}</button>
      <button className={`nav ${activeSection==="scada"?"active":""}`} onClick={()=>setActiveSection("scada")}><Zap size={17}/>{rtl?"مختبر SCADA":"SCADA Lab"}</button>
      <button className={`nav ${activeSection==="integrations"?"active":""}`} onClick={()=>setActiveSection("integrations")}><Cable size={17}/>{rtl?"التكاملات":"Integrations"}</button>
      <div className="sidebar-foot"><span className="safe"><i/>{t.simMode}</span><p>{t.simNote}</p><small>NETOPS LAB · v0.1.0</small></div>
    </aside>}
    <main className="main" id="overview">
      <header className="topbar"><div><div className="eyebrow">{lang===null?"LANGUAGE SELECTION / اختيار اللغة":t.eyebrow}</div><h1>{lang===null?"Welcome to NetOps Lab / مرحبًا بك في نت أوبس لاب":activeSection==="home"?(rtl?"مساحة العمل":"Workspace"):activeSection==="network"?(rtl?"تشغيل الشبكات":"Network Operations"):activeSection==="training"?(rtl?"التدريب والمهارات":"Training & Skills"):activeSection==="security"?(rtl?"مركز الأمن السيبراني":"Security Operations"):activeSection==="scada"?(rtl?"مختبر SCADA والطاقة":"SCADA & Power Lab"):(rtl?"تكاملات المختبر":"Lab Integrations")}</h1><p>{lang===null?"Choose English or العربية below the image to enter the complete workspace. / اختر العربية أو الإنجليزية أسفل الصورة للدخول إلى مساحة العمل كاملة.":activeSection==="home"?(rtl?"اختر القسم الذي تريد العمل فيه.":"Select the area you want to work in."):rtl?"مساحة مستقلة بأدواتها ووظائفها.":"A dedicated workspace with its own tools and functions."}</p></div><div className="top-actions">{lang!==null&&<span className="live">● &nbsp; {t.live}</span>}{lang!==null&&<button className="icon-button" onClick={()=>void refresh()} aria-label={t.refresh}><RefreshCw size={17}/></button>}</div></header>
      {error&&<div className="error"><AlertTriangle size={16}/>{error==="load"?t.loadError:t.actionError}</div>}
      <section className="visual-banner" aria-label={lang===null?"NetOps Lab / نت أوبس لاب":rtl?"بنية نت أوبس لاب الافتراضية":"NetOps Lab simulated infrastructure"}><img src={lang===null?"/netops-lab-hero-neutral.svg":rtl?"/netops-lab-hero-ar.svg":"/netops-lab-hero.svg"} alt={lang===null?"Network illustration / رسم توضيحي للشبكة":rtl?"رسم توضيحي لبنية شبكة افتراضية":"Illustration of a virtual network with routers, switches, firewall and servers"} /><div className="banner-copy"><span>{lang===null?"NETWORK OPERATIONS LEARNING / التعلّم في تشغيل الشبكات":t.rangeEyebrow}</span><h2>{lang===null?"NETOPS LAB":t.rangeTitle}</h2><p>{lang===null?"Choose a language below to continue. / اختر اللغة أدناه للمتابعة.":t.rangeText}</p></div></section>
      <section className="language-choice" aria-label="Project language / لغة المشروع">
        <div className="language-choice-copy"><span className="eyebrow">{lang===null?"SELECT YOUR LANGUAGE / حدد لغتك":rtl?"إعدادات اللغة":"WORKSPACE LANGUAGE"}</span><h2>{lang===null?"Choose your project language / اختر لغة المشروع":rtl?"اختر لغة المشروع":"Choose your project language"}</h2><p>{lang===null?"The entire workspace will open in your selected language. / ستُفتح مساحة العمل كاملة باللغة التي تختارها.":rtl?"سيتم تطبيق اختيارك على جميع صفحات وأقسام المشروع.":"Your choice applies to every page and section across the project."}</p></div>
        <div className="language-picker" role="group" aria-label="Project language / لغة المشروع">
          <Languages size={18}/>
          <button type="button" className={lang==="ar"?"selected":""} onClick={()=>setLang("ar")} aria-pressed={lang==="ar"}>العربية</button>
          <button type="button" className={lang==="en"?"selected":""} onClick={()=>setLang("en")} aria-pressed={lang==="en"}>English</button>
        </div>
      </section>
      {lang===null?<section className="language-gate" aria-live="polite"><b>Choose a language to enter the workspace / اختر اللغة للدخول إلى مساحة العمل</b><span>All navigation, tools, lessons, missions, messages and illustrations will follow your choice. / ستتبع القوائم والأدوات والدروس والمهام والرسومات اختيارك.</span></section>:<>
      {activeSection==="home"&&<section className="module-home">
        <div className="module-welcome"><span className="eyebrow">{rtl?"مساحة العمل الرئيسية":"YOUR WORKSPACE"}</span><h2>{rtl?"اختر مساحة العمل التي تحتاجها":"Choose a workspace"}</h2><p>{rtl?"كل قسم مستقل بأدواته ومعلوماته؛ افتح ما تحتاجه فقط.":"Each area has its own tools and information. Open only what you need."}</p></div>
        <div className="module-grid">
          <button className="module-card" onClick={()=>setActiveSection("network")}><span className="module-icon"><Network/></span><b>{rtl?"تشغيل الشبكات":"Network Operations"}</b><small>{rtl?"الطوبولوجيا، حالة الأجهزة، الأعطال والحوادث":"Topology, device health, faults and incidents"}</small><i>{rtl?"فتح القسم ←":"Open workspace →"}</i></button>
          <button className="module-card" onClick={()=>setActiveSection("training")}><span className="module-icon"><Activity/></span><b>{rtl?"التدريب والمهارات":"Training & Skills"}</b><small>{rtl?"مسار المهارات، المهام العملية ومختبر Linux":"Skill tree, guided missions and Linux lab"}</small><i>{rtl?"فتح القسم ←":"Open workspace →"}</i></button>
          <button className="module-card" onClick={()=>setActiveSection("security")}><span className="module-icon"><Shield/></span><b>{rtl?"مركز الأمن السيبراني":"Security Operations"}</b><small>{rtl?"تحليل حركة الشبكة والتنبيهات الأمنية":"Traffic analysis and security alerts"}</small><i>{rtl?"فتح القسم ←":"Open workspace →"}</i></button>
          <button className="module-card" onClick={()=>setActiveSection("scada")}><span className="module-icon"><Zap/></span><b>{rtl?"مختبر SCADA والطاقة":"SCADA & Power Lab"}</b><small>{rtl?"الشبكة الكهربائية الافتراضية والتحكم والمراقبة":"Virtual power grid, control and monitoring"}</small><i>{rtl?"فتح القسم ←":"Open workspace →"}</i></button>
          <button className="module-card" onClick={()=>setActiveSection("integrations")}><span className="module-icon"><Cable/></span><b>{rtl?"تكاملات المختبر":"Lab Integrations"}</b><small>{rtl?"إعدادات وروابط محاكيات الشبكات الخارجية":"External network emulator integrations"}</small><i>{rtl?"فتح القسم ←":"Open workspace →"}</i></button>
        </div>
        <div className="home-note"><Shield size={17}/><span>{rtl?"بيئة تدريب ومحاكاة فقط؛ لا تتصل بشبكات إنتاج أو محطات حقيقية.":"Training and simulation only. No connection to production networks or real power stations."}</span></div>
      </section>}
      {activeSection==="scada"&&<section className="module-page"><ScadaCenter lang={activeLang}/></section>}
      {activeSection==="network"&&<section className="module-page">
      <section className="metrics">
        <Metric label={t.total} value={devices.length} detail={t.totalDetail} icon={<Cpu/>}/>
        <Metric label={t.online} value={counts.online} detail={t.onlineDetail} icon={<CheckCircle2/>} tone="green"/>
        <Metric label={t.degraded} value={counts.degraded} detail={t.degradedDetail} icon={<Activity/>} tone="amber"/>
        <Metric label={t.offline} value={counts.offline} detail={t.offlineDetail} icon={<AlertTriangle/>} tone="red"/>
      </section>
      <section className="lab-pulse" aria-label={t.pulse}>
        <div className="lab-pulse-heading"><div><span className="eyebrow">{t.pulse}</span><p>{t.healthHint}</p></div><span className="pulse-live"><i/> {t.live}</span></div>
        <div className="pulse-grid">
          <article className="pulse-card health-card"><div className="pulse-card-top"><span>{t.health}</span><CheckCircle2 size={16}/></div><strong>{devices.length?Math.round(counts.online/devices.length*100):0}%</strong><div className="pulse-track"><i style={{width:(devices.length?Math.round(counts.online/devices.length*100):0)+"%"}}/></div><small>{counts.online} / {devices.length}</small></article>
          <article className="pulse-card"><div className="pulse-card-top"><span>{t.linksTotal}</span><Network size={16}/></div><strong>{links.length}</strong><small>{t.topoSub}</small></article>
          <article className="pulse-card"><div className="pulse-card-top"><span>{t.incidentCount}</span><AlertTriangle size={16}/></div><strong>{activeIncidents.length}</strong><small>{t.queueSub}</small></article>
          <article className="pulse-card"><div className="pulse-card-top"><span>{t.faultCount}</span><Zap size={16}/></div><strong>{faults.length}</strong><small>{t.faultSub}</small></article>
        </div>
      </section>
      <SkillTree lang={activeLang} />
      <MissionCenter lang={activeLang} />
      <LinuxLab lang={activeLang} />
      <TrafficCenter lang={activeLang} />
      <DetectionCenter lang={activeLang} />
      <section className="integrations-section">
        <div className="section-heading"><div><span className="eyebrow">{t.integrationsEyebrow}</span><h2>{t.integrations}</h2><p>{t.integrationsText}</p></div><span className="integration-count">{t.connectors}</span></div>
        <div className="integration-grid">{integrations.map(item=><article className="integration-card" key={item.id}>
          <div className={`integration-mark ${item.id}`}><Cable size={22}/></div>
          <div className="integration-copy"><div className="integration-title"><h3>{item.name}</h3><span className="connector-state">{item.id==="containerlab"&&containerlabStatus?.connected?t.connected:t.notConnected}</span></div><p>{rtl?(item.summary_ar||item.summary):item.summary}</p>
          <div className="capabilities">{(rtl?(item.capabilities_ar||item.capabilities):item.capabilities).map(cap=><span key={cap}>{cap}</span>)}</div>
          <a href={item.docs_url} target="_blank" rel="noreferrer">{t.docs} <ExternalLink size={12}/></a>
          {item.id==="containerlab"&&<><button className="connector-button" disabled={busy} onClick={()=>void run(async()=>{const result=await request<ContainerlabStatus>(API+"/integrations/containerlab/status");setContainerlabStatus(result);})}><RefreshCw size={12}/> {t.check}</button>
          {containerlabStatus&&<div className={"connector-result "+(containerlabStatus.connected?"connected":"disconnected")}><b>{containerlabStatus.connected?t.connected:containerlabStatus.configured?(rtl?"فشل الاتصال":"Connection failed"):(rtl?"غير مهيأ":"Not configured")}</b><span>{rtl?(containerlabStatus.connected?"تم الاتصال بنجاح":containerlabStatus.configured?"تعذر الاتصال بخدمة Containerlab.":"لم يتم إعداد الاتصال بخدمة Containerlab."):containerlabStatus.message}</span>{containerlabStatus.labs.length>0&&<ul>{containerlabStatus.labs.map(lab=><li key={lab.name}>{lab.name}<small>{rtl?({running:"يعمل",exited:"متوقف"}[lab.status]||lab.status):lab.status}</small></li>)}</ul>}</div>}</>}</div>
        </article>)}</div>
        <div className="integration-note"><Shield size={16}/><span><b>{t.safe}</b> {t.safeText}</span></div>
      </section>
      <div className="primary-grid">
        <section className="panel" id="topology"><PanelHead title={t.topoTitle} subtitle={t.topoSub} tag={`${devices.length} ${t.nodes} / ${links.length} ${t.link}`}/>
          <NetworkMap devices={devices} links={links} selected={selected} onSelect={setSelected} lang={activeLang}/>
          <div className="legend"><span><i className="dot online"/>{t.online}</span><span><i className="dot degraded"/>{t.degraded}</span><span><i className="dot offline"/>{t.offline}</span><span><i className="legend-line"/>{t.link}</span></div>
        </section>
        <section className="panel"><PanelHead title={t.details} subtitle={t.detailsSub}/>
          {selectedDevice?<><div className="identity"><div className="device-icon"><Icon type={selectedDevice.type}/></div><div className="identity-text"><b>{rtl?(selectedDevice.name_ar||selectedDevice.name):selectedDevice.name}</b><small>{selectedDevice.id} · {rtl?(selectedDevice.site_ar||selectedDevice.site):selectedDevice.site}</small></div><Status status={selectedDevice.status} lang={activeLang}/></div><p className="role">{rtl?(selectedDevice.role_ar||selectedDevice.role):selectedDevice.role}</p>
            <div className="meters"><Meter label={t.cpu} value={selectedDevice.cpu_percent}/><Meter label={t.memory} value={selectedDevice.memory_percent}/></div>
            <div className="link-health"><div className="link-health-heading"><b>{t.linkHealth}</b><span>{selectedLinks.length} {t.link}</span></div>{selectedLinks.length?<div className="link-health-grid"><div><small>{t.latencyAvg}</small><strong>{averageLatency} <i>ms</i></strong></div><div><small>{t.lossAvg}</small><strong>{averageLoss}<i>%</i></strong></div></div>:<p className="empty">{t.noLinks}</p>}</div>
            <div className="interfaces-title">{t.interfaces} <span>{selectedDevice.interfaces.length} {t.ports}</span></div>
            {selectedDevice.interfaces.map(i=><div className="interface" key={i.id}><i className={i.status}/><div><b>{rtl?(i.name_ar||i.name):i.name}</b><small>{i.id}</small></div><span className={i.status}>{i.status==="up"?t.up:t.down}</span></div>)}
          </>:<p className="empty">{t.selectDevice}</p>}
        </section>
      </div>
      <div className="secondary-grid">
        <section className="panel" id="fault-simulator"><PanelHead title={t.faultTitle} subtitle={t.faultSub} tag={t.sandbox}/>
          <div className="form-grid"><label>{t.target}<select value={selected} onChange={e=>setSelected(e.target.value)}>{devices.map(d=><option key={d.id} value={d.id}>{rtl?(d.name_ar||d.name):d.name}</option>)}</select></label>
            <label>{t.faultType}<select value={faultType} onChange={e=>setFaultType(e.target.value)}><option value="device_down">{t.unavailable}</option><option value="interface_down">{t.interfaceDown}</option><option value="packet_loss">{t.packetLoss}</option><option value="high_latency">{t.latency}</option></select></label>
            {faultType==="interface_down"&&<label>{t.interface}<select value={interfaceId} onChange={e=>setInterfaceId(e.target.value)}>{(selectedDevice?.interfaces||[]).map(i=><option key={i.id} value={i.id}>{rtl?(i.name_ar||i.name):i.name} ({i.id})</option>)}</select></label>}
            {(faultType==="packet_loss"||faultType==="high_latency")&&<label>{faultType==="packet_loss"?t.loss:t.latencyMs}<input type="number" min="0" max={faultType==="packet_loss"?"100":"60000"} value={faultValue} onChange={e=>setFaultValue(e.target.value)}/></label>}
            <button className="primary-button" disabled={busy||!selectedDevice} onClick={()=>void inject()}><Zap size={15}/>{t.inject}</button>
          </div>
          <div className="faults"><b>{t.activeFaults} <span>{faults.length}</span></b>{faults.length?faults.map(f=><div className="fault-row" key={f.id}><span>{rtl?({device_down:"توقف الجهاز",interface_down:"تعطل الواجهة",packet_loss:"فقد الحزم",high_latency:"زمن استجابة مرتفع"}[f.fault_type]||f.fault_type):f.fault_type.split("_").join(" ")}</span><small>{f.target_id}</small><button disabled={busy} onClick={()=>void run(()=>request(`${API}/faults/${f.id}/resolve`,{method:"POST"}))}>{t.restore}</button></div>):<p>{t.noFaults}</p>}</div>
        </section>
        <section className="panel"><PanelHead title={t.timeline} subtitle={t.timelineSub} tag={`${t.latest} ${events.length}`}/>
          <div className="events">{events.slice(0,7).map(ev=><div className="event" key={ev.id}><i className={ev.severity}/><div><p>{rtl?(ev.message_ar||ev.message):ev.message}</p><small>{new Date(ev.timestamp).toLocaleString(activeLang==="ar"?"ar-SA":"en-US")} · {rtl?({system:"النظام",fault:"عطل",incident:"حادثة",traffic:"حركة الشبكة",security:"الأمن",training:"التدريب"}[ev.category]||ev.category):ev.category}</small></div></div>)}{!events.length&&<p className="empty">{rtl?"لا توجد أحداث مسجلة.":"No events recorded."}</p>}</div>
        </section>
      </div>
      <section className="panel incident-panel" id="incidents"><PanelHead title={t.queue} subtitle={t.queueSub} tag={`${activeIncidents.length} ${t.active}`}/>
        {activeIncidents.length?<div className="incident-table"><div className="incident-head"><span>{t.incident}</span><span>{t.asset}</span><span>{t.severity}</span><span>{t.status}</span></div>{activeIncidents.map(i=><div className="incident-row" key={i.id}><b>{rtl?(i.title_ar||i.title):i.title}</b><span>{i.device_id}</span><Status status={i.severity} lang={activeLang}/><Status status={i.status} lang={activeLang}/></div>)}</div>:<div className="clear"><CheckCircle2 size={19}/>{t.clear}</div>}
      </section>
      <PersonalBackup lang={activeLang}/>
      <footer>NETOPS LAB <span>{t.footer}</span><button disabled={busy} onClick={()=>void run(()=>request(`${API}/lab/reset`,{method:"POST"}))}>{t.reset}</button></footer>
      <div className="primary-grid">
        <section className="panel" id="topology"><PanelHead title={t.topoTitle} subtitle={t.topoSub} tag={`${devices.length} ${t.nodes} / ${links.length} ${t.link}`}/>
          <NetworkMap devices={devices} links={links} selected={selected} onSelect={setSelected} lang={activeLang}/>
          <div className="legend"><span><i className="dot online"/>{t.online}</span><span><i className="dot degraded"/>{t.degraded}</span><span><i className="dot offline"/>{t.offline}</span><span><i className="legend-line"/>{t.link}</span></div>
        </section>
        <section className="panel"><PanelHead title={t.details} subtitle={t.detailsSub}/>
          {selectedDevice?<><div className="identity"><div className="device-icon"><Icon type={selectedDevice.type}/></div><div className="identity-text"><b>{rtl?(selectedDevice.name_ar||selectedDevice.name):selectedDevice.name}</b><small>{selectedDevice.id} · {rtl?(selectedDevice.site_ar||selectedDevice.site):selectedDevice.site}</small></div><Status status={selectedDevice.status} lang={activeLang}/></div><p className="role">{rtl?(selectedDevice.role_ar||selectedDevice.role):selectedDevice.role}</p>
            <div className="meters"><Meter label={t.cpu} value={selectedDevice.cpu_percent}/><Meter label={t.memory} value={selectedDevice.memory_percent}/></div>
            <div className="link-health"><div className="link-health-heading"><b>{t.linkHealth}</b><span>{selectedLinks.length} {t.link}</span></div>{selectedLinks.length?<div className="link-health-grid"><div><small>{t.latencyAvg}</small><strong>{averageLatency} <i>ms</i></strong></div><div><small>{t.lossAvg}</small><strong>{averageLoss}<i>%</i></strong></div></div>:<p className="empty">{t.noLinks}</p>}</div>
            <div className="interfaces-title">{t.interfaces} <span>{selectedDevice.interfaces.length} {t.ports}</span></div>
            {selectedDevice.interfaces.map(i=><div className="interface" key={i.id}><i className={i.status}/><div><b>{rtl?(i.name_ar||i.name):i.name}</b><small>{i.id}</small></div><span className={i.status}>{i.status==="up"?t.up:t.down}</span></div>)}
          </>:<p className="empty">{t.selectDevice}</p>}
        </section>
      </div>
      <div className="secondary-grid">
        <section className="panel" id="fault-simulator"><PanelHead title={t.faultTitle} subtitle={t.faultSub} tag={t.sandbox}/>
          <div className="form-grid"><label>{t.target}<select value={selected} onChange={e=>setSelected(e.target.value)}>{devices.map(d=><option key={d.id} value={d.id}>{rtl?(d.name_ar||d.name):d.name}</option>)}</select></label>
            <label>{t.faultType}<select value={faultType} onChange={e=>setFaultType(e.target.value)}><option value="device_down">{t.unavailable}</option><option value="interface_down">{t.interfaceDown}</option><option value="packet_loss">{t.packetLoss}</option><option value="high_latency">{t.latency}</option></select></label>
            {faultType==="interface_down"&&<label>{t.interface}<select value={interfaceId} onChange={e=>setInterfaceId(e.target.value)}>{(selectedDevice?.interfaces||[]).map(i=><option key={i.id} value={i.id}>{rtl?(i.name_ar||i.name):i.name} ({i.id})</option>)}</select></label>}
            {(faultType==="packet_loss"||faultType==="high_latency")&&<label>{faultType==="packet_loss"?t.loss:t.latencyMs}<input type="number" min="0" max={faultType==="packet_loss"?"100":"60000"} value={faultValue} onChange={e=>setFaultValue(e.target.value)}/></label>}
            <button className="primary-button" disabled={busy||!selectedDevice} onClick={()=>void inject()}><Zap size={15}/>{t.inject}</button>
          </div>
          <div className="faults"><b>{t.activeFaults} <span>{faults.length}</span></b>{faults.length?faults.map(f=><div className="fault-row" key={f.id}><span>{rtl?({device_down:"توقف الجهاز",interface_down:"تعطل الواجهة",packet_loss:"فقد الحزم",high_latency:"زمن استجابة مرتفع"}[f.fault_type]||f.fault_type):f.fault_type.split("_").join(" ")}</span><small>{f.target_id}</small><button disabled={busy} onClick={()=>void run(()=>request(`${API}/faults/${f.id}/resolve`,{method:"POST"}))}>{t.restore}</button></div>):<p>{t.noFaults}</p>}</div>
        </section>
        <section className="panel"><PanelHead title={t.timeline} subtitle={t.timelineSub} tag={`${t.latest} ${events.length}`}/>
          <div className="events">{events.slice(0,7).map(ev=><div className="event" key={ev.id}><i className={ev.severity}/><div><p>{rtl?(ev.message_ar||ev.message):ev.message}</p><small>{new Date(ev.timestamp).toLocaleString(activeLang==="ar"?"ar-SA":"en-US")} · {rtl?({system:"النظام",fault:"عطل",incident:"حادثة",traffic:"حركة الشبكة",security:"الأمن",training:"التدريب"}[ev.category]||ev.category):ev.category}</small></div></div>)}{!events.length&&<p className="empty">{rtl?"لا توجد أحداث مسجلة.":"No events recorded."}</p>}</div>
        </section>
      </div>
      <section className="panel incident-panel" id="incidents"><PanelHead title={t.queue} subtitle={t.queueSub} tag={`${activeIncidents.length} ${t.active}`}/>
        {activeIncidents.length?<div className="incident-table"><div className="incident-head"><span>{t.incident}</span><span>{t.asset}</span><span>{t.severity}</span><span>{t.status}</span></div>{activeIncidents.map(i=><div className="incident-row" key={i.id}><b>{rtl?(i.title_ar||i.title):i.title}</b><span>{i.device_id}</span><Status status={i.severity} lang={activeLang}/><Status status={i.status} lang={activeLang}/></div>)}</div>:<div className="clear"><CheckCircle2 size={19}/>{t.clear}</div>}
      </section>
      <PersonalBackup lang={activeLang}/>
      <footer>NETOPS LAB <span>{t.footer}</span><button disabled={busy} onClick={()=>void run(()=>request(`${API}/lab/reset`,{method:"POST"}))}>{t.reset}</button></footer>

      </section>}
      {activeSection==="training"&&<section className="module-page">
        <div className="module-page-heading"><span className="eyebrow">{rtl?"مسار التعلّم":"LEARNING PATH"}</span><h2>{rtl?"التدريب والمهارات":"Training & Skills"}</h2><p>{rtl?"تابع تقدمك ونفّذ التدريبات العملية في مساحة مستقلة.":"Track progress and practice in a dedicated learning workspace."}</p></div>
        <SkillTree lang={activeLang}/><MissionCenter lang={activeLang}/><LinuxLab lang={activeLang}/>
      </section>}
      {activeSection==="security"&&<section className="module-page">
        <div className="module-page-heading"><span className="eyebrow">{rtl?"مركز العمليات الأمنية":"SECURITY OPERATIONS"}</span><h2>{rtl?"تحليل الأمن والاستجابة":"Security Analysis & Response"}</h2><p>{rtl?"حلّل التدفقات الافتراضية وراجع التنبيهات الأمنية.":"Analyze simulated traffic and investigate security alerts."}</p></div>
        <TrafficCenter lang={activeLang}/><DetectionCenter lang={activeLang}/>
      </section>}
      {activeSection==="integrations"&&<section className="module-page">
      <section className="integrations-section">
        <div className="section-heading"><div><span className="eyebrow">{t.integrationsEyebrow}</span><h2>{t.integrations}</h2><p>{t.integrationsText}</p></div><span className="integration-count">{t.connectors}</span></div>
        <div className="integration-grid">{integrations.map(item=><article className="integration-card" key={item.id}>
          <div className={`integration-mark ${item.id}`}><Cable size={22}/></div>
          <div className="integration-copy"><div className="integration-title"><h3>{item.name}</h3><span className="connector-state">{item.id==="containerlab"&&containerlabStatus?.connected?t.connected:t.notConnected}</span></div><p>{rtl?(item.summary_ar||item.summary):item.summary}</p>
          <div className="capabilities">{(rtl?(item.capabilities_ar||item.capabilities):item.capabilities).map(cap=><span key={cap}>{cap}</span>)}</div>
          <a href={item.docs_url} target="_blank" rel="noreferrer">{t.docs} <ExternalLink size={12}/></a>
          {item.id==="containerlab"&&<><button className="connector-button" disabled={busy} onClick={()=>void run(async()=>{const result=await request<ContainerlabStatus>(API+"/integrations/containerlab/status");setContainerlabStatus(result);})}><RefreshCw size={12}/> {t.check}</button>
          {containerlabStatus&&<div className={"connector-result "+(containerlabStatus.connected?"connected":"disconnected")}><b>{containerlabStatus.connected?t.connected:containerlabStatus.configured?(rtl?"فشل الاتصال":"Connection failed"):(rtl?"غير مهيأ":"Not configured")}</b><span>{rtl?(containerlabStatus.connected?"تم الاتصال بنجاح":containerlabStatus.configured?"تعذر الاتصال بخدمة Containerlab.":"لم يتم إعداد الاتصال بخدمة Containerlab."):containerlabStatus.message}</span>{containerlabStatus.labs.length>0&&<ul>{containerlabStatus.labs.map(lab=><li key={lab.name}>{lab.name}<small>{rtl?({running:"يعمل",exited:"متوقف"}[lab.status]||lab.status):lab.status}</small></li>)}</ul>}</div>}</>}</div>
        </article>)}</div>
        <div className="integration-note"><Shield size={16}/><span><b>{t.safe}</b> {t.safeText}</span></div>
      </section>

      </section>}
      </>}
    </main>
  </div>;
}


function PersonalBackup({lang}:{lang:"en"|"ar"}){
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState("");
  const rtl=lang==="ar";
  const labels=rtl
    ?{title:"النسخ الاحتياطي الشخصي",description:"احفظ تقدمك أو استعده من ملف JSON. الاستعادة تستبدل البيانات الحالية.",export:"تصدير نسخة احتياطية",restore:"استعادة من ملف",working:"جارٍ التنفيذ…",success:"تمت الاستعادة بنجاح.",failed:"تعذرت العملية. تحقق من الملف واتصال API.",confirm:"ستستبدل الاستعادة التقدم المحفوظ في ملف المتصفح الحالي. هل تريد المتابعة؟"}
    :{title:"Personal backup",description:"Export your progress or restore it from a JSON file. Restore replaces current saved progress.",export:"Export backup",restore:"Restore from file",working:"Working…",success:"Backup restored successfully.",failed:"The operation failed. Check the file and API connection.",confirm:"Restore will replace saved progress for this browser profile. Continue?"};
  async function exportBackup(){
    setBusy(true);setMessage("");
    try{
      const response=await fetch("/api/v1/backup");
      if(!response.ok)throw new Error("Export failed");
      const backup=await response.json() as {format:string;version:number;state:Record<string,unknown>};
      let skillProgress:string[]=[];
      try{
        const parsed=JSON.parse(window.localStorage.getItem("netops-skill-progress-v1")||"[]");
        if(Array.isArray(parsed))skillProgress=parsed.filter((id):id is string=>typeof id==="string");
      }catch{/* Keep an empty browser-local study record if local storage is malformed. */}
      const completeBackup={...backup,browser:{language:window.localStorage.getItem("netops-language-choice-v2")==="en"?"en":"ar",skill_progress:skillProgress}};
      const data=new Blob([JSON.stringify(completeBackup,null,2)],{type:"application/json"});
      const url=URL.createObjectURL(data);
      const link=document.createElement("a");link.href=url;link.download="netops-lab-backup.json";link.click();
      URL.revokeObjectURL(url);
    }catch{setMessage(labels.failed);}finally{setBusy(false);}
  }
  async function restoreBackup(event:ChangeEvent<HTMLInputElement>){
    const file=event.target.files?.[0];event.target.value="";
    if(!file)return;
    if(!window.confirm(labels.confirm))return;
    setBusy(true);setMessage("");
    try{
      if(file.size>5*1024*1024)throw new Error("File too large");
      const payload=JSON.parse(await file.text());
      if(!payload||typeof payload!=="object"||Array.isArray(payload))throw new Error("Invalid backup");
      const {browser,...serverBackup}=payload as {browser?:{language?:string;skill_progress?:unknown};[key:string]:unknown};
      if(browser!==undefined){
        if(!browser||typeof browser!=="object"||!["ar","en"].includes(browser.language||"")||!Array.isArray(browser.skill_progress)||browser.skill_progress.some(id=>typeof id!=="string"))throw new Error("Invalid browser settings");
      }
      const response=await fetch("/api/v1/backup/restore",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(serverBackup)});
      if(!response.ok)throw new Error("Restore failed");
      if(browser){
        window.localStorage.setItem("netops-language-choice-v2",browser.language!);
        window.localStorage.setItem("netops-skill-progress-v1",JSON.stringify(browser.skill_progress));
      }
      setMessage(labels.success);
      window.location.reload();
    }catch{setMessage(labels.failed);}finally{setBusy(false);}
  }
  return <section className="personal-backup" aria-label={labels.title}>
    <div><b>{labels.title}</b><p>{labels.description}</p></div>
    <div className="personal-backup-actions">
      <button type="button" disabled={busy} onClick={()=>void exportBackup()}>{busy?labels.working:labels.export}</button>
      <label className={busy?"disabled":""}>{labels.restore}<input type="file" accept="application/json,.json" disabled={busy} onChange={restoreBackup}/></label>
    </div>
    {message&&<small role="status">{message}</small>}
  </section>;
}

function NetworkMap({devices,links,selected,onSelect,lang="en"}:{devices:Device[];links:Link[];selected:string;onSelect:(id:string)=>void;lang?:"en"|"ar"}){
  const positions:Record<string,{x:number;y:number}>={"rtr-core":{x:16,y:50},"fw-edge":{x:50,y:18},"sw-dist":{x:50,y:78},"srv-app":{x:84,y:34},"srv-dns":{x:84,y:68}};
  const extraDevices=devices.filter(device=>!positions[device.id]);
  const point=(id:string)=>{
    if(positions[id])return positions[id];
    const index=extraDevices.findIndex(device=>device.id===id);
    const angle=(-Math.PI/2)+(Math.max(index,0)*Math.PI*2/Math.max(extraDevices.length,1));
    return {x:50+Math.cos(angle)*34,y:50+Math.sin(angle)*31};
  };
  return <div className="network-map" role="group" aria-label={lang==="ar"?"طوبولوجيا شبكة تفاعلية":"Interactive network topology"}>
    <svg className="network-edges" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      {links.map(link=>{const from=point(link.source),to=point(link.target);return <g key={link.id}><line x1={from.x} y1={from.y} x2={to.x} y2={to.y} className={`network-edge ${link.status}`}/><circle cx={(from.x+to.x)/2} cy={(from.y+to.y)/2} r="1.05" className={`edge-pulse ${link.status}`}/></g>;})}
    </svg>
    {devices.map(device=>{const p=point(device.id);return <button key={device.id} className={`map-node ${device.status} ${selected===device.id?"selected":""}`} style={{left:`${p.x}%`,top:`${p.y}%`}} onClick={()=>onSelect(device.id)} aria-pressed={selected===device.id} aria-label={lang==="ar"?`اختر ${device.name_ar||device.name}، الحالة ${device.status}`:`Select ${device.name}, status ${device.status}`}>
      <span className="map-node-icon"><Icon type={device.type}/></span><span className="map-node-copy"><b>{lang==="ar"?(device.name_ar||device.name):device.name}</b><small>{device.id}</small></span><i className="map-node-state"/>
    </button>;})}
    <div className="map-hint"><span><i className="dot online"/>{lang==="ar"?"يعمل":"Operational"}</span><span><i className="dot degraded"/>{lang==="ar"?"متأثر":"Degraded"}</span><span><i className="dot offline"/>{lang==="ar"?"متوقف":"Offline"}</span></div>
  </div>;
}

function PanelHead({title,subtitle,tag}:{title:string;subtitle:string;tag?:string}){return <div className="panel-head"><div><h2>{title}</h2><p>{subtitle}</p></div>{tag&&<span className="tag">{tag}</span>}</div>}
function Metric({label,value,detail,icon,tone=""}:{label:string;value:number;detail:string;icon:ReactNode;tone?:string}){return <div className="metric"><div className={`metric-symbol ${tone}`}>{icon}</div><div><small>{label}</small><strong>{value}</strong><span>{detail}</span></div></div>}
function Status({status,lang="en"}:{status:string;lang?:"en"|"ar"}){const labels:Record<string,string>=lang==="ar"?{online:"متصل",degraded:"متأثر",offline:"متوقف",info:"معلومات",warning:"تحذير",critical:"حرج",open:"مفتوح",acknowledged:"تم الإقرار",resolved:"تم الحل",up:"يعمل",down:"متوقف",new:"جديد",investigating:"قيد التحقيق",medium:"متوسط",high:"مرتفع",low:"منخفض"}:{};return <span className={`status ${status}`}>{labels[status]||status}</span>}
function Meter({label,value}:{label:string;value:number}){return <div className="meter"><div><span>{label}</span><b>{value}%</b></div><div className="track"><i style={{width:`${value}%`}}/></div></div>}

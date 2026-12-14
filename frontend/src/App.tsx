import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import SkillTree from "./SkillTree";
import MissionCenter from "./MissionCenter";
import { Activity, AlertTriangle, CheckCircle2, Cpu, Network, RefreshCw, Router, Server, Shield, Zap, Cable, ExternalLink } from "lucide-react";

type Device = { id:string; name:string; type:string; role:string; site:string; status:string; cpu_percent:number; memory_percent:number; interfaces:{id:string;name:string;status:string}[] };
type Link = { id:string; source:string; target:string; status:string; latency_ms:number; packet_loss_percent:number };
type Event = { id:string; timestamp:string; severity:string; category:string; message:string };
type Incident = { id:string; title:string; severity:string; status:string; device_id:string|null };
type Fault = { id:string; target_id:string; fault_type:string; interface_id?:string; value?:number };
type Topology = { devices:Device[]; links:Link[]; faults:Fault[] };
type Integration = { id:string; name:string; summary:string; mode:string; status:string; docs_url:string; capabilities:string[] };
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
export default function App(){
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
  const [error,setError]=useState("");
  const refresh=useCallback(async()=>{
    try{
      const [topology,ev,inc,tools]=await Promise.all([
        request<Topology>(`${API}/topology`),
        request<Event[]>(`${API}/events`),request<Incident[]>(`${API}/incidents`),request<Integration[]>(`${API}/integrations`)
      ]);
      setDevices(topology.devices);setLinks(topology.links);setFaults(topology.faults);setEvents(ev);setIncidents(inc);setIntegrations(tools);setError("");
    }catch(e){setError(e instanceof Error?e.message:"Cannot reach the API");}
  },[]);
  useEffect(()=>{void refresh();const timer=window.setInterval(()=>void refresh(),5000);return()=>window.clearInterval(timer);},[refresh]);
  const selectedDevice=devices.find(d=>d.id===selected);
  const counts=useMemo(()=>({online:devices.filter(d=>d.status==="online").length,degraded:devices.filter(d=>d.status==="degraded").length,offline:devices.filter(d=>d.status==="offline").length}),[devices]);
  const activeIncidents=incidents.filter(i=>i.status!=="resolved");
  async function run(action:()=>Promise<unknown>){setBusy(true);setError("");try{await action();await refresh();}catch(e){setError(e instanceof Error?e.message:"Action failed");}finally{setBusy(false);}}
  async function inject(){
    if(!selectedDevice)return;
    const body:Record<string,unknown>={target_id:selected,fault_type:faultType};
    if(faultType==="interface_down")body.interface_id=interfaceId;
    if(faultType==="packet_loss"||faultType==="high_latency")body.value=Number(faultValue);
    await run(()=>request(`${API}/faults`,{method:"POST",body:JSON.stringify(body)}));
  }
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Activity size={21}/></div><div><b>NETOPS LAB</b><small>NETWORK OPERATIONS</small></div></div>
      <div className="nav-label">WORKSPACE</div><div className="nav active"><Activity size={17}/>Overview</div><div className="nav"><Network size={17}/>Topology</div><div className="nav"><AlertTriangle size={17}/>Incidents <b className="nav-count">{activeIncidents.length}</b></div><div className="nav"><Zap size={17}/>Fault simulator</div>
      <div className="sidebar-foot"><span className="safe"><i/>SIMULATION MODE</span><p>All devices and faults are virtual. No real network traffic is generated.</p><small>NETOPS LAB · v0.1.0</small></div>
    </aside>
    <main className="main">
      <header className="topbar"><div><div className="eyebrow">OPERATIONS CENTER / OVERVIEW</div><h1>Network overview</h1><p>Monitor your virtual infrastructure and investigate simulated incidents.</p></div><div className="top-actions"><span className="live">● &nbsp; LIVE LAB</span><button className="icon-button" onClick={()=>void refresh()} aria-label="Refresh"><RefreshCw size={17}/></button></div></header>
      {error&&<div className="error"><AlertTriangle size={16}/>{error}</div>}
      <section className="visual-banner" aria-label="NetOps Lab simulated infrastructure"><img src="/netops-lab-hero.svg" alt="Illustration of a virtual network with routers, switches, firewall and servers" /></section>
      <section className="metrics">
        <Metric label="TOTAL DEVICES" value={devices.length} detail="In current topology" icon={<Cpu/>}/>
        <Metric label="ONLINE" value={counts.online} detail="Healthy endpoints" icon={<CheckCircle2/>} tone="green"/>
        <Metric label="DEGRADED" value={counts.degraded} detail="Partial service impact" icon={<Activity/>} tone="amber"/>
        <Metric label="OFFLINE" value={counts.offline} detail="Unavailable devices" icon={<AlertTriangle/>} tone="red"/>
      </section>
      <SkillTree />
      <MissionCenter />
      <section className="integrations-section">
        <div className="section-heading"><div><span className="eyebrow">EXTEND YOUR WORKSPACE</span><h2>Lab integrations</h2><p>Connect professional network emulators when you are ready. Integrations stay disconnected until you configure them.</p></div><span className="integration-count">03 CONNECTORS</span></div>
        <div className="integration-grid">{integrations.map(item=><article className="integration-card" key={item.id}>
          <div className={`integration-mark ${item.id}`}><Cable size={22}/></div>
          <div className="integration-copy"><div className="integration-title"><h3>{item.name}</h3><span className="connector-state">{item.id==="containerlab"&&containerlabStatus?.connected?"CONNECTED":"NOT CONNECTED"}</span></div><p>{item.summary}</p>
          <div className="capabilities">{item.capabilities.map(cap=><span key={cap}>{cap}</span>)}</div>
          <a href={item.docs_url} target="_blank" rel="noreferrer">Official documentation <ExternalLink size={12}/></a>
          {item.id==="containerlab"&&<><button className="connector-button" disabled={busy} onClick={()=>void run(async()=>{const result=await request<ContainerlabStatus>(API+"/integrations/containerlab/status");setContainerlabStatus(result);})}><RefreshCw size={12}/> Check connection</button>
          {containerlabStatus&&<div className={"connector-result "+(containerlabStatus.connected?"connected":"disconnected")}><b>{containerlabStatus.connected?"Connected":containerlabStatus.configured?"Connection failed":"Not configured"}</b><span>{containerlabStatus.message}</span>{containerlabStatus.labs.length>0&&<ul>{containerlabStatus.labs.map(lab=><li key={lab.name}>{lab.name}<small>{lab.status}</small></li>)}</ul>}</div>}</>}</div>
        </article>)}</div>
        <div className="integration-note"><Shield size={16}/><span><b>Safe by default.</b> Containerlab checks are opt-in and read-only. GNS3 and EVE-NG are documentation links only; no credentials or lab commands are stored or executed.</span></div>
      </section>
      <div className="primary-grid">
        <section className="panel"><PanelHead title="Infrastructure topology" subtitle="Interactive simulated network · Select a node to inspect it" tag={`${devices.length} NODES / ${links.length} LINKS`}/>
          <NetworkMap devices={devices} links={links} selected={selected} onSelect={setSelected}/>
          <div className="legend"><span><i className="dot online"/>Online</span><span><i className="dot degraded"/>Degraded</span><span><i className="dot offline"/>Offline</span><span><i className="legend-line"/>Link</span></div>
        </section>
        <section className="panel"><PanelHead title="Device details" subtitle="Selected asset information"/>
          {selectedDevice?<><div className="identity"><div className="device-icon"><Icon type={selectedDevice.type}/></div><div className="identity-text"><b>{selectedDevice.name}</b><small>{selectedDevice.id} · {selectedDevice.site}</small></div><Status status={selectedDevice.status}/></div><p className="role">{selectedDevice.role}</p>
            <div className="meters"><Meter label="CPU utilization" value={selectedDevice.cpu_percent}/><Meter label="Memory utilization" value={selectedDevice.memory_percent}/></div>
            <div className="interfaces-title">INTERFACES <span>{selectedDevice.interfaces.length} PORTS</span></div>
            {selectedDevice.interfaces.map(i=><div className="interface" key={i.id}><i className={i.status}/><div><b>{i.name}</b><small>{i.id}</small></div><span className={i.status}>{i.status}</span></div>)}
          </>:<p className="empty">Select a device from the topology.</p>}
        </section>
      </div>
      <div className="secondary-grid">
        <section className="panel"><PanelHead title="Fault injection" subtitle="Introduce a controlled fault into the virtual lab." tag="SANDBOX"/>
          <div className="form-grid"><label>Target device<select value={selected} onChange={e=>setSelected(e.target.value)}>{devices.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
            <label>Fault type<select value={faultType} onChange={e=>setFaultType(e.target.value)}><option value="device_down">Device unavailable</option><option value="interface_down">Interface down</option><option value="packet_loss">Packet loss</option><option value="high_latency">High latency</option></select></label>
            {faultType==="interface_down"&&<label>Interface<select value={interfaceId} onChange={e=>setInterfaceId(e.target.value)}>{(selectedDevice?.interfaces||[]).map(i=><option key={i.id} value={i.id}>{i.name} ({i.id})</option>)}</select></label>}
            {(faultType==="packet_loss"||faultType==="high_latency")&&<label>{faultType==="packet_loss"?"Loss (%)":"Latency (ms)"}<input type="number" min="0" max={faultType==="packet_loss"?"100":"60000"} value={faultValue} onChange={e=>setFaultValue(e.target.value)}/></label>}
            <button className="primary-button" disabled={busy||!selectedDevice} onClick={()=>void inject()}><Zap size={15}/>Inject simulated fault</button>
          </div>
          <div className="faults"><b>ACTIVE FAULTS <span>{faults.length}</span></b>{faults.length?faults.map(f=><div className="fault-row" key={f.id}><span>{f.fault_type.split("_").join(" ")}</span><small>{f.target_id}</small><button disabled={busy} onClick={()=>void run(()=>request(`${API}/faults/${f.id}/resolve`,{method:"POST"}))}>Restore lab</button></div>):<p>No active faults. Lab is at baseline.</p>}</div>
        </section>
        <section className="panel"><PanelHead title="Event timeline" subtitle="Latest simulator activity" tag={`LATEST ${events.length}`}/>
          <div className="events">{events.slice(0,7).map(ev=><div className="event" key={ev.id}><i className={ev.severity}/><div><p>{ev.message}</p><small>{new Date(ev.timestamp).toLocaleString()} · {ev.category}</small></div></div>)}{!events.length&&<p className="empty">No events recorded.</p>}</div>
        </section>
      </div>
      <section className="panel incident-panel"><PanelHead title="Incident queue" subtitle="Issues created by simulated faults" tag={`${activeIncidents.length} ACTIVE`}/>
        {activeIncidents.length?<div className="incident-table"><div className="incident-head"><span>INCIDENT</span><span>ASSET</span><span>SEVERITY</span><span>STATUS</span></div>{activeIncidents.map(i=><div className="incident-row" key={i.id}><b>{i.title}</b><span>{i.device_id}</span><Status status={i.severity}/><span>{i.status}</span></div>)}</div>:<div className="clear"><CheckCircle2 size={19}/>No active incidents. Your virtual network is clear.</div>}
      </section>
      <footer>NETOPS LAB <span>Built for safe, hands-on network operations learning.</span><button disabled={busy} onClick={()=>void run(()=>request(`${API}/lab/reset`,{method:"POST"}))}>Reset entire lab</button></footer>
    </main>
  </div>;
}

function NetworkMap({devices,links,selected,onSelect}:{devices:Device[];links:Link[];selected:string;onSelect:(id:string)=>void}){
  const positions:Record<string,{x:number;y:number}>={"rtr-core":{x:16,y:50},"fw-edge":{x:50,y:18},"sw-dist":{x:50,y:78},"srv-app":{x:84,y:34},"srv-dns":{x:84,y:68}};
  const point=(id:string)=>positions[id]||{x:50,y:50};
  return <div className="network-map" role="group" aria-label="Interactive network topology">
    <svg className="network-edges" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      {links.map(link=>{const from=point(link.source),to=point(link.target);return <g key={link.id}><line x1={from.x} y1={from.y} x2={to.x} y2={to.y} className={`network-edge ${link.status}`}/><circle cx={(from.x+to.x)/2} cy={(from.y+to.y)/2} r="1.05" className={`edge-pulse ${link.status}`}/></g>;})}
    </svg>
    {devices.map(device=>{const p=point(device.id);return <button key={device.id} className={`map-node ${device.status} ${selected===device.id?"selected":""}`} style={{left:`${p.x}%`,top:`${p.y}%`}} onClick={()=>onSelect(device.id)} aria-pressed={selected===device.id} aria-label={`Select ${device.name}, status ${device.status}`}>
      <span className="map-node-icon"><Icon type={device.type}/></span><span className="map-node-copy"><b>{device.name}</b><small>{device.id}</small></span><i className="map-node-state"/>
    </button>;})}
    <div className="map-hint"><span><i className="dot online"/>Operational</span><span><i className="dot degraded"/>Degraded</span><span><i className="dot offline"/>Offline</span></div>
  </div>;
}

function PanelHead({title,subtitle,tag}:{title:string;subtitle:string;tag?:string}){return <div className="panel-head"><div><h2>{title}</h2><p>{subtitle}</p></div>{tag&&<span className="tag">{tag}</span>}</div>}
function Metric({label,value,detail,icon,tone=""}:{label:string;value:number;detail:string;icon:ReactNode;tone?:string}){return <div className="metric"><div className={`metric-symbol ${tone}`}>{icon}</div><div><small>{label}</small><strong>{value}</strong><span>{detail}</span></div></div>}
function Status({status}:{status:string}){return <span className={`status ${status}`}>{status}</span>}
function Meter({label,value}:{label:string;value:number}){return <div className="meter"><div><span>{label}</span><b>{value}%</b></div><div className="track"><i style={{width:`${value}%`}}/></div></div>}

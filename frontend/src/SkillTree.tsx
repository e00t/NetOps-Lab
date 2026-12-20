import { useEffect, useState } from "react";
import { BookOpen, Check, ChevronRight, LockKeyhole, Shield, Swords, Network, RotateCcw, Star, Target } from "lucide-react";

type Lang = "en" | "ar";
type ProgressPayload = { completed_missions: string[]; verified_skills: string[]; mission_xp: number; linux_lab_xp: number; total_xp: number; assessments_passed: number; progress_scope: "persistent_browser_profile" };
type Skill = { id:string; branch:string; level:number; en:string; ar:string; descEn:string; descAr:string; xp:number; prereq:string[]; };
const skills:Skill[] = [
 {id:"net-basics",branch:"network",level:1,en:"Network Foundations",ar:"أساسيات الشبكات",descEn:"Review IP addressing and DHCP behavior through a guided virtual network outage scenario.",descAr:"راجع عنونة IP وسلوك DHCP من خلال سيناريو إرشادي افتراضي لانقطاع الشبكة.",xp:100,prereq:[]},
 {id:"net-ops",branch:"network",level:2,en:"Network Operations",ar:"تشغيل الشبكات",descEn:"Investigate a simulated DHCP service issue using supplied topology and diagnostic evidence.",descAr:"حقق في مشكلة افتراضية بخدمة DHCP باستخدام مخطط الشبكة وأدلة التشخيص المقدمة.",xp:150,prereq:["net-basics"]},
 {id:"net-packet",branch:"network",level:3,en:"Network Flow Analysis",ar:"تحليل تدفقات الشبكة",descEn:"Analyze synthetic flow records, compare latency and packet loss, and identify affected protocols and services.",descAr:"حلل سجلات تدفق اصطناعية، وقارن زمن الاستجابة وفقد الحزم، وحدد البروتوكولات والخدمات المتأثرة.",xp:200,prereq:["net-ops"]},
 {id:"net-defense",branch:"network",level:4,en:"SSH Hardening",ar:"تحصين SSH",descEn:"Review and verify SSH hardening settings in the Linux lab, including root login and password authentication.",descAr:"راجع إعدادات تحصين SSH وتحقق منها في مختبر Linux، بما يشمل دخول root والمصادقة بكلمة المرور.",xp:250,prereq:["net-packet"]},
 {id:"red-method",branch:"red",level:1,en:"Assessment Methodology",ar:"منهجية التقييم الأمني",descEn:"Define written scope, authorization, rules of engagement, and evidence handling.",descAr:"تحديد النطاق والتفويض وقواعد الاشتباك وآلية التعامل مع الأدلة.",xp:100,prereq:[]},
 {id:"red-discovery",branch:"red",level:2,en:"Authorized Asset Review",ar:"مراجعة الأصول المصرح بها",descEn:"Identify authorized lab assets and approved services from supplied scope and inventory records; no live scanning is performed.",descAr:"حدد أصول المختبر والخدمات المصرح بها من سجلات النطاق والجرد المقدمة؛ لا يُنفذ أي فحص مباشر.",xp:150,prereq:["red-method"]},
 {id:"red-validation",branch:"red",level:3,en:"Evidence-Based Finding Validation",ar:"التحقق من النتائج بالاستناد إلى الأدلة",descEn:"Assess whether a reported weakness is supported by supplied evidence; no exploitation is performed.",descAr:"قيّم مدى دعم الأدلة المقدمة لنتيجة أمنية مُبلغ عنها؛ لا يُنفذ أي استغلال.",xp:200,prereq:["red-discovery"]},
 {id:"red-report",branch:"red",level:4,en:"Technical Reporting",ar:"التقرير الفني",descEn:"Document reproducible evidence, impact, severity, and actionable remediation.",descAr:"توثيق أدلة قابلة لإعادة التحقق والأثر والخطورة والمعالجة المقترحة.",xp:250,prereq:["red-validation"]},
 {id:"blue-logs",branch:"blue",level:1,en:"Log Fundamentals",ar:"أساسيات السجلات",descEn:"Understand Linux, Windows, authentication, and service logs with timestamps.",descAr:"فهم سجلات Linux وWindows والمصادقة والخدمات والطوابع الزمنية.",xp:100,prereq:[]},
 {id:"blue-detect",branch:"blue",level:2,en:"Detection & Triage",ar:"الكشف وفرز التنبيهات",descEn:"Triage alerts, establish context, distinguish false positives, and prioritize risk.",descAr:"فرز التنبيهات وبناء سياقها وتمييز الإنذارات الكاذبة وترتيب المخاطر.",xp:150,prereq:["blue-logs"]},
 {id:"blue-investigate",branch:"blue",level:3,en:"Incident Investigation",ar:"التحقيق في الحوادث",descEn:"Build a timeline, identify affected assets, preserve evidence, and scope impact.",descAr:"بناء خط زمني وتحديد الأصول المتأثرة وحفظ الأدلة وتحديد نطاق الأثر.",xp:200,prereq:["blue-detect"]},
 {id:"blue-contain",branch:"blue",level:4,en:"Containment Planning",ar:"تخطيط الاحتواء",descEn:"Choose a narrow, reversible containment plan while preserving forensic evidence; no endpoint is isolated automatically.",descAr:"اختر خطة احتواء محدودة وقابلة للتراجع مع حفظ الأدلة الجنائية؛ لا يتم عزل أي جهاز تلقائيًا.",xp:250,prereq:["blue-investigate"]},
 {id:"rec-backup",branch:"recovery",level:1,en:"Backup Principles",ar:"مبادئ النسخ الاحتياطي",descEn:"Understand backup types, retention, recovery points, and restore testing.",descAr:"فهم أنواع النسخ الاحتياطية والاحتفاظ ونقاط الاستعادة واختبار الاسترجاع.",xp:100,prereq:[]},
 {id:"rec-integrity",branch:"recovery",level:2,en:"Integrity Verification",ar:"التحقق من سلامة البيانات",descEn:"Validate backup integrity and compare restored data with trusted baselines.",descAr:"التحقق من سلامة النسخ ومقارنة البيانات المستعادة بخط أساس موثوق.",xp:150,prereq:["rec-backup"]},
 {id:"rec-restore",branch:"recovery",level:3,en:"Restore Readiness",ar:"جاهزية الاستعادة",descEn:"Select a trusted recovery point and plan a staged restore in an isolated environment; no production restore is executed.",descAr:"حدد نقطة استعادة موثوقة وخطط لاستعادة مرحلية في بيئة معزولة؛ لا تُنفذ استعادة على الإنتاج.",xp:200,prereq:["rec-integrity"]},
 {id:"rec-drill",branch:"recovery",level:4,en:"Disaster Recovery Planning",ar:"تخطيط التعافي من الكوارث",descEn:"Interpret RTO and RPO, map service dependencies, and select a controlled failover sequence; no live failover is performed.",descAr:"فسّر هدفي RTO وRPO، وحدد اعتماديات الخدمة، واختر تسلسل تحويل مضبوطًا؛ لا يُنفذ تحويل مباشر.",xp:250,prereq:["rec-restore"]}
];
const branchInfo = {
 network:{en:"Network Operations",ar:"تشغيل الشبكات",icon:Network,color:"cyan",descEn:"Build the infrastructure foundation.",descAr:"ابنِ أساسًا قويًا للبنية التحتية."},
 red:{en:"Red Team",ar:"الفريق الهجومي",icon:Swords,color:"red",descEn:"Assess security within authorized lab scope.",descAr:"اختبر الأمن ضمن نطاق المختبر المصرح به."},
 blue:{en:"Blue Team / SOC",ar:"الفريق الدفاعي ومركز العمليات",icon:Shield,color:"blue",descEn:"Detect, investigate, and contain incidents.",descAr:"اكتشف الحوادث وحقق فيها واحتوِها."},
 recovery:{en:"Recovery & Resilience",ar:"الاستعادة والمرونة",icon:RotateCcw,color:"green",descEn:"Restore trusted services and validate resilience.",descAr:"استعد الخدمات الموثوقة وتحقق من المرونة."}
};
const copy = {
 en:{title:"Skill progression",sub:"A structured learning path inspired by professional cyber operations roles.",xp:"TOTAL XP",studied:"SELF-STUDIED",verified:"ASSESSMENT VERIFIED",available:"AVAILABLE",locked:"LOCKED",study:"Mark as studied",undo:"Undo",completed:"Studied",verifiedNote:"Verified by a passed practical assessment.",syncNote:"Assessment verification is temporarily unavailable; local study progress is still shown.",select:"Select a skill to inspect its objectives.",disclaimer:"Assessment-verified skills are marked separately. Manual study marks are self-reported and are not proof of competency or certification. Assessment progress is stored in this browser's anonymous SQLite profile and survives API restarts. Clearing this browser's cookies loses access to that profile.",reset:"Reset study marks",path:"LEARNING PATH",level:"LEVEL"},
 ar:{title:"شجرة المهارات",sub:"مسارات تعلم منظمة مستوحاة من أدوار العمليات السيبرانية المهنية.",xp:"إجمالي نقاط الخبرة",studied:"دراسة ذاتية",verified:"مهارات اجتازت التقييم",available:"متاحة",locked:"مقفلة",study:"تحديد كمكتملة الدراسة",undo:"تراجع",completed:"تمت الدراسة",verifiedNote:"تم التحقق منها عبر اجتياز تقييم عملي.",syncNote:"تعذر جلب حالة التقييمات مؤقتًا؛ ما زال تقدم الدراسة المحلي ظاهرًا.",select:"اختر مهارة لعرض أهدافها.",disclaimer:"تظهر المهارات المجتازة في التقييمات بشكل منفصل. علامات الدراسة اليدوية ذاتية ولا تثبت الكفاءة أو تمنح شهادة. يُحفظ تقدم التقييمات في ملف SQLite المجهول المرتبط بهذا المتصفح ويستمر بعد إعادة تشغيل الخادم. حذف ملفات تعريف الارتباط يفقد الوصول إلى هذا الملف.",reset:"إعادة ضبط علامات الدراسة",path:"مسار التعلم",level:"المستوى"}
};
export default function SkillTree({lang:appLang}:{lang?:Lang}={}){
 const [localLang,setLocalLang]=useState<Lang>("en");
 const lang=appLang??localLang;
 const [studied,setStudied]=useState<string[]>([]);
 const [verified,setVerified]=useState<string[]>([]);
 const [missionXp,setMissionXp]=useState(0);
 const [progressUnavailable,setProgressUnavailable]=useState(false);
 const [selected,setSelected]=useState("net-basics");
 const t=copy[lang]; const rtl=lang==="ar";
 useEffect(()=>{try{const raw=localStorage.getItem("netops-skill-progress-v1");if(raw){const parsed=JSON.parse(raw);if(Array.isArray(parsed))setStudied(parsed.filter((id):id is string=>typeof id==="string"&&skills.some(s=>s.id===id)));}}catch{/* Ignore invalid local progress. */}},[]);
 useEffect(()=>{try{localStorage.setItem("netops-skill-progress-v1",JSON.stringify(studied));}catch{/* Progress remains available in memory. */}},[studied]);
 useEffect(()=>{
  let active=true;
  const refreshProgress=()=>{
   fetch("/api/v1/progress").then(response=>{if(!response.ok)throw new Error("progress");return response.json() as Promise<ProgressPayload>;})
    .then(data=>{if(!active)return;setVerified(data.verified_skills.filter(id=>skills.some(skill=>skill.id===id)));setMissionXp(data.total_xp);setProgressUnavailable(false);})
    .catch(()=>{if(active)setProgressUnavailable(true);});
  };
  refreshProgress();
  window.addEventListener("netops-progress-updated",refreshProgress);
  return ()=>{active=false;window.removeEventListener("netops-progress-updated",refreshProgress);};
 },[]);
 const completed=new Set([...studied,...verified]);
 const selectedSkill=skills.find(s=>s.id===selected)??skills[0];
 const unlocked=(s:Skill)=>s.prereq.every(id=>completed.has(id));
 const xp=skills.filter(s=>studied.includes(s.id)).reduce((n,s)=>n+s.xp,0)+missionXp;
 const toggle=(id:string)=>{if(verified.includes(id))return;setStudied(old=>old.includes(id)?old.filter(x=>x!==id):[...old,id]);};
 const branchKeys=["network","red","blue","recovery"] as const;
 const pct=Math.round(completed.size/skills.length*100);
 return <section className="skill-section" dir={rtl?"rtl":"ltr"}>
  <div className="skill-heading"><div><span className="eyebrow">{t.path}</span><h2>{t.title}</h2><p>{t.sub}</p></div>{appLang===undefined&&<div className="skill-language"><button className={lang==="en"?"chosen":""} onClick={()=>setLocalLang("en")}>EN</button><button className={lang==="ar"?"chosen":""} onClick={()=>setLocalLang("ar")}>عربي</button></div>}</div>
  <div className="skill-summary">
   <div className="skill-xp"><Star size={17}/><div><small>{t.xp}</small><b>{xp.toLocaleString(lang==="ar"?"ar":"en")} XP</b></div></div>
   <div className="skill-stat"><small>{t.studied}</small><b>{studied.length}/{skills.length}</b></div>
   <div className="skill-stat"><small>{t.verified}</small><b>{verified.length}/{skills.length}</b></div>
   <div className="skill-stat"><small>{t.available}</small><b>{skills.filter(s=>unlocked(s)&&!completed.has(s.id)).length}</b></div>
   <div className="skill-stat"><small>{t.locked}</small><b>{skills.filter(s=>!unlocked(s)).length}</b></div>
   <div className="skill-progress"><div><span>{pct}%</span><span>{t.level} 01</span></div><i><b style={{width:pct+"%"}}/></i></div>
  </div>
  <div className="skill-layout">
   <div className="skill-branches">{branchKeys.map(key=>{const info=branchInfo[key];const BranchIcon=info.icon;const list=skills.filter(s=>s.branch===key);return <article className={"skill-branch "+info.color} key={key}>
    <header><span className="branch-icon"><BranchIcon size={18}/></span><div><h3>{rtl?info.ar:info.en}</h3><p>{rtl?info.descAr:info.descEn}</p></div><small>{list.filter(s=>completed.has(s.id)).length}/{list.length}</small></header>
    <div className="skill-nodes">{list.map((s,i)=>{const open=unlocked(s);const done=completed.has(s.id);return <div className="skill-node-wrap" key={s.id}>
      {i>0&&<div className={"skill-connector "+(done||open?"active":"")}/>}
      <button className={"skill-node "+(done?"done":open?"open":"locked")+(selected===s.id?" selected":"")} onClick={()=>setSelected(s.id)} aria-pressed={selected===s.id} aria-label={rtl?s.ar:s.en}>
       <span className="node-level">{s.level}</span><span className="node-title">{rtl?s.ar:s.en}</span><span className="node-state">{done?<Check size={14}/>:open?<ChevronRight size={14}/>:<LockKeyhole size={13}/>}</span>
      </button>
     </div>})}</div>
   </article>})}</div>
   <aside className="skill-detail">
    <div className="detail-kicker"><Target size={15}/>{t.level} {selectedSkill.level}</div>
    <h3>{rtl?selectedSkill.ar:selectedSkill.en}</h3>
    <p>{rtl?selectedSkill.descAr:selectedSkill.descEn}</p>
    <div className="detail-xp"><Star size={15}/>{selectedSkill.xp} XP</div>
    <div className="detail-prereq"><b>{rtl?"المتطلبات السابقة":"Prerequisites"}</b>{selectedSkill.prereq.length?selectedSkill.prereq.map(id=>{const p=skills.find(s=>s.id===id)!;return <span key={id} className={completed.has(id)?"met":""}>{completed.has(id)?"✓ ":""}{rtl?p.ar:p.en}</span>}):<span>{rtl?"لا توجد متطلبات سابقة":"No prerequisites"}</span>}</div>
    {verified.includes(selectedSkill.id)?<div className="skill-verified-note"><Check size={14}/>{t.verifiedNote}</div>:unlocked(selectedSkill)?<button className={"skill-action "+(studied.includes(selectedSkill.id)?"secondary":"")} onClick={()=>toggle(selectedSkill.id)}>{studied.includes(selectedSkill.id)?t.undo:t.study}</button>:<div className="skill-locked-note"><LockKeyhole size={14}/>{rtl?"أكمل المتطلبات السابقة لفتح هذه المهارة.":"Complete the prerequisites to unlock this skill."}</div>}
    {progressUnavailable&&<small className="skill-note">{t.syncNote}</small>}
   <small className="skill-note"><BookOpen size={13}/>{t.disclaimer}</small>
   </aside>
  </div>
  <div className="skill-footer"><span>{t.disclaimer}</span><button onClick={()=>{if(window.confirm(rtl?"هل تريد حذف تقدم الدراسة؟":"Reset all study progress?"))setStudied([])}}>{t.reset}</button></div>
 </section>;
}

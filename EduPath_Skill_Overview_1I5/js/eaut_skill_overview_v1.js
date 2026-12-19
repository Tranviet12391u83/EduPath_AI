/* EDUPATH 1I5: Skill Overview - read-only, roadmap-backed */
(() => {
 "use strict";
 const ID="epSkillOverview";
 const majors={IT:"Công nghệ thông tin",THERMAL:"Công nghệ kỹ thuật nhiệt"};
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=String(text);return e};
 const pct=(done,total)=>total?Math.round(done/total*100):0;
 function getData(){
   const major=window.EduPathStudentProfile?.getMajor?.();
   if(!Object.hasOwn(majors,major))return {state:"Hãy chọn ngành học để xem tổng quan kỹ năng."};
   const record=window.EduPathRoadmapStore?.load?.(major);
   if(!record?.planId||!Array.isArray(record.roadmap?.weeks))return {state:"Chưa có lộ trình đã lưu cho ngành "+majors[major]+"."};
   const progress=window.EduPathProgress?.load?.(record.planId);
   if(!progress||typeof progress!=="object")return {state:"Chưa thể đọc dữ liệu tiến độ."};
   const groups=new Map();
   for(const w of record.roadmap.weeks){
     const week=Number(w?.week??w?.week_number);
     if(!Number.isInteger(week)||!Array.isArray(w?.activities))continue;
     for(let i=0;i<w.activities.length;i++){
       const a=w.activities[i];
       // Only explicit roadmap skill labels qualify as skill data.
       const raw=a?.skill??a?.skill_name??a?.skillName??a?.category??a?.competency;
       const label=typeof raw==="string"?raw.trim():"";
       const name=label||"Chưa phân loại kỹ năng";
       if(!groups.has(name))groups.set(name,{name,total:0,done:0,unclassified:!label});
       const g=groups.get(name);g.total++;
       if(progress[`W${week}_A${i+1}`]===true)g.done++;
     }
   }
   return {major,groups:[...groups.values()].sort((a,b)=>b.total-a.total||a.name.localeCompare(b.name,"vi"))};
 }
 function render(){
   const parent=document.getElementById("personalDashboardSection");
   if(!parent)return;
   let root=document.getElementById(ID);
   if(!root){root=make("section","ep-skill-overview");root.id=ID;root.setAttribute("aria-labelledby","epSkillTitle");
     const analytics=document.getElementById("epLearningAnalytics");
     if(analytics&&parent.contains(analytics))analytics.insertAdjacentElement("afterend",root);
     else parent.append(root);
   }
   const data=getData();
   const header=make("div","ep-skill-header");
   const heading=make("div");heading.append(make("p","ep-skill-kicker","EDUPATH AI · CHỨC NĂNG 05"),make("h2",null,"Tổng quan kỹ năng"));
   header.append(heading);
   const content=make("div","ep-skill-content");
   if(data.state)content.append(make("p","ep-skill-empty",data.state));
   else if(!data.groups.length)content.append(make("p","ep-skill-empty","Lộ trình chưa có nhiệm vụ để tổng hợp."));
   else{
     const classified=data.groups.filter(g=>!g.unclassified);
     const total=data.groups.reduce((s,g)=>s+g.total,0);
     const done=data.groups.reduce((s,g)=>s+g.done,0);
     const intro=make("p","ep-skill-note",`${majors[data.major]} · ${done}/${total} nhiệm vụ hoàn thành. Tỷ lệ dưới đây phản ánh nhiệm vụ đã làm, không phải đánh giá năng lực thực tế.`);
     content.append(intro);
     if(!classified.length)content.append(make("p","ep-skill-empty","Lộ trình hiện chưa gắn nhãn kỹ năng cho từng nhiệm vụ. Các nhiệm vụ được tổng hợp vào nhóm “Chưa phân loại kỹ năng”; hệ thống không tự suy đoán kỹ năng."));
     const grid=make("div","ep-skill-grid");
     for(const g of data.groups){
       const card=make("article","ep-skill-card");
       const top=make("div","ep-skill-card-top");
       top.append(make("h3",null,g.name),make("strong",null,pct(g.done,g.total)+"%"));
       const track=make("div","ep-skill-track");
       const fill=make("div","ep-skill-fill");fill.style.width=pct(g.done,g.total)+"%";
       track.append(fill);track.setAttribute("role","progressbar");track.setAttribute("aria-label",g.name);track.setAttribute("aria-valuenow",String(pct(g.done,g.total)));track.setAttribute("aria-valuemin","0");track.setAttribute("aria-valuemax","100");
       card.append(top,track,make("p","ep-skill-count",`${g.done}/${g.total} nhiệm vụ hoàn thành`));
       grid.append(card);
     }
     content.append(grid);
   }
   root.replaceChildren(header,content);
 }
 let scheduled=false;
 function schedule(){if(scheduled)return;scheduled=true;requestAnimationFrame(()=>{scheduled=false;render()})}
 function init(){
   render();
   ["edupath:progress-updated","edupath:roadmap-updated","edupath:profile-updated","edupath:dashboard-updated","storage","hashchange"].forEach(name=>window.addEventListener(name,schedule));
   // Existing modules may mutate the dashboard without emitting an event.
   const dashboard=document.getElementById("personalDashboardSection");
   if(dashboard){let previous="";const obs=new MutationObserver(()=>{
     const current=[document.getElementById("dashboardCompletedTasks")?.textContent,document.getElementById("dashboardMajorBadge")?.textContent].join("|");
     if(current!==previous){previous=current;schedule()}
   });obs.observe(dashboard,{subtree:true,characterData:true,childList:true});}
   window.EduPathSkillOverview=Object.freeze({refresh:schedule,getData});
 }
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
})();

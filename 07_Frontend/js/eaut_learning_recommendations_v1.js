/* EduPath 1I7 — recommendations grounded in saved roadmap */
(()=>{"use strict";
const id="epLearningRecommendations";
const el=(t,c,v)=>{const n=document.createElement(t);if(c)n.className=c;if(v!==undefined)n.textContent=String(v);return n;};
function getData(){
 const gap=window.EduPathSkillGap?.getData?.();
 if(!gap)return {message:"Chức năng 06 chưa sẵn sàng."};
 if(gap.message)return {message:gap.message};
 const major=window.EduPathSkillOverview?.getData?.()?.major;
 const record=major&&window.EduPathRoadmapStore?.load?.(major);
 const weeks=record?.roadmap?.weeks;
 if(!Array.isArray(weeks))return {message:"Không tìm thấy lộ trình học tập đã lưu."};
 const progress=window.EduPathProgress?.load?.(record.planId);
 if(!progress||typeof progress!=="object")return {message:"Chưa đọc được tiến độ học tập."};
 const tasks=[];
 for(const w of weeks){
  const week=Number(w?.week??w?.week_number);
  if(!Number.isInteger(week)||!Array.isArray(w?.activities))continue;
  w.activities.forEach((a,i)=>{
   if(!a||typeof a!=="object"||progress[`W${week}_A${i+1}`]===true)return;
   const title=[a.title,a.name,a.activity,a.task,a.description].find(v=>typeof v==="string"&&v.trim());
   const skill=[a.skill,a.skill_name,a.skillName,a.category,a.competency].find(v=>typeof v==="string"&&v.trim());
   tasks.push({week,index:i+1,title:title?.trim()||`Nhiệm vụ ${i+1} (tuần ${week})`,skill:skill?.trim()||"Chưa phân loại kỹ năng"});
  });
 }
 const priority=new Map((gap.groups||[]).map(g=>[g.name,g.remaining]));
 tasks.sort((a,b)=>(priority.get(b.skill)||0)-(priority.get(a.skill)||0)||a.week-b.week||a.index-b.index);
 return {tasks:tasks.slice(0,5),remaining:tasks.length};
}
function render(){
 const host=document.getElementById("epSkillGap");
 if(!host)return;
 let root=document.getElementById(id);
 if(!root){root=el("section","ep-rec");root.id=id;root.setAttribute("aria-labelledby","epRecTitle");host.insertAdjacentElement("afterend",root);}
 const kicker=el("p","ep-rec-kicker","EDUPATH AI · CHỨC NĂNG 07");
 const h=el("h2",null,"Gợi ý học tập tiếp theo");h.id="epRecTitle";
 const note=el("p","ep-rec-note","Đề xuất dựa trên nhiệm vụ còn lại trong lộ trình và số lượng nhiệm vụ chưa hoàn thành theo nhóm. Không phải đánh giá năng lực hay đề xuất do AI suy luận.");
 root.replaceChildren(kicker,h,note);
 const d=getData();
 if(d.message){root.append(el("p","ep-rec-empty",d.message));return;}
 if(!d.remaining){root.append(el("p","ep-rec-empty","Bạn đã hoàn thành các nhiệm vụ hiện có trong lộ trình."));return;}
 root.append(el("p","ep-rec-summary",`Có ${d.remaining} nhiệm vụ chưa hoàn thành. Dưới đây là tối đa 5 nhiệm vụ được ưu tiên.`));
 const list=el("ol","ep-rec-list");
 for(const t of d.tasks){
  const item=el("li","ep-rec-item");
  item.append(el("strong",null,t.title),el("p",null,`Tuần ${t.week} · ${t.skill}`));
  list.append(item);
 }
 root.append(list);
}
let pending=false;
function refresh(){if(pending)return;pending=true;requestAnimationFrame(()=>{pending=false;render()})}
function init(){
 render();
 for(const event of ["edupath:progress-updated","edupath:roadmap-updated","edupath:profile-updated","edupath:dashboard-updated","storage","hashchange"])window.addEventListener(event,refresh);
 const gap=document.getElementById("epSkillGap");
 if(gap)new MutationObserver(refresh).observe(gap,{childList:true,subtree:true,characterData:true});
 window.EduPathLearningRecommendations=Object.freeze({refresh,getData});
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
})();

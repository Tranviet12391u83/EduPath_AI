/* EDUPATH 1I6 — roadmap task gap, not a competency assessment */
(() => {
"use strict";
const ID="epSkillGap";
const make=(tag,cls,txt)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(txt!==undefined)el.textContent=String(txt);return el;};
function getData(){
 const source=window.EduPathSkillOverview?.getData?.();
 if(!source)return {message:"Chức năng 05 chưa sẵn sàng."};
 if(source.state)return {message:source.state};
 if(!Array.isArray(source.groups))return {message:"Không đọc được nhóm kỹ năng."};
 const groups=source.groups.filter(g=>g&&Number.isFinite(g.total)&&g.total>0&&Number.isFinite(g.done)).map(g=>({
   name:String(g.name||"Chưa phân loại kỹ năng"),total:g.total,done:Math.max(0,Math.min(g.done,g.total)),
   remaining:Math.max(0,g.total-g.done),unclassified:!!g.unclassified
 }));
 groups.sort((a,b)=>b.remaining-a.remaining||a.name.localeCompare(b.name,"vi"));
 return {groups};
}
function render(){
 const host=document.getElementById("epSkillOverview");
 if(!host)return;
 let section=document.getElementById(ID);
 if(!section){section=make("section","ep-gap");section.id=ID;section.setAttribute("aria-labelledby","epGapTitle");host.insertAdjacentElement("afterend",section);}
 const title=make("h2",null,"Khoảng cách học tập theo lộ trình");title.id="epGapTitle";
 const eyebrow=make("p","ep-gap-eyebrow","EDUPATH AI · CHỨC NĂNG 06");
 const note=make("p","ep-gap-note","Ưu tiên dựa trên số nhiệm vụ chưa hoàn thành trong lộ trình; không phải đánh giá năng lực hoặc mức độ thành thạo thực tế.");
 section.replaceChildren(eyebrow,title,note);
 const data=getData();
 if(data.message){section.append(make("p","ep-gap-empty",data.message));return;}
 if(!data.groups.length){section.append(make("p","ep-gap-empty","Chưa có nhóm nhiệm vụ để phân tích."));return;}
 const outstanding=data.groups.filter(g=>g.remaining>0);
 if(!outstanding.length){section.append(make("p","ep-gap-empty","Tất cả nhiệm vụ trong lộ trình hiện đã được đánh dấu hoàn thành."));return;}
 const total=outstanding.reduce((n,g)=>n+g.remaining,0);
 section.append(make("p","ep-gap-summary",`Còn ${total} nhiệm vụ chưa hoàn thành trong ${outstanding.length} nhóm. Nhóm có nhiều nhiệm vụ còn lại được liệt kê trước.`));
 const list=make("div","ep-gap-list");
 for(const g of outstanding){
  const card=make("article","ep-gap-item");
  const row=make("div","ep-gap-row");
  row.append(make("h3",null,g.name),make("strong",null,`${g.remaining} nhiệm vụ còn lại`));
  card.append(row,make("p",null,`${g.done}/${g.total} nhiệm vụ đã hoàn thành`));
  if(g.unclassified)card.append(make("p","ep-gap-hint","Nhóm chưa có nhãn kỹ năng: cần bổ sung phân loại trong dữ liệu lộ trình để phân tích chính xác hơn."));
  list.append(card);
 }
 section.append(list);
}
let queued=false;
function schedule(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;render()})}
function init(){
 render();
 for(const evt of ["edupath:progress-updated","edupath:roadmap-updated","edupath:profile-updated","edupath:dashboard-updated","hashchange","storage"])window.addEventListener(evt,schedule);
 const skill=document.getElementById("epSkillOverview");
 if(skill){const observer=new MutationObserver(schedule);observer.observe(skill,{childList:true,subtree:true,characterData:true});}
 window.EduPathSkillGap=Object.freeze({refresh:schedule,getData});
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
})();

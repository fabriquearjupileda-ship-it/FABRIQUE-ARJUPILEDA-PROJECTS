import {CODES,MONTHS} from "./config.js";
import {dateKey} from "./model.js";
let selected=null;
export function getSelected(){return selected;}
export function renderCalendar(data,container,onSelect){
  container.innerHTML="";
  for(let m=0;m<12;m++){
    const box=document.createElement("article");box.className="month";
    const title=document.createElement("h3");title.textContent=MONTHS[m];box.append(title);
    const grid=document.createElement("div");grid.className="days";
    ["L","M","M","J","V","S","D"].forEach(x=>{const el=document.createElement("div");el.className="weekday";el.textContent=x;grid.append(el);});
    const first=new Date(data.year,m,1).getDay(),offset=(first+6)%7,total=new Date(data.year,m+1,0).getDate();
    for(let i=0;i<offset;i++){const e=document.createElement("div");e.className="day empty";grid.append(e);}
    for(let d=1;d<=total;d++){
      const key=dateKey(data.year,m,d),code=data.days[key]||"",el=document.createElement("button");
      el.type="button";el.className="day";el.textContent=d;el.dataset.date=key;
      if(code&&CODES[code])el.classList.add(CODES[code].className);
      if(selected===key)el.classList.add("selected");
      const now=new Date();if(now.getFullYear()===data.year&&now.getMonth()===m&&now.getDate()===d)el.classList.add("today");
      el.title=`${key}${code?" – "+code:""}`;
      el.addEventListener("click",()=>{selected=key;onSelect(key,code,data.comments[key]||"");renderCalendar(data,container,onSelect);});
      grid.append(el);
    }
    box.append(grid);container.append(box);
  }
}
export function renderLegend(container){
  container.innerHTML="";
  Object.entries(CODES).forEach(([code,item])=>{const e=document.createElement("span");e.className="legend-item";e.innerHTML=`<i class="swatch" style="background:${item.color}"></i>${code}`;container.append(e);});
}

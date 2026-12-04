import {createState,createYear,getActiveYear,setDay} from "./model.js";
import {renderCalendar,renderLegend,getSelected} from "./calendar.js";
import {renderRights} from "./rights.js";
import {importWorkbook,exportWorkbook} from "./import-export.js";
import {exportIcs} from "./ics.js";
import {loadFrenchHolidays,applyHolidays} from "./holidays.js";
import {CODES} from "./config.js";

let state=createState(2026),data=getActiveYear(state);
const $=id=>document.getElementById(id);
function status(msg){$("status").textContent=msg;}
function activateYear(year){
  year=Number(year);
  if(!Number.isInteger(year)||year<2025||year>2100)return false;
  if(!state.years[year])state.years[year]=createYear(year);
  state.activeYear=year;data=getActiveYear(state);return true;
}
function refresh(){
  data=getActiveYear(state);
  $("yearSelect").value=data.year;
  $("overviewYear").textContent=data.year;
  renderCalendar(data,$("calendar"),selectDay);
  renderLegend($("legend"));
  renderRights(data,$("rightsTable"),(code,value)=>{
    if(value===null){data.rights[code]=0;data.rightsDefined[code]=false;}
    else if(Number.isFinite(value)&&value>=0){data.rights[code]=value;data.rightsDefined[code]=true;}
    refresh();status(`Droits ${code} mis à jour pour ${data.year}.`);
  });
  renderCodeSettings();
}
function selectDay(key,code,comment){
  $("selectedDate").textContent=new Date(`${key}T12:00:00`).toLocaleDateString("fr-FR",{weekday:"long",year:"numeric",month:"long",day:"numeric"});
  $("dayCode").value=code||"";$("dayComment").value=comment||"";
}
function renderCodeSettings(){
  const root=$("codeSettings");root.innerHTML="";
  Object.entries(CODES).forEach(([code,item])=>{
    const p=document.createElement("p");
    p.innerHTML=`<span class="swatch" style="display:inline-block;vertical-align:middle;background:${item.color}"></span> <strong>${code}</strong> – ${item.label}`;
    root.append(p);
  });
}
$("applyDay").addEventListener("click",()=>{
  const key=getSelected();if(!key){status("Sélectionne d'abord une journée.");return;}
  const comment=$("dayComment").value;setDay(data,key,$("dayCode").value,comment);refresh();selectDay(key,data.days[key]||"",comment);status(`${key} mis à jour.`);
});
$("clearDay").addEventListener("click",()=>{
  const key=getSelected();if(!key)return;setDay(data,key,"","");refresh();
  $("selectedDate").textContent="Aucune journée sélectionnée";$("dayCode").value="";$("dayComment").value="";status(`${key} effacé.`);
});
$("workbookInput").addEventListener("change",async e=>{
  const file=e.target.files[0];if(!file)return;
  try{const result=await importWorkbook(file);state=result.state;data=getActiveYear(state);$("sourceName").value=file.name;refresh();$("importSummary").textContent=result.summary;$("importDialog").showModal();status("Classeur multi-années importé.");}
  catch(err){alert(`Import impossible : ${err.message}`);status("Échec de l'import.");}
  e.target.value="";
});
$("exportExcel").addEventListener("click",async()=>{
  try{await exportWorkbook(state);status("Classeur multi-années exporté.");}
  catch(e){alert(e.message);status("Échec de l'export.");}
});
$("exportIcs").addEventListener("click",()=>{exportIcs(data);status(`Agenda ${data.year} généré.`);});
$("printCalendar").addEventListener("click",()=>window.print());
$("yearSelect").addEventListener("change",()=>{
  const year=Number($("yearSelect").value);
  if(!activateYear(year)){alert("Choisis une année comprise entre 2025 et 2100.");refresh();return;}
  refresh();status(`Année ${year} sélectionnée.`);
});
$("newYear").addEventListener("click",()=>{
  const year=Number(prompt("Année à créer :",data.year+1));if(!year||year<2025||year>2100)return;
  activateYear(year);$("sourceName").value=state.sourceFileName||"Nouvelle année";refresh();status(`Année ${year} créée. Pense à exporter pour l'ajouter au classeur.`);
});
$("loadHolidays").addEventListener("click",async()=>{
  $("holidayStatus").textContent="Chargement…";
  try{const dates=await loadFrenchHolidays(data.year);applyHolidays(data,dates);refresh();$("holidayStatus").textContent=`${dates.length} jours fériés récupérés pour ${data.year}.`;status("Jours fériés chargés.");}
  catch(e){$("holidayStatus").textContent=`Impossible de charger les jours fériés : ${e.message}`;}
});
document.querySelectorAll(".tab").forEach(tab=>tab.addEventListener("click",()=>{
  document.querySelectorAll(".tab").forEach(t=>t.classList.toggle("active",t===tab));
  document.querySelectorAll(".tab-panel").forEach(p=>p.classList.toggle("active",p.id===`tab-${tab.dataset.tab}`));
}));
refresh();

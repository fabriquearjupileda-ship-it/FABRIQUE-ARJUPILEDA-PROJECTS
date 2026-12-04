import {createYear,dateKey,createState} from "./model.js";
const VALID_CODES=new Set(["CA","RQ","VT","WE","F","NV"]);
const FIRST_YEAR=2025;
function getExcelJS(){if(window.ExcelJS?.Workbook)return window.ExcelJS;throw new Error("ExcelJS n'est pas chargé. Vérifie ta connexion Internet et ouvre l'application via un serveur HTTP local.");}
function cellText(value){if(value==null)return "";if(typeof value==="object"&&value.text)return String(value.text).trim();if(typeof value==="object"&&value.richText)return value.richText.map(x=>x.text||"").join("").trim();return String(value).trim();}
function num(v){const n=Number(v);return Number.isFinite(n)?n:null;}
function isHeader(ws,r){return cellText(ws.getCell(r,1).value).toLowerCase()==="information"&&cellText(ws.getCell(r,2).value).toLowerCase()==="année"&&cellText(ws.getCell(r,3).value).toLowerCase()==="mois"&&num(ws.getCell(r,4).value)===1;}
export async function importWorkbook(file){
 const ExcelJS=getExcelJS(),workbook=new ExcelJS.Workbook();await workbook.xlsx.load(await file.arrayBuffer());
 let ws=workbook.worksheets.find(s=>{for(let r=1;r<=s.rowCount;r++)if(isHeader(s,r))return true;return false;});
 if(!ws)throw new Error("Aucun bloc calendrier au nouveau format détecté. Attendu : Information | Année | Mois, puis jours 1 à 31 en D:AH.");
 const state=createState(FIRST_YEAR);state.years={};state.sourceWorkbook=workbook;state.sourceSheet=ws.name;state.sourceFileName=file.name;
 const seenYears=new Set(),monthCounts={};
 for(let r=1;r<=ws.rowCount;r++){
  const type=cellText(ws.getCell(r,1).value).toLowerCase(),year=num(ws.getCell(r,2).value),third=cellText(ws.getCell(r,3).value).toUpperCase();
  if(!year||year<FIRST_YEAR||year>2100)continue; // 2024 et antérieures volontairement ignorées
  if(!state.years[year])state.years[year]=createYear(year);
  const data=state.years[year];seenYears.add(year);
  if(type==="droits"&&["CA","RQ","VT"].includes(third)){
   const value=num(ws.getCell(r,4).value);if(value!==null){data.rights[third]=value;data.rightsDefined[third]=true;}
  }
  if(type==="calendrier"){
   const month=num(ws.getCell(r,3).value);if(!Number.isInteger(month)||month<1||month>12)continue;
   monthCounts[year]=(monthCounts[year]||0)+1;
   const daysInMonth=new Date(year,month,0).getDate();
   for(let day=1;day<=daysInMonth;day++){const code=cellText(ws.getCell(r,day+3).value).toUpperCase();if(VALID_CODES.has(code))data.days[dateKey(year,month-1,day)]=code;}
  }
 }
 if(!seenYears.size)throw new Error(`Aucune année exploitable à partir de ${FIRST_YEAR} n'a été trouvée.`);
 state.sourceYears=[...seenYears].sort((a,b)=>a-b);state.activeYear=state.years[new Date().getFullYear()]?new Date().getFullYear():state.sourceYears.includes(2026)?2026:state.sourceYears[0];
 const summary=`Import réussi : feuille « ${ws.name} ». Années importées : ${state.sourceYears.join(", ")}. 2024 et les années antérieures ont été ignorées. `+state.sourceYears.map(y=>`${y} : ${monthCounts[y]||0} mois, ${Object.keys(state.years[y].days).length} journées codées`).join(" ; ");
 return {state,summary};
}
function ensureYearBlock(ws,year){
 let rows=[];for(let r=1;r<=ws.rowCount;r++)if(cellText(ws.getCell(r,1).value).toLowerCase()==="calendrier"&&Number(ws.getCell(r,2).value)===year)rows.push(r);
 if(rows.length===12)return;
 let r=ws.rowCount+1; if(r>1)r++;
 ["Information","Année","Mois"].forEach((v,i)=>ws.getCell(r,1+i).value=v);ws.getCell(r,2).value="Année";ws.getCell(r,3).value="Mois";
 for(let d=1;d<=31;d++)ws.getCell(r,d+3).value=d;
 for(let m=1;m<=12;m++){const rr=r+m;ws.getCell(rr,1).value="Calendrier";ws.getCell(rr,2).value=year;ws.getCell(rr,3).value=m;}
}
export async function exportWorkbook(state){
 getExcelJS();const workbook=state.sourceWorkbook;if(!workbook)throw new Error("Aucun classeur source en mémoire. Importe d'abord le fichier Excel.");
 const ws=workbook.getWorksheet(state.sourceSheet);if(!ws)throw new Error(`Feuille « ${state.sourceSheet} » introuvable.`);
 for(const year of Object.keys(state.years).map(Number).filter(y=>y>=FIRST_YEAR).sort((a,b)=>a-b)){
  const data=state.years[year];ensureYearBlock(ws,year);
  // Mettre à jour uniquement les lignes calendrier de cette année ; les autres années et les lignes historiques restent intactes.
  for(let r=1;r<=ws.rowCount;r++){
   if(cellText(ws.getCell(r,1).value).toLowerCase()!=="calendrier"||Number(ws.getCell(r,2).value)!==year)continue;
   const month=num(ws.getCell(r,3).value);if(!Number.isInteger(month)||month<1||month>12)continue;
   const max=new Date(year,month,0).getDate();
   for(let day=1;day<=max;day++){const key=dateKey(year,month-1,day),cell=ws.getCell(r,day+3),existing=cellText(cell.value).toUpperCase();if(Object.prototype.hasOwnProperty.call(data.days,key))cell.value=data.days[key];else if(VALID_CODES.has(existing))cell.value=null;}
  }
  for(const code of ["CA","RQ","VT"]){
   let found=false;for(let r=1;r<=ws.rowCount;r++)if(cellText(ws.getCell(r,1).value).toLowerCase()==="droits"&&Number(ws.getCell(r,2).value)===year&&cellText(ws.getCell(r,3).value).toUpperCase()===code){ws.getCell(r,4).value=Number(data.rights[code]??0);found=true;}
   if(!found&&data.rightsDefined?.[code]){const r=ws.rowCount+1;ws.getCell(r,1).value="Droits";ws.getCell(r,2).value=year;ws.getCell(r,3).value=code;ws.getCell(r,4).value=Number(data.rights[code]??0);}
  }
 }
 const buffer=await workbook.xlsx.writeBuffer();downloadBlob(new Blob([buffer],{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}),`conges_multiannuel.xlsx`);
}
export function downloadBlob(blob,name){const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}

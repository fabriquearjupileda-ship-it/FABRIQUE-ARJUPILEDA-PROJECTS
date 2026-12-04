import {CODES,CATEGORIES} from "./config.js";
import {downloadBlob} from "./import-export.js";
function fmt(date){return date.replaceAll("-","");}
export function exportIcs(data){
  const lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Gestion Conges//FR","CALSCALE:GREGORIAN","METHOD:PUBLISH"];
  const keys=Object.keys(data.days).sort();
  for(const key of keys){
    const code=data.days[key];if(!CATEGORIES.includes(code))continue;
    const d=new Date(`${key}T12:00:00`);d.setDate(d.getDate()+1);
    const end=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`;
    const label=CODES[code].label;
    lines.push("BEGIN:VEVENT",`UID:${key}-${code}@gestion-conges.local`,`DTSTAMP:${new Date().toISOString().replace(/[-:]/g,"").replace(/\.\d{3}/,"")}`,`DTSTART;VALUE=DATE:${fmt(key)}`,`DTEND;VALUE=DATE:${fmt(end)}`,`SUMMARY:${code} - ${label}`,`DESCRIPTION:${(data.comments[key]||"").replace(/[,;\\]/g," ")}`,"END:VEVENT");
  }
  lines.push("END:VCALENDAR");
  const blob=new Blob([lines.join("\r\n")],{type:"text/calendar;charset=utf-8"});
  downloadBlob(blob,`conges_${data.year}.ics`);
}

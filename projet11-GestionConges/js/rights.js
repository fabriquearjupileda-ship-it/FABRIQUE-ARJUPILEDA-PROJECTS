import {CATEGORIES,CODES} from "./config.js";
import {getRights} from "./model.js";

// Vue synthétique : droits saisis, jours réellement posés dans le calendrier et solde.
export function renderRights(data,table,onChange){
  const rights=getRights(data);
  table.innerHTML="";
  CATEGORIES.forEach(code=>{
    const r=rights[code],row=document.createElement("tr");
    const type=document.createElement("th");
    type.scope="row";
    type.innerHTML=`<span class="category-mark" style="background:${CODES[code].color}"></span><strong>${code}</strong>`;
    const rightsCell=document.createElement("td");
    const input=document.createElement("input");
    input.type="number";input.min="0";input.step="0.5";input.inputMode="decimal";
    input.className="rights-input";input.value=r.defined?String(r.acquired):"";
    input.placeholder="À renseigner";input.setAttribute("aria-label",`Droits ${code}`);
    input.addEventListener("change",()=>{
      const raw=input.value.trim();
      onChange(code,raw===""?null:Number(raw));
    });
    rightsCell.append(input);
    const taken=document.createElement("td");taken.className="numeric";taken.textContent=String(r.taken);
    const remaining=document.createElement("td");remaining.className="numeric balance-value";
    remaining.textContent=r.defined?String(r.remaining):"—";
    if(r.defined&&r.remaining<0)remaining.classList.add("negative");
    row.append(type,rightsCell,taken,remaining);table.append(row);
  });
}

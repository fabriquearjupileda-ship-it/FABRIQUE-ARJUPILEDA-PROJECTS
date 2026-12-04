import {dateKey} from "./model.js";
export async function loadFrenchHolidays(year){
  const response=await fetch(`https://calendrier.api.gouv.fr/jours-feries/metropole/${year}.json`);
  if(!response.ok)throw new Error(`Erreur HTTP ${response.status}`);
  const json=await response.json();return Object.keys(json);
}
export function applyHolidays(data,dates){
  for(const key of dates){if(key.startsWith(`${data.year}-`)&&!data.days[key])data.days[key]="F";}
}

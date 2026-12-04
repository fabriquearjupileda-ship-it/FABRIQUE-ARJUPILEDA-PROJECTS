import {CATEGORIES} from "./config.js";
export function createYear(year){return {year:Number(year),days:{},rights:{CA:0,RQ:0,VT:0},comments:{},rightsDefined:{CA:false,RQ:false,VT:false}};}
export function createState(year= new Date().getFullYear()){return {years:{[year]:createYear(year)},activeYear:Number(year),sourceWorkbook:null,sourceSheet:null,sourceFileName:null,sourceYears:[]};}
export function getActiveYear(state){if(!state.years[state.activeYear])state.years[state.activeYear]=createYear(state.activeYear);return state.years[state.activeYear];}
export function dateKey(year,month,day){return `${year}-${String(month+1).padStart(2,"0")}-${String(day).padStart(2,"0")}`;}
export function setDay(data,key,code,comment=""){if(code)data.days[key]=code;else delete data.days[key];if(comment)data.comments[key]=comment;else delete data.comments[key];}
export function countCode(data,code){return Object.values(data.days).filter(x=>x===code).length;}
export function getRights(data){return Object.fromEntries(CATEGORIES.map(code=>{const taken=countCode(data,code),acquired=Number(data.rights?.[code]??0);return [code,{acquired,taken,remaining:acquired-taken,defined:!!data.rightsDefined?.[code]}];}));}
export function countWorkingDays(start,end,days){let n=0;const d=new Date(`${start}T12:00:00`),last=new Date(`${end}T12:00:00`);if(Number.isNaN(d.getTime())||Number.isNaN(last.getTime())||d>last)return 0;while(d<=last){const key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`;if(![0,6].includes(d.getDay())&&days[key]!=="F")n++;d.setDate(d.getDate()+1);}return n;}

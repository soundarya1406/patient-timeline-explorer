// Exact inference by enumeration for the small belief network in data/bn_model.js, plus evidence taken from a patient's records.
function bnInfer(M,ev){const N=M.nodes,n=N.length,ix={};N.forEach((x,i)=>ix[x.id]=i);
 const par=N.map(x=>(x.parents||[]).map(p=>ix[p])),kid=N.map(()=>false);par.forEach(ps=>ps.forEach(p=>kid[p]=true));
 const fx=N.map(x=>x.id in ev?(ev[x.id]?1:0):-1),free=[];N.forEach((x,i)=>{if(fx[i]<0&&kid[i])free.push(i)});
 const pT=(i,s)=>{const x=N[i];if(!x.parents)return x.prior;let q=1-x.leak;par[i].forEach((p,k)=>{if(s[p])q*=1-x.p[x.parents[k]]});return 1-q};
 const s=fx.map(f=>f<0?0:f),num=new Array(n).fill(0);let Z=0;
 for(let m=0;m<(1<<free.length);m++){free.forEach((i,k)=>s[i]=(m>>k)&1);let w=1;
  for(let i=0;i<n;i++)if(fx[i]>=0||kid[i]){const t=pT(i,s);w*=s[i]?t:1-t}
  Z+=w;for(let i=0;i<n;i++){if(fx[i]>=0)continue;if(kid[i]){if(s[i])num[i]+=w}else num[i]+=w*pT(i,s)}}
 const out={};N.forEach((x,i)=>out[x.id]=fx[i]>=0?fx[i]:num[i]/Z);return out}
const BN_DRUG={nsaid:/ibuprofen|naproxen|diclofenac|ketorolac|celecoxib|meloxicam|indomethacin/i,aceiarb:/pril\b|sartan\b/i,ksparing:/spironolactone|eplerenone|amiloride|triamterene|potassium chloride/i,thiazide:/thiazide|chlorthalidone|indapamide/i,aminogly:/gentamicin|tobramycin|amikacin/i};
const BN_COND={ckd:/chronic kidney|\bckd\b|end.stage renal/i,diabetes:/diabet/i,hf:/heart failure|cardiac failure/i};
const BN_OBS=[["o_creat","Creatinine","hi"],["o_k","Potassium","hi"],["o_na","Sodium","lo"],["o_hb","Hemoglobin","lo"],["o_a1c","Hemoglobin A1c","hi"],["o_glu","Glucose","hi"]];
function bnEvidence(R,d){const ev={},why={},day=s=>Date.parse(s)/864e5,num=x=>typeof x==="number";
 Object.keys(BN_DRUG).forEach(k=>{const m=R.filter(r=>r.type==="med"&&r.date<=d&&(!r.end||r.end>=d)&&BN_DRUG[k].test(r.name));ev[k]=m.length>0;why[k]=m.length?"active: "+m[0].name+" ("+m[0].id+")":"none recorded (assumed absent)"});
 const otc=R.filter(r=>r.type==="note"&&r.date<=d&&day(d)-day(r.date)<=90&&/over-the-counter ibuprofen|taking ibuprofen|otc ibuprofen/i.test(r.text));
 if(otc.length){ev.nsaid=true;why.nsaid="doctor's note says NSAID use ("+otc[otc.length-1].id+")"}
 Object.keys(BN_COND).forEach(k=>{const c=R.filter(r=>r.type==="event"&&r.id.includes("-D")&&r.date<=d&&BN_COND[k].test(r.name));ev[k]=c.length>0;why[k]=c.length?"condition: "+c[0].name.replace("Condition: ","")+" ("+c[0].id+")":"none recorded (assumed absent)"});
 const dh=R.filter(r=>(r.type==="note"||r.type==="event")&&!r.id.includes("-D")&&r.date<=d&&day(d)-day(r.date)<=14&&/dehydrat|vomiting|diarrh/i.test((r.text||"")+" "+(r.note||"")+" "+(r.complaint||"")));
 if(dh.length){ev.dehyd=true;why.dehyd="recorded in "+dh[dh.length-1].id}else why.dehyd="not recorded (left unknown)";
 BN_OBS.forEach(([id,lab,dir])=>{const L=R.filter(r=>r.type==="lab"&&r.name===lab&&r.date<=d&&day(d)-day(r.date)<=90&&num(r.lo)&&num(r.hi)).sort((a,b)=>a.date<b.date),l=L[L.length-1];
  if(l){ev[id]=dir==="hi"?l.value>l.hi:l.value<l.lo;why[id]=lab+" "+l.value+" "+l.unit+" on "+l.date+" ("+l.id+")"}else why[id]="no recent result (left unknown)"});
 return{ev,why}}
if(typeof module!=="undefined")module.exports={bnInfer,bnEvidence};

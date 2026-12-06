if(typeof PATIENTS_HAND!=="undefined")PATIENTS.push(...PATIENTS_HAND);
const TODAY="2026-11-05",X0="2025-11-01";
let PI=0,P=PATIENTS[0],R=P.records,study=null,hl=new Set(),hlS="",scrollReset=false;
const on=id=>sel===id||hl.has(id)||(view==="H"&&(hs().highlights||[]).includes(id));
const by=id=>R.find(r=>r.id===id);
const DET0='<h2>Record details</h2><p class="pt">Select a point, bar or marker, or a citation, to see the record.</p>';
function loadPatient(i){hl=new Set();hlS="";scrollReset=true;PI=i;P=PATIENTS[i];R=P.records;sel=null;range=null;tab="lab";det.innerHTML=DET0}
let view="T",seed=true,range=null,sel=null,tab="lab",log=[];
const L=(a,d)=>log.push([new Date().toISOString(),study?study.pid:"",P.id,view,a,d||""]);
const ms=d=>typeof d==="number"?d:Date.parse(d||TODAY),A=ms(X0),Z=ms(TODAY),W=960,PL=110,PR=20;
const x=d=>PL+(ms(d)-A)/(Z-A)*(W-PL-PR),inR=r=>!range||(r.type==="med"?(ms(r.date)<=range[1]&&ms(r.end)>=range[0]):(ms(r.date)>=range[0]&&ms(r.date)<=range[1]));
const hasR=r=>typeof r.lo==="number"&&typeof r.hi==="number",out=r=>r.type==="lab"&&hasR(r)&&(r.value<r.lo||r.value>r.hi);
const fd=d=>new Date(d).toLocaleDateString("en-CA",{year:"numeric",month:"short",day:"numeric"});
const isCond=r=>r.type==="event"&&r.id.includes("-D");
let showStopped=false;
function pickLabs(){const c={},pri=["Creatinine","Potassium","Glucose","Urea nitrogen","Hemoglobin A1c","Systolic blood pressure"],ix=n=>{const i=pri.indexOf(n);return i<0?99:i};
 R.filter(r=>r.type==="lab").forEach(r=>c[r.name]=(c[r.name]||0)+1);
 return Object.keys(c).sort((a,b)=>(c[b]>2)-(c[a]>2)||ix(a)-ix(b)).slice(0,3)}
const short=n=>n.replace("blood pressure","BP").replace("Hemoglobin A1c","HbA1c").replace("Urea nitrogen","BUN");
function line(name,y0,h){
 const rows=R.filter(r=>r.name===name).sort((a,b)=>a.date<b.date?-1:1),r0=rows[0],vs=rows.map(r=>r.value).concat(hasR(r0)?[r0.lo,r0.hi]:[]),
 mn=Math.min(...vs),mx=Math.max(...vs),pd=(mx-mn)*.1||1,lo=mn-pd,hi=mx+pd,Y=v=>y0+h-(v-lo)/(hi-lo)*h;
 let s=`<text x="4" y="${y0+12}">${short(name)}</text><text x="4" y="${y0+26}">${r0.unit}</text>
 ${hasR(r0)?`<rect x="${PL}" y="${Y(r0.hi)}" width="${W-PL-PR}" height="${Y(r0.lo)-Y(r0.hi)}" fill="var(--ink)" opacity=".1"/>`:""}
 ${rows.length>1?`<polyline fill="none" stroke="var(--ink)" stroke-width="1.5" points="${rows.map(r=>x(r.date)+","+Y(r.value)).join(" ")}"/>`:""}`;
 rows.forEach(r=>s+=`<circle class="${inR(r)?"":"dim"} ${on(r.id)?"hit":""}" data-id="${r.id}" cx="${x(r.date)}" cy="${Y(r.value)}" r="5" fill="${out(r)?"var(--warn)":"var(--ink)"}" tabindex="0" role="button" aria-label="${name} ${r.value} on ${r.date}"><title>${name}: ${r.value} ${r.unit} (${r.date})</title></circle>`);
 return s}
function tl(){let y=10,s="";
 pickLabs().forEach(n=>{s+=line(n,y,80);y+=94});
 const meds=R.filter(r=>r.type==="med"&&(showStopped||!r.end)).sort((a,b)=>a.date<b.date?-1:1),ends=[];
 s+=`<text x="4" y="${y+12}">Medications</text><text x="4" y="${y+26}">${showStopped?"all":"active"}</text>`;
 meds.forEach(m=>{const x0=x(m.date),w=Math.max(6,x(m.end||TODAY)-x0);let i=ends.findIndex(e=>e<x0-3);if(i<0){i=ends.length;ends.push(0)}ends[i]=x0+w;
  s+=`<g class="${inR(m)?"":"dim"}"><rect data-id="${m.id}" x="${x0}" y="${y+i*16}" width="${w}" height="13" rx="3" fill="var(--med)" opacity=".85" ${on(m.id)?'stroke="var(--fg)" stroke-width="2"':""} tabindex="0" role="button" aria-label="${m.name}"><title>${m.name} (${m.date} to ${m.end||"ongoing"})</title></rect>${w>70?`<text x="${x0+4}" y="${y+i*16+10}" style="fill:#fff;font-size:10px">${m.name.split(" ")[0]}</text>`:""}</g>`});
 y+=Math.max(1,ends.length)*16+16;
 s+=`<text x="4" y="${y+10}">Visits</text>`;
 const off={},cn={};R.filter(r=>r.type==="event"&&!isCond(r)).forEach(e=>{cn[e.date]=cn[e.date]||0;off[e.id]=cn[e.date]++*16});
 R.filter(r=>r.type==="event"&&!isCond(r)).forEach(e=>s+=`<g class="${inR(e)?"":"dim"}"><path data-id="${e.id}" d="M${x(e.date)+off[e.id]} ${y} l6 12 l-12 0z" fill="var(--fg)" stroke="${on(e.id)?"var(--warn)":"none"}" stroke-width="3" tabindex="0" role="button" aria-label="${e.name} ${e.date}"><title>${e.name} (${e.date})</title></path></g>`);
 const nts=R.filter(r=>r.type==="note");
 if(nts.length){y+=24;s+=`<text x="4" y="${y+10}">Notes</text>`;nts.forEach(n=>s+=`<g class="${inR(n)?"":"dim"}"><rect data-id="${n.id}" x="${x(n.date)-5}" y="${y}" width="10" height="12" rx="2" fill="var(--ink)" stroke="${on(n.id)?"var(--warn)":"none"}" stroke-width="3" tabindex="0" role="button" aria-label="Note ${n.date}"><title>${esc(n.name)} (${n.date})</title></rect></g>`)}
 const al=anns();if(al.length){y+=24;s+=`<text x="4" y="${y+10}">Annotations</text>`;al.forEach(an=>{const d=annDates(an),x0=x(d[0]),x1=x(d[1]);s+=`<rect data-id="ann:${an.id}" x="${x0-3}" y="${y}" width="${Math.max(6,x1-x0+6)}" height="12" rx="3" fill="var(--amb)" opacity=".85" stroke="${sel==="ann:"+an.id?"var(--fg)":"none"}" stroke-width="3" tabindex="0" role="button" aria-label="${esc(an.kind)} annotation"><title>${esc(an.kind)}: ${esc(an.text.slice(0,60))}</title></rect>`})}
 y+=26;const H=y+30;
 s+=`<line x1="${PL}" x2="${W-PR}" y1="${y}" y2="${y}" stroke="var(--line)"/>`;
 for(let m=new Date(2025,10,1);m<=new Date(Z);m.setMonth(m.getMonth()+2))s+=`<text x="${x(m)-12}" y="${y+16}">${m.toLocaleDateString("en",{month:"short",year:"2-digit"})}</text>`;
 if(range)s+=`<rect x="${x(range[0])}" y="0" width="${x(range[1])-x(range[0])}" height="${y}" fill="var(--sel)" pointer-events="none"/>`;
 return `<svg id="svg" viewBox="0 0 ${W} ${H}" width="100%" style="min-width:720px;touch-action:none">`+s+"</svg>"}
function count(){if(!range)return"Drag across the chart to select a period and see what else happened in it.";
 const n=R.filter(inR);return`${fd(range[0])} to ${fd(range[1])}: ${n.filter(r=>r.type==="lab").length} lab results, ${n.filter(r=>r.type==="med").length} medications, ${n.filter(r=>r.type==="event"&&!isCond(r)).length} visits. <a href="#" id="clr">Clear</a>`}
function render(){const sc0=document.querySelector("#left .scroll"),sl0=scrollReset?0:(sc0?sc0.scrollLeft:0);scrollReset=false;
 document.getElementById("pt").textContent=P.name+(P.age?" ("+P.age+", "+P.sex+")":"")+" · "+P.dx;psel.value=PI;psel.disabled=vT.disabled=vL.disabled=vH.disabled=vC.disabled=vB.disabled=!!study;
 vT.setAttribute("aria-pressed",view==="T");vL.setAttribute("aria-pressed",view==="L");vH.setAttribute("aria-pressed",view==="H");vC.setAttribute("aria-pressed",view==="C");vB.setAttribute("aria-pressed",view==="B");
 const left=document.getElementById("left");
 if(view==="T"){left.innerHTML=`<h2>Timeline</h2><div class="scroll">${tl()}</div><div class="status" id="st">${count()}</div><label class="pt"><input type="checkbox" id="ss"> Show stopped medications</label> <span class="legend">Shaded band: normal range. Red dots: out of range. Tap or hover for details; drag to pick a period.</span>`;wire();{const c=document.querySelector("#left .scroll");if(c)c.scrollLeft=sl0}const ss=document.getElementById("ss");ss.checked=showStopped;ss.onchange=()=>{showStopped=ss.checked;L("show-stopped",showStopped);render()}}
 else if(view==="L"){const T={lab:"Labs",med:"Medications",event:"Visits",cond:"Conditions",note:"Notes"},tk=tab==="cond"?"event":tab;
  const rows=R.filter(r=>tab==="cond"?isCond(r):tab==="event"?(r.type==="event"&&!isCond(r)):r.type===tab).sort((a,b)=>a.date<b.date?-1:1);
  const th={lab:"<th>Date<th>Test<th>Value<th>Range",med:"<th>Start<th>Stop<th>Drug<th>Dose",event:"<th>Date<th>Type<th>Note",note:"<th>Date<th>Note<th>Author<th>Text"}[tk];
  const td=r=>({lab:`<td>${r.date}<td>${r.name}<td class="${out(r)?"out":""}">${r.value} ${r.unit}<td>${hasR(r)?r.lo+"-"+r.hi:"n/a"}`,med:`<td>${r.date}<td>${r.end||"ongoing"}<td>${r.name}<td>${r.dose}`,event:`<td>${r.date}<td>${r.name}<td>${r.note}`,note:`<td>${r.date}<td>${esc(r.name)}<td>${esc(r.author||"")}<td>${esc((r.text||"").slice(0,110))}...`})[tk];
  left.innerHTML=`<h2>Chart (list view)</h2><div class="tabs">${Object.keys(T).map(k=>`<button class="b" data-tab="${k}" aria-pressed="${k===tab}" ${k===tab?'style="background:var(--ink);color:var(--bg)"':""}>${T[k]}</button>`).join("")}</div><div class="scroll"><table><tr>${th}${rows.map(r=>`<tr data-id="${r.id}" tabindex="0">${td(r)}</tr>`).join("")}</table></div>`;
  left.querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>{tab=b.dataset.tab;L("tab",tab);render()});
  left.querySelectorAll("tr[data-id]").forEach(t=>t.onclick=()=>pick(t.dataset.id))}
 else if(view==="C")course();else if(view==="B")bnv();else ho();
 summary();banner();ann()}
let useLlm=false;const LLM={},staticDemo=location.hostname.endsWith(".github.io");
const iso=m=>new Date(m).toISOString().slice(0,10),rk=r=>r?iso(r[0])+"_"+iso(r[1]):"",fmt=d=>new Date(d+"T00:00:00Z").toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"});
function anchor(s){const ds=[];s.c.forEach(c=>{const r=by(c.id);if(r){ds.push(r.date);if(r.end)ds.push(r.end)}});ds.sort();return ds.length?[ds[0],ds[ds.length-1]]:null}
function curList(per=true){const whole=useLlm&&LLM[P.id+"|"],pe=per&&range&&useLlm&&LLM[P.id+"|"+rk(range)],src=pe?pe.statements:whole?whole.statements:P.summary.filter(s=>seed||!s.seeded);
 let L=src.map(s=>({s,a:anchor(s)}));if(per&&range&&!pe)L=L.filter(x=>x.a&&ms(x.a[0])<=range[1]&&ms(x.a[1])>=range[0]);
 return L.sort((p,q)=>p.a&&q.a?(p.a[0]<q.a[0]?-1:p.a[0]>q.a[0]?1:0):p.a?-1:q.a?1:0)}
const curSum=()=>curList().map(x=>x.s);
function focusOn(a){const sc=document.querySelector("#left .scroll"),svg=document.getElementById("svg");if(sc&&svg&&a){const mid=(ms(a[0])+ms(a[1]))/2,px=PL+(mid-A)/(Z-A)*(W-PL-PR),k=svg.getBoundingClientRect().width/W;sc.scrollLeft=px*k-sc.clientWidth/2}}
async function genLLM(force,rng){const set=t=>{const e=document.getElementById("llmMsg");if(e)e.textContent=t},id=P.id;if(staticDemo){set("LLM generation is not hosted in this public static demo. Rule-based summaries, the timeline and handover work here.");return}if(location.protocol==="file:"){set("The LLM needs the local server. Run: python3 server.py, then open the address it prints (do not open index.html directly).");return}set("Asking the model. This can take 10 to 60 seconds...");
 try{let access={};const status=await fetch("/api/status",{cache:"no-store"}),cfg=await status.json();if(!status.ok)throw new Error("Cannot check hosted LLM status.");if(cfg.requires_demo_code){let code=sessionStorage.getItem("ptx-demo-code");if(!code){code=window.prompt("Enter the private demo access code:");if(!code){set("A demo access code is required.");return}}access["X-PTX-Demo-Code"]=code}const r=await fetch("/api/summarize",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},access),body:JSON.stringify(Object.assign({patient_id:id,force},rng?{start:iso(rng[0]),end:iso(rng[1])}:{}))}),d=await r.json();
  if(r.status===403){sessionStorage.removeItem("ptx-demo-code");throw new Error("Access code was not accepted. Try again.")}if(r.status===429)throw new Error(d.error||"Hosted demo daily limit reached.");if(cfg.requires_demo_code&&r.ok)sessionStorage.setItem("ptx-demo-code",access["X-PTX-Demo-Code"]);
  if(!r.ok)throw new Error(d.error||"HTTP "+r.status);LLM[d.patient_id+"|"+(d.range||"")]=d;useLlm=true;L("llm-generate",d.model+(rng?" period "+rk(rng):"")+(d.cached?" (saved)":""));if(P.id===d.patient_id)summary()}
 catch(e){set(e.message&&e.message!=="Failed to fetch"?e.message:"Cannot reach the local server. Run: python3 server.py, then open the address it prints (do not open index.html directly).")}}
function summary(){const p=document.getElementById("sumP");
 if(view==="L"){p.innerHTML=`<h2>Summary</h2><p class="pt">No AI summary in list view. This is the baseline condition.</p>`;return}
 if(view==="H"){p.innerHTML=`<h2>About this handover</h2><p class="pt">Statements come from the chart summary and carry record citations. Click a citation to see the record. Use Timeline highlights to mark chart records for the handover; marked records are included in copied or downloaded text.</p>`;return}
 if(view==="C"){p.innerHTML=`<h2>About this chronology</h2><p class="pt">Built directly from the records, with no AI: conditions, periods when a result was outside its range, visits, notes and medications, plus your annotations. Click an entry to see the record.</p>`;return}
 if(view==="B"){p.innerHTML=`<h2>About this model</h2><p class="pt">A small Bayesian network with hand-set probabilities. Evidence comes from the chart as of the chosen date. It shows how evidence combines, and it is a teaching aid only: it is not validated and must not guide care. Edit data/bn_model.js to change the numbers.</p>`;return}
 const mine=useLlm&&((range&&LLM[P.id+"|"+rk(range)])||LLM[P.id+"|"]),res=curList().map(x=>Object.assign(x,{v:verify(x.s)})),cov=coverage(res.filter(x=>!x.v.E.length).map(x=>x.s)).filter(i=>!range||inR(by(i.id))),miss=cov.filter(i=>!i.hit),tally={};
 res.forEach(x=>x.v.E.forEach(e=>tally[e[0]]=(tally[e[0]]||0)+1));
 const chip=id=>`<button class="chip" data-cite="${id}">${id}</button>`,flag=res.filter(x=>x.v.E.length).length,lab=a=>a?(a[0]===a[1]?fmt(a[0]):fmt(a[0])+" to "+fmt(a[1])):"Undated";
 p.innerHTML=`<h2>Chart summary, in date order</h2><div class="seg" role="group" aria-label="Summary source"><button id="srcR" aria-pressed="${!mine}">Rule-based</button><button id="srcL" aria-pressed="${!!mine}" ${staticDemo?"disabled":""}>LLM</button></div> <button class="b" id="genL" ${staticDemo?"disabled":""}>${LLM[P.id+"|"]?"Regenerate":"Generate with LLM"}</button>${range?` <button class="b" id="genP" ${staticDemo?"disabled":""}>Summarize selected period</button>`:""}
 <div class="pt" style="margin:6px 0 8px" id="llmMsg">${mine?(mine.mock?"DEMO ONLY: fake output from mock mode, not a real model. ":"")+`Written by ${esc(mine.model)} (${esc(mine.provider)})${mine.cached?", saved result":""}${mine.range?", limited to the selected period":""}. Chart sent: ${mine.prompt_chars} characters.`:staticDemo?"Public static demo: rule-based summaries are available; LLM generation requires a server-side API key.":"Rule-based summary (no AI): fixed rules pick the most important facts from the records and doctor notes, and each statement says why it was chosen. To compare with a real model, start python3 server.py with a key in .env and press Generate."} Every statement is checked against the record.</div>
 ${range?`<div class="note"><b>Selected period:</b> ${fmt(iso(range[0]))} to ${fmt(iso(range[1]))}. ${res.length} statement(s) fall in it. <a href="#" id="clrP">Show whole chart</a></div>`:`<div class="note">Click a date or statement to find it on the timeline. Drag across the timeline to see only one period.</div>`}
 <div class="sum"><ul>`+(res.length?res.map((x,i)=>`<li class="tl${(x.a&&x.s.c.some(c=>c.id===sel))||hlS===x.s.t?" cur":""}" data-i="${i}"><button class="dt" data-i="${i}">${lab(x.a)}</button> ${esc(x.s.t)} ${x.s.c.map(c=>chip(c.id)).join("")}${x.s.why?`<span class="note" style="display:block">Why chosen: ${esc(x.s.why)}</span>`:""}${x.v.E.length?`<span class="bad"><b>Not verified.</b> ${x.v.E.map(e=>cap(e[0])+": "+esc(e[1])+".").join(" ")}</span>`:`<span class="good">Matches the record.</span>`}${x.v.W.length?`<span class="amb">Use your judgment: ${x.v.W.map(e=>e[1]).join(" ")}</span>`:""}</li>`).join(""):`<li class="note">No summary statements fall in this period.${range&&useLlm?" Press Summarize selected period to ask the model about just this time.":""}</li>`)+
 `</ul></div><p class="note"><b>Checker:</b> ${flag} of ${res.length} statements flagged${flag?" ("+Object.entries(tally).map(([k,v])=>k+" "+v).join(", ")+")":""}.</p>
 <p class="note"><b>Coverage${range?" (this period)":""}:</b> ${cov.length-miss.length} of ${cov.length} key findings appear in verified statements.</p>${miss.length?`<details><summary class="note">Not mentioned (${miss.length})</summary>${miss.map(i=>`<div class="note">${esc(i.t)} ${chip(i.id)}</div>`).join("")}</details>`:""}${hl.size?`<p class="note"><a href="#" id="clrH">Clear highlight on the timeline</a></p>`:""}`+
 (study||mine?"":`<label class="pt"><input type="checkbox" id="seed" ${seed?"checked":""}> Include a deliberately wrong statement (tests the checker)</label>`);
 p.querySelectorAll("[data-cite]").forEach(c=>c.onclick=ev=>{ev.stopPropagation();L("citation",c.dataset.cite);pick(c.dataset.cite,true)});
 p.querySelectorAll("li.tl").forEach(li=>li.onclick=ev=>{if(ev.target.closest("[data-cite]"))return;const x=res[+li.dataset.i];hl=new Set(x.s.c.map(c=>c.id));hlS=x.s.t;L("statement",x.s.t.slice(0,60));if(view==="T"){render();focusOn(x.a)}else summary()});
 document.getElementById("srcR").onclick=()=>{useLlm=false;L("source","rule");render()};
 document.getElementById("srcL").onclick=()=>{if(LLM[P.id+"|"]){useLlm=true;L("source","llm");render()}else genLLM(false)};
 document.getElementById("genL").onclick=()=>genLLM(!!LLM[P.id+"|"]);
 const gp=document.getElementById("genP");if(gp)gp.onclick=()=>genLLM(!!LLM[P.id+"|"+rk(range)],range);
 const cp=document.getElementById("clrP");if(cp)cp.onclick=ev=>{ev.preventDefault();range=null;render()};
 const ch=document.getElementById("clrH");if(ch)ch.onclick=ev=>{ev.preventDefault();hl=new Set();hlS="";render()};
 const sd=document.getElementById("seed");if(sd)sd.onchange=e=>{seed=e.target.checked;summary()}}
const showDet=()=>{const b=det.getBoundingClientRect();if(b.bottom>innerHeight||b.top<0)det.scrollIntoView({block:"nearest"})};
function pick(id,fromCite){sel=id;L("select",id);if(id.startsWith("ann:")){const an=ANN.find(x=>"ann:"+x.id===id);if(an){det.innerHTML=`<h2>${esc(an.kind)} annotation</h2><p style="white-space:pre-wrap;margin:0">${esc(an.text)}</p><p class="note">${an.ref?"On record "+esc(an.ref)+". ":""}Added ${esc(an.at.slice(0,10))}. Your own comment, not part of the record.</p>`;render();showDet();return}}
 const r=by(id);if(!r){det.innerHTML='<h2>Record not found</h2><p class="pt">That id is not in this chart, so the citation is not valid.</p>';return}
 const body={lab:`${r.value} ${r.unit} ${hasR(r)?`(range ${r.lo}-${r.hi}) `:""}on ${r.date}`,med:`${r.dose}, ${r.date} to ${r.end||"ongoing"}`,event:`${r.date}. ${r.note}`,note:`<span style="white-space:pre-wrap">${esc(r.text)}</span><br><span class="note">${esc(r.author)}${r.refs&&r.refs.length?" · cites "+r.refs.join(", "):""}</span>`}[r.type];
 det.innerHTML=`<h2>${esc(r.name)} <span class="pt">(${r.id})</span></h2><p style="margin:0">${body}</p>`;
 if(view==="T"){const l=document.querySelector(".scroll");render();}
 else document.querySelectorAll("tr[data-id]").forEach(t=>t.classList.toggle("sel",t.dataset.id===id));
 if(fromCite&&view==="L")L("cite-in-list");showDet()}
function wire(){const svg=document.getElementById("svg");
 const activate=id=>view==="H"&&hs().markMode?toggleHandoverHighlight(id):pick(id);
 svg.querySelectorAll("[data-id]").forEach(e=>{e.onkeydown=ev=>{if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();activate(e.dataset.id)}}});
 const t=ev=>{const b=svg.getBoundingClientRect(),px=(ev.clientX-b.left)/b.width*W;return A+(px-PL)/(W-PL-PR)*(Z-A)};
 // A click picks the marker NEAREST the pointer (not whichever is drawn on top), so overlapping dots and stacked triangles can all be chosen.
 const nearest=ev=>{let best=null;svg.querySelectorAll("[data-id]").forEach(e=>{const r=e.getBoundingClientRect(),dx=Math.max(r.left-ev.clientX,0,ev.clientX-r.right),dy=Math.max(r.top-ev.clientY,0,ev.clientY-r.bottom),d=Math.hypot(dx,dy),c=Math.hypot(ev.clientX-(r.left+r.width/2),ev.clientY-(r.top+r.height/2));
  if(d<=6&&(!best||d<best.d-.01||(Math.abs(d-best.d)<=.01&&c<best.c)))best={e,d,c}});return best&&best.e};
 let a=null,sx=0,sy=0;svg.onpointerdown=ev=>{a=t(ev);sx=ev.clientX;sy=ev.clientY;try{svg.setPointerCapture(ev.pointerId)}catch(_){}};
 svg.onpointerup=ev=>{if(a===null)return;const moved=Math.hypot(ev.clientX-sx,ev.clientY-sy)>5,b=t(ev),a0=a;a=null;
  if(!moved){const m=nearest(ev);if(m){activate(m.dataset.id)}else if(range){range=null;render()}return}
  if(Math.abs(b-a0)>864e5*5){range=[Math.max(A,Math.min(a0,b)),Math.min(Z,Math.max(a0,b))];L("brush",iso(range[0])+"/"+iso(range[1]));render()}};
 const c=document.getElementById("clr");if(c)c.onclick=e=>{e.preventDefault();range=null;render()}}
vT.onclick=()=>{view="T";L("view","timeline");render()};vL.onclick=()=>{view="L";L("view","list");render()};vC.onclick=()=>{view="C";L("view","course");render()};vB.onclick=()=>{view="B";L("view","belief");render()};vH.onclick=()=>{view="H";L("view","handover");render()};
dl.onclick=()=>{const csv="time,participant,patient,view,action,detail\n"+log.map(r=>r.map(v=>`"${String(v).replace(/"/g,'""')}"`).join(",")).join("\n");
 const u=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));const a=document.createElement("a");a.href=u;a.download="session-log.csv";a.click()};

const nl=p=>Math.max(0,...[...new Set(p.records.filter(r=>r.type==="lab").map(r=>r.name))].map(n=>p.records.filter(r=>r.name===n).length));
// ---- Checker: what each sentence says is tested against the cited records ----
const ISO=/\d{4}-\d{2}-\d{2}/g,NUM=/\d+(?:\.\d+)?/g,CAUSAL=/\b(caus\w*|due to|because|led to|leading to|resulted in|likely|probably|suggest\w*|indicat\w*)\b/i,REL=/\b(overlap\w*|coincid\w*|after|before|following)\b/i;
const STOP=new Set("the this that these those there latest most recent current currently active both between during since despite however patient overall compared january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday medications medication visit visits labs lab result results level levels value values test tests rose fell remained stayed returned peaked started stopped from with over after before following kidney function".split(" "));
const cap=s=>s[0].toUpperCase()+s.slice(1);
const rkey=r=>{if(r.type==="lab")return r.name.length>3?r.name.toLowerCase():null;if(r.type==="med"){const w=r.name.toLowerCase().split(" ")[0];return w.length>4?w:null}return null};
const MON="(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)",DMY=new RegExp("\\b(\\d{1,2})(?:st|nd|rd|th)?\\s+"+MON+"\\.?,?\\s+(\\d{4})\\b","gi"),MDY=new RegExp("\\b"+MON+"\\.?\\s+(\\d{1,2})(?:st|nd|rd|th)?,?\\s+(\\d{4})\\b","gi"),
 QUOTE=/[\u201c"]([^\u201d"]{12,}?)[\u201d"]/g,HI_RX=/\b(?:peaked at|peak of|highest(?: was| at| value was| result was)?)\s*(\d+(?:\.\d+)?)/gi,LO_RX=/\b(?:was lowest at|lowest(?: was| at| value was| result was)?)\s*(\d+(?:\.\d+)?)/gi;
const normq=s=>s.toLowerCase().replace(/\s+/g," ").replace(/^[ .,;:]+|[ .,;:]+$/g,""),isA=c=>/[a-z]/i.test(c),isAN=c=>/[a-z0-9]/i.test(c);
function writtenDates(t){const out=[],mi=s=>["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"].indexOf(s.slice(0,3).toLowerCase())+1,mk=(y,m,d)=>{y=+y;d=+d;const x=new Date(Date.UTC(y,m-1,d));return x.getUTCFullYear()===y&&x.getUTCMonth()===m-1&&x.getUTCDate()===d?`${y}-${String(m).padStart(2,"0")}-${String(d).padStart(2,"0")}`:null};
 for(const m of t.matchAll(DMY)){const x=mk(m[3],mi(m[2]),m[1]);if(x)out.push(x)}for(const m of t.matchAll(MDY)){const x=mk(m[3],mi(m[1]),m[2]);if(x)out.push(x)}return out}
function verify(s){const E=[],W=[],cr=[];
 if(!s.c.length)W.push(["no source","No record is cited."]);
 s.c.forEach(c=>{const r=by(c.id);if(!r){E.push(["invented record",c.id+" is not in the chart"]);return}cr.push(r);if(c.v!==undefined&&c.v!==r.value)E.push(["wrong value",`cites ${c.v}, but ${c.id} is ${r.value}`])});
 const t=s.t,tl=t.toLowerCase().replace(/\s+/g," "),fn=(cr.map(r=>[r.name,r.dose||"",r.unit||"",r.note||"",r.text||"",r.complaint||""].join(" ")).join(" ").match(NUM)||[]).map(Number);
 (t.match(ISO)||[]).concat(writtenDates(t)).forEach(d=>{if(!cr.some(r=>r.date===d||r.end===d))E.push(["unsupported detail",`date ${d} is not in a cited record`])});
 (t.replace(DMY,"").replace(MDY,"").replace(ISO,"").match(NUM)||[]).forEach(n=>{if(!cr.some(r=>r.value===Number(n))&&!fn.includes(Number(n)))E.push(["unsupported detail",`number ${n} is not in a cited record`])});
 const ft=cr.map(r=>[r.dose||"",r.note||"",r.text||"",r.complaint||"",r.type!=="lab"?r.name:""].join(" ")).join(" ").toLowerCase();let tl2=tl;
 [...new Set(R.map(rkey).filter(Boolean))].sort((x,y)=>y.length-x.length).forEach(k=>{if(tl2.includes(k)){if(!cr.some(r=>rkey(r)===k)&&!ft.includes(k))E.push(["unsupported detail",`"${k}" is mentioned but no cited record is about it`]);tl2=tl2.split(k).join(" ")}});
 const vocab=new Set(R.flatMap(r=>[r.name,r.note||"",r.text||"",r.complaint||"",r.dose||"",r.unit||""].join(" ").toLowerCase().match(/[a-z]{4,}/g)||[]));
 const flagged=new Set();for(const m of t.matchAll(/\b[A-Z][a-z]{3,}\b/g)){const w=m[0];if(flagged.has(w)||vocab.has(w.toLowerCase())||STOP.has(w.toLowerCase()))continue;
  const pre=t.slice(0,m.index);if((!pre.trim()||/[.!?;:]\s*$/.test(pre))&&/^\s*,/.test(t.slice(m.index+w.length,m.index+w.length+5)))continue;flagged.add(w);E.push(["unsupported detail",`"${w}" does not appear in the chart`])}
 const labs=cr.filter(r=>r.type==="lab"&&hasR(r));
 if(/\b(above|higher than|elevated)\b/i.test(t)&&/range|normal|limit/i.test(t)&&labs.length&&!labs.some(r=>r.value>r.hi))E.push(["wrong claim","says above range, but the cited result is not above range"]);
 if(/\b(below|lower than)\b/i.test(t)&&/range|normal/i.test(t)&&labs.length&&!labs.some(r=>r.value<r.lo))E.push(["wrong claim","says below range, but the cited result is not below range"]);
 if(/\bwithin\b/i.test(t)&&/range|normal/i.test(t)&&labs.some(out))E.push(["wrong claim","says within range, but a cited result is outside range"]);
 new Set(cr.filter(r=>r.type==="lab").map(r=>r.name)).forEach(n=>{const al=R.filter(q=>q.name===n&&q.type==="lab").sort((a,b)=>a.date<b.date?-1:1),mine=cr.filter(r=>r.name===n),vs=al.map(q=>q.value);
  if(/\b(peak\w*|highest|maximum|max)\b/i.test(t)&&!mine.some(r=>r.value>=Math.max(...vs)))E.push(["wrong claim",`no cited ${n} result is the highest`]);
  if(/\b(lowest|minimum|nadir)\b/i.test(t)&&!mine.some(r=>r.value<=Math.min(...vs)))E.push(["wrong claim",`no cited ${n} result is the lowest`]);
  if(/\b(latest|most recent|last|current)\b/i.test(t)&&!mine.some(r=>r.id===al[al.length-1].id))E.push(["wrong claim",`no cited ${n} result is the latest`])});
 {const done=new Set();for(const [rx,which] of [[HI_RX,"highest"],[LO_RX,"lowest"]])for(const m of t.matchAll(rx)){const val=Number(m[1]);for(const r of cr){const key=which+"|"+val+"|"+r.name;if(r.type!=="lab"||r.value!==val||done.has(key))continue;done.add(key);const vs=R.filter(q=>q.type==="lab"&&q.name===r.name).map(q=>q.value);
  if(which==="highest"?val<Math.max(...vs):val>Math.min(...vs))E.push(["wrong claim",`${val} is not the ${which} ${r.name} result`])}}}
 {const fl=cr.map(r=>[r.name,r.dose||"",r.unit||"",r.note||"",r.text||"",r.complaint||""].join(" ")).join(" ").toLowerCase(),seenU=new Set();let low=tl;
  [...new Set(R.filter(r=>r.type==="lab"&&r.unit).map(r=>r.unit))].sort((x,y)=>y.length-x.length).forEach(u=>{const ul=u.toLowerCase();let i=0;for(;;){const j=low.indexOf(ul,i);if(j<0)break;const pre=j>0?low[j-1]:" ",post=j+ul.length<low.length?low[j+ul.length]:" ";
   if(!isA(pre)&&!(isAN(post)||post==="/")){if(!fl.includes(ul)&&!seenU.has(ul)){seenU.add(ul);E.push(["unsupported detail",`unit ${u} is not in a cited record`])}low=low.slice(0,j)+" ".repeat(ul.length)+low.slice(j+ul.length)}i=j+ul.length}});
  const blob=normq(cr.map(r=>[r.text||"",r.note||"",r.complaint||""].join(" ")).join(" "));for(const m of t.matchAll(QUOTE))if(!blob.includes(normq(m[1])))E.push(["altered quote","quoted text does not appear in a cited record"])}
 if(CAUSAL.test(t))W.push(["interpretation","Contains causal or interpretive wording that the record does not state."]);
 if(REL.test(t))W.push(["relationship","Describes how events relate in time; check it against the dates."]);
 return{E,W}}
// ---- Omission check: key findings that no verified statement mentions ----
function coverage(ok){const cited=new Set(ok.flatMap(s=>s.c.map(c=>c.id))),items=[],srt=a=>a.sort((x,y)=>x.date<y.date?-1:1);
 [...new Set(R.filter(r=>r.type==="lab").map(r=>r.name))].forEach(n=>{const l=srt(R.filter(r=>r.name===n)).pop();if(out(l))items.push({id:l.id,t:`Latest ${n} ${l.value} ${l.unit} (outside ${l.lo}-${l.hi})`,any:[l.id]})});
 const act=R.filter(r=>r.type==="med"&&!r.end);if(act.length)items.push({id:act[0].id,t:`${act.length} active medication(s)`,any:act.map(r=>r.id)});
 const v=srt(R.filter(r=>r.type==="event"&&!isCond(r))).pop();if(v)items.push({id:v.id,t:`Most recent visit: ${v.name} (${v.date})`,any:[v.id]});
 items.forEach(i=>i.hit=i.any.some(id=>cited.has(id)));return items}

// ---- Handover (I-PASS: Starmer et al., NEJM 2014) ----
const HO={},esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/"/g,"&quot;");
const hs=()=>HO[P.id]||(HO[P.id]={sev:null,acts:null,cont:"",syn:"",chk:[false,false,false,false],highlights:[],markMode:false});
const SEV=["Stable","Watcher","Unstable"],CHK=["Illness severity","Key abnormal results","Action list","If-then contingencies"];
const NONLAB=["Systolic blood pressure","Diastolic blood pressure","Heart rate","Body weight","Body mass index"];
function hdata(){const names=[...new Set(R.filter(r=>r.type==="lab"&&!NONLAB.includes(r.name)).map(r=>r.name))],
 abn=names.map(n=>R.filter(r=>r.name===n).sort((a,b)=>a.date<b.date?-1:1).pop()).filter(r=>r&&out(r)),
 stm=curList(false).map(x=>x.s).filter(s=>!s.seeded).map(s=>({s,bad:verify(s).E.map(e=>cap(e[0])+": "+e[1])})),
 act=R.filter(r=>r.type==="med"&&!r.end).length,vis=R.filter(r=>r.type==="event"&&!isCond(r)).sort((a,b)=>a.date<b.date?-1:1).pop();
 return{abn,stm,act,vis}}
function handoverHighlightText(id){const r=by(id);if(r){if(r.type==="lab")return`${r.name}: ${r.value} ${r.unit} on ${r.date} [${r.id}]`;if(r.type==="med")return`${r.name} (${r.dose}) from ${r.date} to ${r.end||"ongoing"} [${r.id}]`;if(r.type==="event")return`${r.name} on ${r.date}${r.note?": "+r.note:""} [${r.id}]`;return`${r.name} on ${r.date}: ${r.text||""} [${r.id}]`}
 const an=id.startsWith("ann:")&&anns().find(x=>"ann:"+x.id===id);return an?`${an.kind} annotation on ${annDates(an)[0]}: ${an.text} [${id}]`:""}
function toggleHandoverHighlight(id){const h=hs(),a=h.highlights||(h.highlights=[]),i=a.indexOf(id);if(i<0)a.push(id);else a.splice(i,1);L("handover-highlight",id);render()}
function htext(){const h=hs(),d=hdata(),marks=(h.highlights||[]).map(handoverHighlightText).filter(Boolean);
 return[`HANDOVER (I-PASS) - ${P.name}`,"Draft from chart data. Reviewed by outgoing clinician: ____","",
 `I - ILLNESS SEVERITY: ${h.sev}`,"","P - PATIENT SUMMARY",...d.stm.map(x=>`- ${x.s.t} [${x.s.c.map(c=>c.id).join(", ")}]${x.bad.length?" (NOT VERIFIED: "+x.bad.join("; ")+")":""}`),
 `- Active medications: ${d.act}.${d.vis?" Most recent visit: "+d.vis.name+" on "+d.vis.date+".":""}`,
 ...(marks.length?["","HIGHLIGHTED TIMELINE RECORDS",...marks.map(x=>"- "+x)]:[]),
 "","A - ACTION LIST",...h.acts.map(a=>`[${a.done?"x":" "}] ${a.t}`),"",
 "S - SITUATION AWARENESS AND CONTINGENCY",h.cont||"(none entered)","","S - SYNTHESIS BY RECEIVER",...CHK.map((c,i)=>`[${h.chk[i]?"x":" "}] Read back: ${c}`),h.syn||"(receiver summary not entered)"].join("\n")}
function ho(){const h=hs(),d=hdata(),left=document.getElementById("left"),marks=(h.highlights||[]).map(id=>({id,t:handoverHighlightText(id)})).filter(x=>x.t);
 if(!h.sev)h.sev=d.abn.length?"Watcher":"Stable";
 if(!h.acts)h.acts=d.abn.map(r=>({t:`Recheck ${r.name} (latest ${r.value} ${r.unit} on ${r.date}, range ${r.lo}-${r.hi})`,done:false}));
 left.innerHTML=`<h2>Handover (I-PASS)</h2><p class="note">Draft prepared from the chart. The outgoing clinician must review and edit every part. Suggestions are not clinical advice.</p>
 <details class="hchart" open><summary><b>Timeline highlights</b> <span class="note">${marks.length} selected</span></summary><p class="note">${h.markMode?"Marking is on: click a timeline record to add or remove it from the handover.":"Turn on marking, then click the timeline records to call out for this handover."} Highlighted records are included in the copied or downloaded handover.</p>
 <p><button class="b" id="hmarkMode" aria-pressed="${!!h.markMode}">${h.markMode?"Stop marking":"Mark timeline records"}</button> <button class="b" id="hClear" ${marks.length?"":"disabled"}>Clear highlights</button></p>
 <div class="scroll">${tl()}</div>${marks.length?`<ul class="hmarks">${marks.map(x=>`<li>${esc(x.t)} <button class="b" data-hremove="${esc(x.id)}" aria-label="Remove highlight">Remove</button></li>`).join("")}</ul>`:""}</details>
 <h3>I: Illness severity</h3><select id="hsev" aria-label="Illness severity">${SEV.map(s=>`<option ${s===h.sev?"selected":""}>${s}</option>`).join("")}</select>
 <span class="note">Suggested from the chart: ${d.abn.length?"Watcher, because the latest "+d.abn.map(r=>r.name).join(", ")+" "+(d.abn.length>1?"are":"is")+" outside range":"Stable, no latest lab outside range"}. You decide.</span>
 <h3>P: Patient summary</h3><ul style="padding-left:18px;margin:0">${d.stm.map(x=>`<li>${x.s.t} ${x.s.c.map(c=>`<button class="chip" data-cite="${c.id}">${c.id}</button>`).join("")}${x.bad.length?`<span class="bad">Not verified: ${x.bad.join("; ")}.</span>`:""}</li>`).join("")}<li>Active medications: ${d.act}.${d.vis?` Most recent visit: ${d.vis.name} on ${d.vis.date}.`:""}</li></ul>
 <h3>A: Action list</h3><div id="acts">${h.acts.map((a,i)=>`<div class="act"><input type="checkbox" data-d="${i}" ${a.done?"checked":""} aria-label="Done"><input type="text" data-t="${i}" value="${esc(a.t)}" aria-label="Action ${i+1}"><button class="b" data-x="${i}" aria-label="Remove">x</button></div>`).join("")||'<p class="note">No suggested actions.</p>'}</div><button class="b" id="hadd">Add action</button>
 <h3>S: Situation awareness and contingency</h3><p class="note">Watch: ${d.abn.length?d.abn.map(r=>`${r.name} ${r.value} ${r.unit}`).join(", "):"no lab outside range at the latest result"}. Write "If ..., then ..." for the next shift.</p><textarea id="hcont" rows="3" aria-label="Situation awareness and contingency" placeholder="If ___, then ___.">${esc(h.cont)}</textarea>
 <h3>S: Synthesis by receiver</h3><p class="note">The incoming clinician reads back, then confirms:</p>${CHK.map((c,i)=>`<label class="act"><input type="checkbox" data-c="${i}" ${h.chk[i]?"checked":""}> ${c}</label>`).join("")}<textarea id="hsyn" rows="3" aria-label="Receiver summary" placeholder="Receiver's summary in their own words">${esc(h.syn)}</textarea>
 <p><button class="b" id="hcopy">Copy as text</button> <button class="b" id="hdl">Download .txt</button> <span class="note" id="hmsg"></span></p>`;
 wire();
 hmarkMode.onclick=()=>{h.markMode=!h.markMode;L("handover-mark-mode",h.markMode);render()};
 hClear.onclick=()=>{h.highlights=[];L("handover-clear-highlights");render()};
 left.querySelectorAll("[data-hremove]").forEach(e=>e.onclick=()=>{h.highlights=h.highlights.filter(id=>id!==e.dataset.hremove);L("handover-unhighlight",e.dataset.hremove);render()});
 hsev.onchange=()=>{h.sev=hsev.value;L("handover-severity",h.sev)};
 hcont.onchange=()=>{h.cont=hcont.value;L("handover-contingency")};hsyn.onchange=()=>{h.syn=hsyn.value;L("handover-synthesis")};
 left.querySelectorAll("[data-d]").forEach(e=>e.onchange=()=>{h.acts[+e.dataset.d].done=e.checked});
 left.querySelectorAll("[data-t]").forEach(e=>e.onchange=()=>{h.acts[+e.dataset.t].t=e.value});
 left.querySelectorAll("[data-x]").forEach(e=>e.onclick=()=>{h.acts.splice(+e.dataset.x,1);L("handover-remove");render()});
 left.querySelectorAll("[data-c]").forEach(e=>e.onchange=()=>{h.chk[+e.dataset.c]=e.checked;L("handover-readback",CHK[+e.dataset.c])});
 hadd.onclick=()=>{h.acts.push({t:"",done:false});L("handover-add");render()};
 left.querySelectorAll("[data-cite]").forEach(e=>e.onclick=()=>{L("citation",e.dataset.cite);pick(e.dataset.cite,true)});
 hcopy.onclick=()=>{L("handover-copy");(navigator.clipboard?navigator.clipboard.writeText(htext()):Promise.reject()).then(()=>hmsg.textContent="Copied.",()=>hmsg.textContent="Copy not available here. Use Download.")};
 hdl.onclick=()=>{L("handover-download");const u=URL.createObjectURL(new Blob([htext()],{type:"text/plain"})),a=document.createElement("a");a.href=u;a.download="handover-"+P.id+".txt";a.click()}}


// ---- Patient overview ----
function banner(){const el=document.getElementById("banner"),ev=R.filter(r=>r.type==="event"&&!isCond(r)).sort((a,b)=>a.date<b.date?-1:1),last=ev[ev.length-1],cd=R.filter(isCond).map(c=>c.name.replace("Condition: ","")),sh=P.social_history;
 el.innerHTML=`<details open><summary><b>${esc(P.name)}</b> · ${P.age||"age n/a"} years · ${P.sex==="F"?"female":P.sex==="M"?"male":"sex n/a"}${last?` · last encounter: ${esc(last.name)}, ${fmt(last.date)}`:""}</summary><div class="grid4">
 <div><h3>Conditions</h3>${cd.length?cd.map(esc).join("; "):"none recorded"}</div><div><h3>Allergies</h3>${(P.allergies||[]).length?P.allergies.map(esc).join("; "):"none recorded"}</div>
 <div><h3>Family history</h3>${(P.family_history||[]).map(esc).join("<br>")||"not recorded"}</div><div><h3>Social history</h3>${sh?[sh.smoking,"Alcohol: "+sh.alcohol,sh.living,sh.occupation].map(esc).join("<br>"):"not recorded"}</div>
 <div><h3>Last encounter</h3>${last?`${esc(last.name)}, ${fmt(last.date)}<br><b>${last.complaint?"Chief complaint":"Reason (from encounter)"}:</b> ${esc(last.complaint||last.note||"not recorded")}`:"none recorded"}</div></div>
 <p class="note">Family and social history are synthetic: the Synthea export did not include them.</p></details>`}
// ---- Annotations (kept in this browser only) ----
const AK="ptx-annotations-v1",KINDS=["Note","Concern","Question","To do","Ruled out"];let ANN=[];try{ANN=JSON.parse(localStorage.getItem(AK)||"[]")}catch(_){}
const saveAnn=()=>{try{localStorage.setItem(AK,JSON.stringify(ANN))}catch(_){}},anns=()=>ANN.filter(x=>x.pid===P.id),annDates=an=>{const r=an.ref&&by(an.ref);return r?[r.date,r.end||r.date]:[an.start,an.end]};
function ann(){const el=document.getElementById("annP"),AL=anns().sort((x,y)=>annDates(x)[0]<annDates(y)[0]?-1:1),opts=[];
 if(sel&&by(sel))opts.push(["rec","Selected record ("+sel+")"]);if(range)opts.push(["per","Selected period ("+fmt(iso(range[0]))+" to "+fmt(iso(range[1]))+")"]);opts.push(["all","Whole chart"]);
 el.innerHTML=`<h2>Annotations</h2><p class="note">Your own comments, saved in this browser only. They are not part of the record.</p><div class="annf"><select id="anW" aria-label="Attach to">${opts.map(o=>`<option value="${o[0]}">${esc(o[1])}</option>`).join("")}</select><select id="anK" aria-label="Kind">${KINDS.map(k=>`<option>${k}</option>`).join("")}</select><textarea id="anT" rows="2" aria-label="Annotation text" placeholder="Write an annotation"></textarea><button class="b" id="anAdd">Add annotation</button></div>
 <ul class="anl">${AL.map(an=>{const d=annDates(an);return`<li><button class="dt" data-go="${an.id}">${fmt(d[0])}${d[1]!==d[0]?" to "+fmt(d[1]):""}</button> <b>${esc(an.kind)}</b>${an.ref?" on "+esc(an.ref):""}: ${esc(an.text)} <button class="b" data-del="${an.id}" aria-label="Delete annotation">Delete</button></li>`}).join("")||'<li class="note">No annotations for this patient yet.</li>'}</ul>${AL.length?'<button class="b" id="anExp">Download annotations (JSON)</button>':""}`;
 document.getElementById("anAdd").onclick=()=>{const t=document.getElementById("anT").value.trim();if(!t)return;const w=document.getElementById("anW").value,rc=w==="rec"?by(sel):null,an={id:"a"+Date.now().toString(36)+Math.random().toString(36).slice(2,5),pid:P.id,kind:document.getElementById("anK").value,text:t,ref:rc?sel:null,start:w==="per"?iso(range[0]):rc?rc.date:TODAY,end:w==="per"?iso(range[1]):rc?(rc.end||rc.date):TODAY,at:new Date().toISOString()};ANN.push(an);saveAnn();L("annotate",an.kind);render()};
 el.querySelectorAll("[data-del]").forEach(b=>b.onclick=()=>{ANN=ANN.filter(x=>x.id!==b.dataset.del);saveAnn();L("annotation-delete");render()});
 el.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>pick("ann:"+b.dataset.go));
 const ex=document.getElementById("anExp");if(ex)ex.onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(anns(),null,1)],{type:"application/json"})),a=document.createElement("a");a.href=u;a.download="annotations-"+P.id+".json";a.click()}}
// ---- Disease chronology (built from the records, no AI) ----
let cf={cond:true,ep:true,visit:true,note:true,ann:true,med:false};const EPL=["Creatinine","Potassium","Sodium","Glucose","Urea nitrogen","Hemoglobin","White blood cell count","Hemoglobin A1c"];
function episodes(){const eps=[];EPL.forEach(nm=>{const Ls=R.filter(r=>r.type==="lab"&&r.name===nm&&hasR(r)).sort((a,b)=>a.date<b.date?-1:1);let run=[],mine=[];
 const end=nx=>{if(!run.length)return;const hi=run.some(r=>r.value>r.hi),pk=run.reduce((p,r)=>(hi?r.value>p.value:r.value<p.value)?r:p);const dev=hi?(pk.value-pk.hi)/pk.hi:(pk.lo-pk.value)/pk.lo;if(run.length>=2||dev>=.1)mine.push({nm,hi,start:run[0].date,pk,n:run.length,all:run.length===Ls.length,back:nx?nx.date:null});run=[]};
 Ls.forEach(r=>out(r)?run.push(r):end(r));end(null);eps.push(...mine.slice(-8))});return eps}
function chron(){const E=[];
 if(cf.cond)R.filter(isCond).forEach(c=>E.push({d:c.date,t:"condition",x:c.name.replace("Condition: ","")+" (on record from the start)",id:c.id}));
 if(cf.ep)episodes().forEach(e=>E.push({d:e.start,t:"episode",x:`${e.nm} ${e.all?"outside range at every result":(e.hi?"above range":"below range")}${e.all?"":` from ${fmt(e.start)}, ${e.hi?"peak":"lowest"} ${e.pk.value} ${e.pk.unit} on ${fmt(e.pk.date)}`}; ${e.back?"back in range on "+fmt(e.back):"still outside range at the last result"} (${e.n} result${e.n>1?"s":""})`,id:e.pk.id}));
 if(cf.visit)R.filter(r=>r.type==="event"&&!isCond(r)).forEach(v=>E.push({d:v.date,t:"visit",x:`${v.name}: ${v.complaint||v.note||""}`,id:v.id}));
 if(cf.note)R.filter(r=>r.type==="note").forEach(v=>E.push({d:v.date,t:"note",x:`${v.name} (${v.author})`,id:v.id}));
 if(cf.med)R.filter(r=>r.type==="med").forEach(m=>{E.push({d:m.date,t:"medication",x:`Started ${m.name} ${m.dose}`,id:m.id});if(m.end)E.push({d:m.end,t:"medication",x:`Stopped ${m.name}`,id:m.id})});
 if(cf.ann)anns().forEach(an=>E.push({d:annDates(an)[0],t:"annotation",x:`${an.kind}: ${an.text}`,id:"ann:"+an.id}));
 return E.sort((a,b)=>a.d<b.d?-1:a.d>b.d?1:0)}
function course(){const left=document.getElementById("left"),E=chron();let mo="";
 left.innerHTML=`<h2>Disease chronology</h2><div class="pt">Show: ${Object.keys(cf).map(k=>`<label><input type="checkbox" data-f="${k}" ${cf[k]?"checked":""}> ${k==="ep"?"episodes":k==="ann"?"annotations":k==="cond"?"conditions":k==="visit"?"visits":k==="note"?"notes":"medications"}</label>`).join(" &nbsp; ")}</div><div id="chr">`+
 (E.length?E.map(e=>{const m=new Date(e.d+"T00:00:00Z").toLocaleDateString("en-GB",{month:"long",year:"numeric",timeZone:"UTC"}),hd=m!==mo?`<h3>${m}</h3>`:"";mo=m;return hd+`<div class="chr"><button class="dt" data-id="${esc(e.id)}">${fmt(e.d)}</button><span class="bd">${e.t}</span> ${esc(e.x)}</div>`}).join(""):'<p class="note">Nothing to show with these filters.</p>')+"</div>";
 left.querySelectorAll("[data-f]").forEach(c=>c.onchange=()=>{cf[c.dataset.f]=c.checked;render()});
 left.querySelectorAll("#chr .dt").forEach(b=>b.onclick=()=>{L("chronology",b.dataset.id);pick(b.dataset.id)})}
// ---- Belief network view ----
let BNO={},bnAsOf=null,bnT=null,BNP=null;
function bnv(){const left=document.getElementById("left");BNP=BNP||bnInfer(BN_MODEL,{});
 const last=R.reduce((m,r)=>r.date>m?r.date:m,"0000"),d=bnAsOf||(range?iso(range[1]):last),o=BNO[P.id]||(BNO[P.id]={}),be=bnEvidence(R,d),auto=be.ev,why=be.why,ev=Object.assign({},auto);
 Object.keys(o).forEach(k=>{if(o[k]===null)delete ev[k];else ev[k]=o[k]});
 const post=bnInfer(BN_MODEL,ev),tg=bnT||"aki",nm=id=>BN_MODEL.nodes.find(n=>n.id===id).label;
 const dr=Object.keys(ev).filter(k=>k!==tg).map(k=>{const e2=Object.assign({},ev);delete e2[k];return{k,dl:post[tg]-bnInfer(BN_MODEL,e2)[tg]}}).filter(x=>Math.abs(x.dl)>=.005).sort((a,b)=>Math.abs(b.dl)-Math.abs(a.dl)).slice(0,5);
 const mon=n=>{const set=n.id in ev,src=n.id in o?(o[n.id]===null?"Set to unknown by you.":"Set by you."):(why[n.id]||""),pc=Math.round(post[n.id]*100),pp=Math.round(BNP[n.id]*100);
  return`<div class="mon"><label for="b_${n.id}">${esc(n.label)}</label><div class="bar" role="img" aria-label="${esc(n.label)} ${pc} percent"><i style="width:${pc}%"></i><b style="left:${pp}%" title="prior ${pp}%"></b></div><span class="pc">${pc}%</span><select id="b_${n.id}" data-n="${n.id}"><option value="auto">Chart</option><option value="1">Yes</option><option value="0">No</option><option value="u">Unknown</option></select><div class="note">${set?"Evidence: "+(ev[n.id]?"yes":"no")+". ":"Not observed. "}${esc(src)}</div></div>`};
 const grp=(g,t)=>`<h3>${t}</h3>`+BN_MODEL.nodes.filter(n=>n.group===g).map(mon).join("");
 left.innerHTML=`<h2>Belief network (illustrative)</h2><p class="amb" style="display:block">${esc(BN_MODEL.note)}</p><p><label>Evidence as of <input type="date" id="bnD" value="${d}"></label> <button class="b" id="bnR">Reset my changes</button></p>
 <div class="qry"><label>How likely is <select id="bnT">${BN_MODEL.nodes.map(n=>`<option value="${n.id}"${n.id===tg?" selected":""}>${esc(n.label)}</option>`).join("")}</select> ?</label>
 <p><b>${Math.round(post[tg]*100)}%</b> with the evidence below (${Math.round(BNP[tg]*100)}% with none). ${dr.length?"Biggest influences: "+dr.map(x=>`${esc(nm(x.k))} ${x.dl>0?"raises":"lowers"} it by ${Math.round(Math.abs(x.dl)*100)} points`).join("; ")+".":"No single piece of evidence moves it by more than half a point."}</p></div>
 ${grp("risk","Conditions and drugs")}${grp("problem","Possible problems (inferred)")}${grp("finding","Test findings")}<p class="note">Bar = probability now. Tick = probability with no evidence. To ask "what if", set Yes or No (overrides the chart) or Unknown (removes it).</p>`;
 left.querySelectorAll("select[data-n]").forEach(s=>{const k=s.dataset.n;s.value=k in o?(o[k]===null?"u":o[k]?"1":"0"):"auto";s.onchange=()=>{if(s.value==="auto")delete o[k];else o[k]=s.value==="u"?null:s.value==="1";L("bn-override",k+"="+s.value);render()}});
 document.getElementById("bnD").onchange=e=>{bnAsOf=e.target.value||null;render()};document.getElementById("bnT").onchange=e=>{bnT=e.target.value;render()};document.getElementById("bnR").onclick=()=>{BNO[P.id]={};bnAsOf=null;render()}}

PATIENTS.forEach((p,i)=>psel.add(new Option(p.name+(nl(p)<8?" (sparse labs)":""),i)));
psel.onchange=()=>{loadPatient(+psel.value);L("patient",P.id);render()};
// ---- Study mode: counterbalanced tasks, timer, logging ----
const taskEl=()=>document.getElementById("task");
const POOL=PATIENTS.map((p,i)=>p.questions&&p.questions.length?i:-1).filter(i=>i>=0);
function stSteps(o){const c=o==="A"?[[POOL[0],"T"],[POOL[1],"L"]]:[[POOL[0],"L"],[POOL[1],"T"]],s=[];c.forEach(([pi,v],pn)=>{for(let q=0;q<(v==="T"?5:4);q++)s.push({pi,v,q,pn})});return s}
function setup(){taskEl().style.display="";if(POOL.length<2){taskEl().innerHTML=`<h2>Study mode</h2><p class="pt">Study mode needs at least two patients with study questions, and dataset v2 has none. Add a \`questions\` list to two patients (see tools/add_questions.py) to use it.</p><button class="b" id="cx">Close</button>`;document.getElementById("cx").onclick=()=>{taskEl().style.display="none"};return}taskEl().innerHTML=`<h2>Study mode</h2><p class="pt">Order A: first study patient on the timeline, then the second on the list. Order B: the reverse. Study patients: ${POOL.map(i=>PATIENTS[i].name).join(", ")}.</p>
 <label>Participant ID <input id="pid" size="8"></label> <label>Order <select id="ord"><option>A</option><option>B</option></select></label><p><button class="b" id="go">Start</button> <button class="b" id="cx">Cancel</button></p>`;
 go.onclick=()=>{const pid=document.getElementById("pid").value.trim()||"anon";study={pid,order:ord.value,steps:stSteps(ord.value),i:0,intro:true};seed=true;L("study-start",study.order);enter()};
 cx.onclick=()=>{taskEl().style.display="none"}}
function enter(){const s=study.steps[study.i];if(!s)return card();loadPatient(s.pi);view=s.v;render();card()}
function card(){const t=taskEl();t.style.display="";
 if(study.i>=study.steps.length){t.innerHTML="<h2>Study complete</h2><p>Thank you. Please download the log using the button at the top and send it to the researcher.</p>";L("study-end");return}
 const s=study.steps[study.i];
 if(study.intro){t.innerHTML=`<h2>Part ${s.pn+1} of 2</h2><p>You will now use the <b>${s.v==="T"?"timeline view":"list view"}</b> for ${P.name}. Answer each question as quickly and accurately as you can.</p><button class="b" id="go">Start</button>`;
  go.onclick=()=>{study.intro=false;study.t0=Date.now();L("part-start",s.v);card()};return}
 const q=s.q<4?P.questions[s.q].q:"Read the summary on the right. Which statements, if any, do not match the record? Type their numbers, or \"none\".";
 t.innerHTML=`<h2>Question ${s.q+1} of ${s.v==="T"?5:4}</h2><p>${q}</p><input id="ans" style="width:100%;padding:6px" autofocus><p><button class="b" id="sub">Submit</button></p>`;
 sub.onclick=()=>{const a=ans.value.trim();if(!a)return;const g=s.q<4?[].concat(P.questions[s.q].a).join(", "):String(P.summary.filter(x=>seed||!x.seeded).findIndex(x=>x.seeded)+1);
  L("answer",[s.q+1,a,g,((Date.now()-study.t0)/1000).toFixed(1)+"s"].join(" | "));
  study.i++;const n=study.steps[study.i];study.t0=Date.now();
  if(!n||n.pn!==s.pn)qnr(s,()=>{if(n)study.intro=true;enter()});else enter()}}

// ---- Questionnaires: raw NASA-TLX (6 sliders, 0-100) and SUS (10 items, 1-5) ----
const TLX=[["Mental demand","How mentally demanding was the task?","Very low","Very high"],["Physical demand","How physically demanding was the task?","Very low","Very high"],
 ["Temporal demand","How hurried or rushed was the pace of the task?","Very low","Very high"],["Performance","How successful were you in doing what you were asked to do?","Perfect","Failure"],
 ["Effort","How hard did you have to work to reach your level of performance?","Very low","Very high"],["Frustration","How insecure, discouraged, irritated, stressed or annoyed were you?","Very low","Very high"]];
const SUS=["I think that I would like to use this system frequently.","I found the system unnecessarily complex.","I thought the system was easy to use.","I think that I would need the support of a technical person to be able to use this system.","I found the various functions in this system were well integrated.","I thought there was too much inconsistency in this system.","I would imagine that most people would learn to use this system very quickly.","I found the system very cumbersome to use.","I felt very confident using the system.","I needed to learn a lot of things before I could get going with this system."];
function qnr(s,done){const t=taskEl(),c=s.v==="T"?"timeline":"list view";
 t.innerHTML=`<h2>Workload: ${c}</h2><p class="pt">Think about the task you just finished with the ${c}. Move every slider, even if it stays in the middle.</p><div style="max-height:60vh;overflow:auto">${TLX.map((x,i)=>`<p style="margin:10px 0 2px">${x[1]}</p><input type="range" min="0" max="100" step="5" value="50" style="width:100%" aria-label="${x[0]}"><div class="pt" style="display:flex;justify-content:space-between"><span>${x[2]}</span><span>${x[3]}</span></div>`).join("")}</div><p><button class="b" id="nx" disabled>Next</button></p>`;
 const sl=[...t.querySelectorAll("input[type=range]")],nx=document.getElementById("nx");
 sl.forEach(e=>e.oninput=()=>{e.touched=true;nx.disabled=!sl.every(x=>x.touched)});
 nx.onclick=()=>{const v=sl.map(e=>+e.value);L("tlx",TLX.map((x,i)=>x[0]+"="+v[i]).join("; ")+"; raw="+(v.reduce((p,q)=>p+q,0)/6).toFixed(1));sus(done)}}
function sus(done){const t=taskEl();
 t.innerHTML=`<h2>Usability</h2><p class="pt">Rate each statement about the system you just used: 1 = strongly disagree, 5 = strongly agree.</p><div style="max-height:60vh;overflow:auto">${SUS.map((q,i)=>`<p style="margin:10px 0 2px">${i+1}. ${q}</p><div>${[1,2,3,4,5].map(n=>`<label style="margin-right:10px"><input type="radio" name="s${i}" value="${n}"> ${n}</label>`).join("")}</div>`).join("")}</div><p><button class="b" id="sb" disabled>Submit</button></p>`;
 const rs=[...t.querySelectorAll("input[type=radio]")],sb=document.getElementById("sb");
 rs.forEach(e=>e.onchange=()=>{sb.disabled=!SUS.every((_,i)=>rs.some(r=>r.name==="s"+i&&r.checked))});
 sb.onclick=()=>{const v=SUS.map((_,i)=>+rs.find(r=>r.name==="s"+i&&r.checked).value);L("sus",v.join(",")+"; score="+v.reduce((p,q,i)=>p+(i%2===0?q-1:5-q),0)*2.5);done()}}
stBtn.onclick=()=>{study?card():setup()};
render();

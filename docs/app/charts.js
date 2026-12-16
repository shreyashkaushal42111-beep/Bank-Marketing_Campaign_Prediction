function renderChart(parent,header,rows,question,sql){
 if(!rows || rows.length<2 || header.length<2 || /no chart|no graph|table only/i.test(question))return;
 const scatter=/scatter|relationship|correlation|\bvs\b|versus/i.test(question)&&rows.every(r=>Number.isFinite(r[0]))&&!/group by/i.test(sql);
 const line=/\bperiod\b/i.test(sql)||/^(?:\d{4}-\d\d)/.test(String(rows[0][0]))||/line (chart|graph)/i.test(question);
 if(!scatter&&!line&&!/group by/i.test(sql)&&!/graph|chart|plot|visual|ग्राफ|चार्ट/i.test(question))return;
 const cols=header.map((h,i)=>i).filter(i=>i&&rows.some(r=>Number.isFinite(r[i])));
 if(!cols.length)return;
 const box=document.createElement("section");box.className="visual";
 const fmt=v=>v.toLocaleString("en-US",{maximumFractionDigits:3});
 const node=(name,attrs={},text="")=>{
   const el=document.createElementNS("http://www.w3.org/2000/svg",name);
   for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
   el.textContent=text;return el;
 };
 const label=v=>String(v??"Missing").slice(0,19);
 for(const i of cols.slice(0,3)){
   const data=rows.filter(r=>Number.isFinite(r[i])&&(!line||r[0]!=null));
   if(!data.length)continue;
   const title=document.createElement("strong");
   title.textContent=header[i].replaceAll("_"," ").replaceAll('"','').replace(/pct$/,"(%)")+" by "+header[0].replaceAll("_"," ");
   box.append(title);
   const vals=data.map(r=>r[i]),min=Math.min(0,...vals),max=Math.max(0,...vals),range=max-min||1;
   const h=scatter||line?246:data.length*28+20;
   const svg=node("svg",{viewBox:"0 0 560 "+h,role:"img","aria-label":title.textContent});
   const add=(...args)=>{const child=node(...args);svg.append(child);return child};
   if(scatter||line){
     const xs=data.map((r,j)=>scatter?r[0]:j),lo=Math.min(...xs),hi=Math.max(...xs);
     const x=j=>78+456*(xs[j]-lo)/(hi-lo||1),y=j=>196-174*(vals[j]-min)/range;
     for(let n=0;n<=4;n++){
        const yy=196-174*n/4;
        add("line",{x1:76,x2:535,y1:yy,y2:yy,stroke:"#d8e6e3"});
        add("text",{x:69,y:yy+4,"text-anchor":"end"},fmt(min+n*range/4));
     }
     if(line&&!scatter)add("polyline",{points:data.map((_,j)=>x(j)+","+y(j)).join(" "),stroke:"#007c71",fill:"none","stroke-width":3});
     data.forEach((r,j)=>add("circle",{cx:x(j),cy:y(j),r:4,fill:"#007c71",opacity:.8}).append(node("title",{},label(r[0])+" · "+fmt(r[i]))));
     add("text",{x:76,y:222},scatter?fmt(lo):label(data[0][0]));
     add("text",{x:535,y:222,"text-anchor":"end"},scatter?fmt(hi):label(data.at(-1)[0]));
   }else{
     const x=v=>155+310*(v-min)/range;
     add("line",{x1:x(0),x2:x(0),y1:4,y2:h-6,stroke:"#97b6b3"});
     data.forEach((r,j)=>{
       const y=10+j*28;
       add("text",{x:145,y:y+13,"text-anchor":"end"},label(r[0]));
       add("rect",{x:Math.min(x(0),x(r[i])),y,width:Math.abs(x(r[i])-x(0)),height:17,rx:3,fill:r[i]<0?"#b75735":"#007c71"});
       add("text",{x:550,y:y+13,"text-anchor":"end"},fmt(r[i]));
     });
   }
   box.append(svg);
 }
 if(box.childElementCount)parent.append(box);
}

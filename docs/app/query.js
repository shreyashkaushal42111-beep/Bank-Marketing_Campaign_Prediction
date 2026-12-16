importScripts("https://cdn.jsdelivr.net/npm/sql.js@1.13.0/dist/sql-wasm.js");
let db;
self.onmessage=async({data:{table,sql,id,question=""}})=>{
 try{
 if(table){
 const SQL=await initSqlJs({locateFile:f=>"https://cdn.jsdelivr.net/npm/sql.js@1.13.0/dist/"+f});
 db=new SQL.Database();
 const columns=table.columns.map(c=>'"'+c.replaceAll('"','""')+'"');
 db.run("CREATE TABLE customers ("+columns.join(",")+")");
 db.run("BEGIN");
 const insert=db.prepare("INSERT INTO customers VALUES ("+columns.map(()=>"?").join(",")+")");
 for(const row of table.data)insert.run(row);
 insert.free();db.run("COMMIT");db.run("PRAGMA query_only=ON");
 postMessage({ready:true});return;
 }
 if(!db||!/^select\b/i.test(sql)||!(/\bfrom\s+["`]?customers\b/i.test(sql))||sql.length>2400||/;|--|\/\*|\b(pragma|attach|recursive|sqlite_\w+|load_extension|randomblob|zeroblob|printf|format|group_concat|replace|json_group_array|writefile|readfile)\b/i.test(sql))throw Error("Use a single SELECT from customers");
 const stmt=db.prepare(sql);
 try{
 const header=stmt.getColumnNames();
 const rows=[];
 const correlation=/\b(correlation|pearson)\b/i.test(question)&&header.length===2;
 let n=0,mx=0,my=0,vx=0,vy=0,cov=0;
 while(stmt.step()){
   const row=stmt.get();
   if(rows.length<51)rows.push(row);
   if(!correlation){if(rows.length===51)break;continue}
   const [x,y]=row;
   if(!Number.isFinite(x)||!Number.isFinite(y))continue;
   n++;const dx=x-mx,dy=y-my;
   mx+=dx/n;my+=dy/n;vx+=dx*(x-mx);vy+=dy*(y-my);cov+=dx*(y-my);
 }
 const fmt=v=>v==null?"N/A":typeof v==="number"?v.toLocaleString("en-US",{maximumFractionDigits:4}):String(v).slice(0,160);
 let result=rows.length?[header.join(" | "),...rows.slice(0,50).map(row=>row.map(fmt).join(" | "))].join("\n"):"No matching rows.";
 if(rows.length===1 && header.length===1){
   const agg=sql.match(/^select\s+(avg|sum|count|min|max)\s*\(\s*["']?([\w*]+)["']?\s*\)\s*(?:as\s+\w+\s+)?from\b/i);
   const terms={avg:"average",sum:"total",count:"count of",min:"minimum",max:"maximum"};
   const label=agg?terms[agg[1].toLowerCase()]+" "+(agg[2]==="*"?"rows":agg[2].replaceAll("_"," ")):"result";
   result=rows[0][0]===null?"No matching value was found.":"The "+label+" is "+fmt(rows[0][0])+".";
 }
 if(correlation)result=(n>1&&vx>0&&vy>0?"Pearson correlation = "+fmt(cov/Math.sqrt(vx*vy))+" across "+n+" complete pairs.":"Correlation requires at least two complete pairs and variation in both columns.")+"\n"+result;
 postMessage({id,header,rows:rows.slice(0,50),truncated:rows.length>50,answer:result+(rows.length>50?"\nShowing first 50 rows.":"")+"\n\nCalculation\n"+sql});
 }finally{stmt.free()}
 }catch(err){postMessage({id,error:err.message.slice(0,180)})}
};


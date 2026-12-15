const fs=require("fs"), predict=require("./docs/predict.js"), m=require("./docs/model.json");
const [header,...rows]=fs.readFileSync("bank.csv","utf8").trim().split(/\r?\n/);
const expected=require("./expected.json");
const errors=rows.map((line,i)=>{
 const values=line.split(",");
 const row=Object.fromEntries(header.split(",").map((key,j)=>[key,values[j]]));
 return Math.abs(predict(m,row)-expected[i]);
});
console.log(rows.length,Math.max(...errors));
if(!(Math.max(...errors)<1e-10)) process.exit(1);

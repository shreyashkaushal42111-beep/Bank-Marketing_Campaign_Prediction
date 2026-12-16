const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const {DatabaseSync}=require("node:sqlite");
const ctx={self:{}};
vm.runInNewContext(fs.readFileSync("docs/app/analyst.js","utf8"),ctx);
const schema='customers ("age" NUMBER, "balance" NUMBER, "job" TEXT, "model_score" NUMBER, "deposit" TEXT, "date" TEXT, "city" TEXT, "revenue" NUMBER, "loan" TEXT)';
const db=new DatabaseSync(":memory:");
db.exec("CREATE TABLE customers(age,balance,job,model_score,deposit,date,city,revenue,loan)");
const ins=db.prepare("INSERT INTO customers VALUES(?,?,?,?,?,?,?,?,?)");
ins.run(36,7843,"technician",.417,"no","2025-01-01","Pune",900,"no");
ins.run(51,12641,"management",.871,"yes","2025-01-31","Delhi",300,"no");
ins.run(29,932,"designer",.435,"yes","2025-02-02","Pune",150,"yes");
function plan(q){const a=ctx.interpret(q,schema);return ctx.fastPlan(a.normalized,schema)||a.sql}
const examples=[
 "What is the average balance of customers older than 30?",
 "Compare average balance by job for customers aged above 30",
 "average balance by job where age > 30 and loan = no",
 "Show monthly total revenue as a line graph",
 "top 2 cities by total revenue",
 "show conversion rate and average balance by job",
 "Top 2 jobs by average balance",
 "show a scatter plot of age vs balance",
 "age 30 se zyada average balance by job",
 "हर नौकरी के अनुसार औसत बैलेंस दिखाओ",
 "average score by job",
 "count customers by city",
 "correlation between age and balance",
 "average balance by job for age > 30 and score > 50%",
 "average balance by job for customers with no loan",
 "monthly revenue trend",
 "job wise average balance chart"
];


const expected=[
 [[10242]],
 [["management",12641],["technician",7843]],
 [["management",12641],["technician",7843]],
 [["2025-01",1200],["2025-02",150]],
 [["Pune",1050],["Delhi",300]],
 [["designer",100,932],["management",100,12641],["technician",0,7843]],
 [["management",12641],["technician",7843]],
 [[36,7843],[51,12641],[29,932]],
 [["management",12641],["technician",7843]],
 [["management",12641],["technician",7843],["designer",932]],
 [["management",.871],["designer",.435],["technician",.417]],
 [["Pune",2],["Delhi",1]],
 [[36,7843],[51,12641],[29,932]],
 [["management",12641]],
 [["management",12641],["technician",7843]],
 [["2025-01",1200],["2025-02",150]],
 [["management",12641],["technician",7843],["designer",932]]
];
for(const [i,q] of examples.entries()){
 const sql=plan(q);assert.ok(sql,q);
 assert.deepEqual(db.prepare(sql).all().map(Object.values),expected[i],q)
}
assert.equal(plan("average balance by job except designers"),undefined);
const start=performance.now();
for(let i=0;i<100;i++)for(const q of examples)db.prepare(plan(q)).all();
console.log(examples.length+" cases passed. Mean milliseconds per plan and SQLite execution on 3 rows:",(performance.now()-start)/1700);
for(const [q,expected] of [
 ["monthly revenue growth",[["2025-01",1200,null],["2025-02",150,-87.5]]],
 ["top 2 cities by total revenue with at least 2 customers",[["Pune",1050]]]
]){
 const sql=plan(q);assert.ok(sql,q);
 assert.deepEqual(db.prepare(sql).all().map(Object.values),expected,q);
}

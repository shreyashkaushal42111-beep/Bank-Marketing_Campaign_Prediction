const vm=require("node:vm"),assert=require("node:assert/strict");
const env={self:{}};
vm.runInNewContext(require("node:fs").readFileSync("docs/app/analyst.js","utf8"),env);
const schema='customers ("age" NUMBER, "model_score" NUMBER, "balance" NUMBER, "revenue" NUMBER)';
for(const q of ["सभी ग्राहकों की औसत उम्र क्या है?","What is the average age?","sabhi customers ki average umar kya hai?"])
 assert.equal(env.interpret(q,schema).sql,'SELECT AVG("age") FROM customers');
assert.equal(env.interpret("कुल राजस्व",schema).sql,'SELECT SUM("revenue") FROM customers');
assert.equal(env.interpret("What is the average balance of customers older than 30?",schema).sql,undefined);
console.log("Language checks passed");

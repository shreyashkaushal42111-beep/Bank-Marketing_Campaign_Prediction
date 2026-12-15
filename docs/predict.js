function predict(m,row) {
  const x=m.num.map((key,i)=>(Number(row[key])-m.mean[i])/m.scale[i]);
  for(const [key,values] of Object.entries(m.cat))
    for(const value of values) x.push(Number(row[key]===value));
  let logit=m.bias;
  for(const tree of m.trees){
    let n=tree[0];
    while(n.length>1) n=tree[x[n[0]]<=n[1]?n[2]:n[3]];
    logit+=n[0];
  }
  return 1/(1+Math.exp(-logit));
}
if(typeof module!=="undefined") module.exports=predict;

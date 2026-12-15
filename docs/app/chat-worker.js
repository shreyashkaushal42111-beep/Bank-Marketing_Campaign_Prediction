let bot,history=[{role:"system",content:"You explain a bank campaign model. Reply briefly. Historical gradient boosting test: 2233 rows, ROC AUC 0.727, overall subscription 47.4%, top fifth 83%, lift 1.75. Top features: previous campaign outcome, age, housing loan. You cannot see uploaded records. Do not invent statistics."}];
self.onmessage=async ({data:q})=>{
 const show=text=>postMessage({text}); try{
 if(!bot){
 show("Loading the language model…");
 const {pipeline,env}=await import("https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.2");
 env.allowLocalModels=false;
 bot=await pipeline("text-generation","onnx-community/Qwen2.5-0.5B-Instruct",{device:"wasm",dtype:"q4",progress_callback:p=>{if(p.status==="progress")show("Loading "+p.file+" "+Math.round(p.progress)+"%")}})
 }
 show("Generating…");const msg={role:"user",content:q};
 const res=await bot([history[0],...history.slice(1).slice(-4),msg],{max_new_tokens:72,do_sample:false});
 const reply=res[0].generated_text.at(-1);show(reply.content);history.push(msg,reply);
 }catch(err){show("Model unavailable. Use Ask AI inside the app for instant campaign answers. "+err.message)}
 finally{postMessage({done:true})}
};

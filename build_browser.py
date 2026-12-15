import json
from pathlib import Path
import pandas as pd
from campaign import evaluate
d=Path("docs/app")
data=pd.read_csv("bank.csv")
(d/"bank.csv").write_bytes(Path("bank.csv").read_bytes())
(d/"model.json").write_bytes(Path("docs/model.json").read_bytes())
_,winner,scores,metrics,ranks,effects=evaluate(data)
(d/"report.json").write_text(json.dumps([winner,scores,metrics,ranks.to_dict("list"),effects.to_dict()]))
(d/"new_customers.csv").write_bytes(Path("new_customers.csv").read_bytes())
s=Path("intelligence.py").read_text(encoding="utf-8-sig").replace("from sklearn.feature_extraction.text import TfidfVectorizer","").replace("from sklearn.metrics import","from campaign import")
s=s[:s.index("    matrix = Tfidf")] + r"""
    import re
    words=set(re.findall(r"\w+",question.lower()))-set("hai kya ka ki ke the what is how a about".split())
    hits=[len(words.intersection(text.split())) for text,_ in responses]
    if max(hits):
        return responses[hits.index(max(hits))][1]
    return "Try asking about conversion, lift, important features or model performance."
""" + s[s.index("def review_batch"):]
(d/"intelligence.py").write_text(s,encoding="utf8")
s=Path("lab.py").read_text(encoding="utf-8-sig")
s=s[:s.index("    mode = st.radio")]+"""
    st.caption("Ask about lift, conversion, features or model performance. For free-form answers open AI chat at the bottom right.")
    messages=st.session_state.setdefault("messages",[])
    if st.button("Clear conversation"):
        messages.clear()
    for role,text in messages:
        st.chat_message(role).text(text)
    q=st.chat_input("Top leads ka conversion kitna hai?")
    if q:
        reply=answer(q,ranks,pct,effects,metrics,winner)
        st.chat_message("user").text(q)
        st.chat_message("assistant").text(reply)
        messages.extend([("user",q),("assistant",reply)])
""" +s[s.index("with upload:"):]
s=s.replace("if file:",'if file or st.checkbox("Try the sample CSV"):\n        if not file: file="new_customers.csv"')
(d/"lab.py").write_text(s,encoding="utf8")



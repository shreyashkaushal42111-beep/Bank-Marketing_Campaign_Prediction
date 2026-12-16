import os
from hashlib import sha256
from intelligence import score, explain, answer, review_batch
os.environ.setdefault("OMP_NUM_THREADS", "2")
import streamlit as st
import pandas as pd
from campaign import evaluate, FEATURES, NUM, CAT

st.set_page_config(page_title="Campaign Lab", layout="wide")
from dashboard import style_app, filter_panel, chart_panel, apply_marks, analyze
style_app()


@st.cache_resource
def train():
    data = pd.read_csv("bank.csv")
    return data, evaluate(data)


data, (model, winner, scores, metrics, ranks, effects) = train()
upload, single, plan, audit, chat = st.tabs(["CSV dashboard", "New customer", "Outreach budget", "Model report", "Ask AI"])
with plan:
    pct = st.slider("Share of customers to contact (%)", 5, 100, 20, 5)
    top = ranks.head(round(len(ranks)*pct/100))
    rate = top.deposit.mean()
    base = ranks.deposit.mean()
    for col, (label, value) in zip(st.columns(4), [
        ("Customers", len(top)), ("Historical subscribers", int(top.deposit.sum())),
        ("Subscription rate", f"{rate:.1%}"), ("Lift vs overall", f"{rate/base:.2f}×")]):
        col.metric(label, value)
    st.subheader("Share of all subscribers reached")
    curve = pd.DataFrame({"Ranked": ranks.deposit.cumsum().values/ranks.deposit.sum(),
                          "Random": range(1,len(ranks)+1)})
    curve["Random"] /= len(ranks)
    curve.index = (curve.Random * 100).rename('Contacted')
    st.line_chart(curve, x_label="Customers contacted (%)", y_label="Fraction reached", color=["#008578","#94a3b8"])
    st.caption(f"Historical test sample of {len(ranks):,} customers • {base:.1%} subscribed. Rankings do not measure the causal effect of calling.")
def show_explanation(row):
    fingerprint=sha256(repr(tuple(row[k] for k in FEATURES)).encode()).hexdigest()
    cache=st.session_state.setdefault("explanation_cache",{})
    if fingerprint not in cache:
        if len(cache)>=12:
            cache.pop(next(iter(cache)))
        cache[fingerprint]=explain(model,row,data)
    base_score,changes=cache[fingerprint]
    st.metric("Subscription score", f"{row.model_score:.1%}")
    st.caption(f"Estimated Shapley contributions in percentage points relative to a {base_score:.1%} background score. These explain model behavior, not causation.")
    st.bar_chart((100*changes).sort_values().rename("Points"), horizontal=True)


with single:
    st.subheader("Score a new customer")
    st.caption("Enter details from before the call. Use −1 for days since contact if never contacted. Scores reflect the historical sample.")
    with st.form("customer"):
        cols = st.columns(3)
        row = {}
        for i, key in enumerate(NUM):
            row[key] = cols[i%3].number_input(dict(age="Age", balance="Balance", pdays="Days since prior contact", previous="Previous contacts")[key], value=[36,7843,-1,0][i])
        for i,key in enumerate(CAT):
            options = sorted(data[key].unique())
            default = ["technician","single","secondary","no","yes","no","unknown"][i]
            row[key] = cols[(i+4)%3].selectbox("Previous outcome" if key=="poutcome" else key.title(),options,index=options.index(default))
        submit = st.form_submit_button("Predict and explain", type="primary")
    if submit:
        try:
            result, unusual = score(pd.DataFrame([row]),model,data)
            if unusual:
                st.warning("Outside historical range — " + ", ".join(unusual))
            show_explanation(result.iloc[0])
        except ValueError as error:
            st.error(str(error))
from analysis_engine import prepare, connect_browser, local_answer
from dashboard import load_table, render_dashboard
current = None
filename = ""
with upload:
    st.write("Upload a CSV to generate insights and charts automatically. Use the example columns for bank lead scoring.")
    st.download_button("Download example CSV", open("new_customers.csv","rb").read(), "example.csv")
    file = st.file_uploader("Upload CSV", type="csv")
    use_sample=False if file else st.checkbox("Try the sample CSV")
    if not file and not use_sample:
        st.session_state.active_file=None
    if file or use_sample:
        if not file:
            file = "new_customers.csv"
        filename = getattr(file,"name","new_customers.csv")
        content = file.getvalue() if hasattr(file,"getvalue") else open(file,"rb").read()
        df = None
        warning = None
        try:
            raw = load_table(content)
            current = prepare(raw)
            if set(FEATURES).issubset({c.lower() for c in current.columns}):
                try:
                    df, unusual = score(raw, model, data)
                    current = prepare(df.sort_index())
                except ValueError as error:
                    warning = str(error)
            total=len(current)
            current,filters=filter_panel(current,sha256(content).hexdigest())
            base=current
            marks=chart_panel() if not base.empty else {}
            layout=analyze(base,df is not None)[1] if marks else None
            if marks:
                current=apply_marks(base,marks)
                filters.extend("Chart · "+v[-1] for v in marks.values())
            if current.empty:
                st.info("No rows match. Adjust your filters or select Reset filters.")
                df=None
            else:
                if df is not None:
                    df=df[df.index.isin(current.index)]
                render_dashboard(current,df is not None,filename,filters,total,base,layout,marks)
                st.caption("Open Ask AI to explore the selected rows.")
            if warning:
                st.warning("Lead scoring unavailable. " + warning)
            if df is None and not current.empty:
                with st.expander("Preview first 100 rows"):
                    st.dataframe(current.head(100))
        except (ValueError, pd.errors.ParserError, UnicodeError) as error:
            st.error(str(error))
        if df is not None:
            st.subheader("Ranked leads")
            if unusual:
                st.warning("Unseen categories or values outside historical range. Check these fields before using scores — " + ", ".join(unusual))
            limit = st.number_input("Shortlist size", 1, len(df), min(100, len(df)))
            issues, report = review_batch(df, limit)
            for issue in issues:
                st.warning(issue)
            if report:
                st.subheader("Results on your uploaded data")
                for col, (name, value) in zip(st.columns(4), report.items()):
                    col.metric(name, value)
                st.caption("Only use independent, completed campaigns to evaluate performance. ROC AUC needs both outcomes.")
            st.download_button("Export shortlist", df.head(limit).to_csv(index=False), "shortlist.csv")
            st.dataframe(df.head(100))

            st.download_button("Export full ranking", df.to_csv(index=False), "ranked.csv")
            position = st.number_input("Explain customer at rank",1,len(df),1)
            show_explanation(df.iloc[position-1])


source = ""
if current is not None and current.empty:
    current=None
if current is not None:
    source = filename + " · " + str(len(current)) + (" row · " if len(current)==1 else " rows · ") + sha256(current.to_csv(index=False).encode()).hexdigest()[:12]
bridge = connect_browser(current, source)
if st.session_state.get("csv_source") != source:
    st.session_state.update(csv_source=source, csv_history=[], history=[], messages=[])
if current is not None:
    with chat:
        st.subheader("Ask your CSV")
        st.text(source)
        st.caption("Ask in English, Hindi or Hinglish. Answers are in English. Verify the calculation before using a result.")
        st.text("Columns · " + ", ".join(current.columns))
        if bridge is not None:
            if st.button("Open CSV assistant", type="primary"):
                bridge.postMessage('{"open":true}')
            st.caption("The first question downloads the language model. Your data stays in this browser.")
        else:
            st.caption("Uses Ollama. The configured server receives column names, category examples and recent conversation.")
            messages=st.session_state.csv_history
            if st.button("Clear CSV chat"):
                messages.clear()
            for role,text in messages:
                st.chat_message(role).text(text)
            question=st.chat_input("What would you like to know about your file?",key="csv_question",max_chars=600)
            if question:
                try:
                    result=local_answer(current,question,messages)
                except Exception:
                    result="I could not verify an answer. Check that Ollama is running and mention the relevant columns."
                st.chat_message("user").text(question)
                st.chat_message("assistant").text(result)
                messages.extend([("user",question),("assistant",result)])
else:
    with chat:
        st.subheader("Ask about the historical test set")
        st.caption(f"Historical benchmark • uses the {pct}% outreach budget. Ask about conversion, lift, important features or model performance.")
        mode = st.radio("Answer mode", ["Quick lookup", "Generative chat (Ollama)"], horizontal=True)
        if mode == "Quick lookup":
            q = st.text_input("Question", placeholder="How many top leads subscribed?")
            if q.strip():
                st.write(answer(q,ranks,pct,effects,metrics,winner))
        else:
            from assistant_ai import generate
            st.caption("Requires Ollama. Sends this chat and aggregate benchmark statistics to the configured model. Keep personal data out of chat.")
            if st.session_state.get("budget") != pct or st.button("Clear conversation"):
                st.session_state.update(budget=pct, history=[])
            history = st.session_state.history
            for msg in history:
                st.chat_message(msg["role"]).text(msg["content"])
            q = st.chat_input("Ask about this campaign", max_chars=600)
            if q:
                facts = dict(model=winner, test_metrics=metrics, test_size=len(ranks),
                             overall_rate=base, top_percent=pct, top_rate=rate,
                             top_count=len(top), top_features=effects.nlargest(3).index.tolist())
                st.chat_message("user").text(q)
                try:
                    with st.spinner("Generating answer"):
                        reply = generate(q, facts, history)
                    history.extend([dict(role="user",content=q),dict(role="assistant",content=reply)])
                    st.chat_message("assistant").text(reply)
                except (OSError, KeyError, ValueError, TypeError):
                    st.warning("Ollama unavailable. Start the configured model or switch to Quick lookup.")
with audit:
    st.subheader(winner)
    st.write("Validation average precision • higher wins")
    st.table(pd.Series(scores, name="Average precision").to_frame())
    for col, (key, val) in zip(st.columns(3), metrics.items()):
        col.metric(key, f"{val:.3f}")
    st.subheader("Which features influence the ranking?")
    st.bar_chart(effects.sort_values(), horizontal=True, color="#008578")
    st.caption("Mean drop in test average precision after shuffling each feature three times. Associations do not establish causes.")


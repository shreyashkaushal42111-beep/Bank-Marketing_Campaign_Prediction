"""Read-only CSV questions. Never execute user text or spreadsheet formulas."""
import re
import pandas as pd


def reply(df, question):
    q = " " + question.casefold().replace("_", " ").strip() + " "
    q = re.sub(r"(?<=\d),(?=\d{3})", "", q)
    q = q.replace("sabse zyada","highest").replace("sabse kam","lowest").replace("se zyada", ">").replace("se jyada", ">").replace("se kam", "<")
    q = q.replace("more than", ">").replace("greater than", ">").replace("less than", "<")
    q = re.sub(r"\b(above|over|older than)\b", ">", q)
    q = re.sub(r"\b(below|under|younger than)\b", "<", q)
    def has(pattern):
        return bool(re.search(r"\b(?:" + pattern + r")\b", q))

    frame = df.copy()
    if "deposit" in frame:
        frame["deposit"] = frame.deposit.astype(str).str.strip().str.lower().map({"yes":1,"no":0,"1":1,"0":0})
    groups = ["job","marital","education","housing","loan","default","poutcome"]
    group = next((k for k in groups if has(rf"(?:by|per|each|har|kis) {k}|{k}[ -]?(?:wise|group|ke hisab se|breakdown|distribution)")),None)
    if "customer_id" in frame:
        ids = frame.customer_id.astype(str).str.casefold()
        terms = set(re.findall(r"[\w.-]+",question.casefold().rstrip("?.!")))
        selected = ids.isin(terms) & ~ids.str.fullmatch(r"\d+")
        explicit = re.search(r"\b(?:customer(?: id)?|id)\s*[:#]?\s*([a-z]*\d[\w-]*)",q)
        if explicit:
            selected = ids.eq(explicit[1])
        if explicit or selected.any():
            frame = frame[selected]
            if len(frame)==1:
                r=frame.iloc[0]
                return f"{r.customer_id} · score {r.model_score:.1%} · age {r.age} · balance {r.balance:,.0f} · job {r.job} · loan {r.loan} · housing {r.housing}"
    filters=[]
    for k in groups:
        if k==group:
            continue
        if k in ("job","education","marital","poutcome"):
            for v in frame[k].unique():
                if v not in ("unknown","yes","no") and has(re.escape(str(v).replace("_"," "))):
                    frame=frame[frame[k]==v]
                    filters.append(str(v))
                    break
        elif k in ("housing","loan","default"):
            key = "housing(?: loan)?" if k=="housing" else k
            if k=="loan" and has("housing loan") and not has("personal loan"):
                continue
            if has(key):
                v="no" if has(rf"(?:no|without) {key}|{key} (?:no|nahi|nahin)") else "yes"
                frame=frame[frame[k]==v]
                filters.append(f"{k}={v}")
    for m in re.finditer(r"(age|umar|balance|score|previous|pdays)\s*(?:is |of |ka )?(?:(>=|<=|>|<|=)\s*(-?\d+(?:\.\d+)?)|(-?\d+(?:\.\d+)?)\s*([<>]))",q):
        k={"score":"model_score","umar":"age"}.get(m[1],m[1])
        op=m[2] or m[5]
        n=float(m[3] or m[4])
        if k=="model_score" and n>1:
            n/=100
        frame=frame[getattr(frame[k],{">":"gt","<":"lt",">=":"ge","<=":"le","=":"eq"}[op])(n)]
        filters.append(f"{k}{op}{n:g}")
    if frame.empty:
        return "Is CSV mein koi matching row nahi mili."
    prefix=(", ".join(filters)+" · ") if filters else ""
    actual=has("conversion|subscribed|deposit|subscribers?")
    if actual and ("deposit" not in frame or frame.deposit.isna().any()):
        return "Actual conversion ke liye deposit column mein yes/no ya 1/0 chahiye. Model score prediction hai."
    k="deposit" if actual else next((c for c in ["balance","age","previous","pdays"] if has(c)), "model_score")
    if has("score|probability|chance|prediction") and not actual:
        k="model_score"
    label={"model_score":"model score","deposit":"conversion"}.get(k,k)
    def fmt(x):
        return f"{x:.1%}" if k in ("deposit","model_score") else f"{x:,.2f}".rstrip("0").rstrip(".")
    count=has("count|kitne|kitni|how many|number of|rows")
    avg=has("average|mean|avg|ausat")
    if group:
        g=frame.groupby(group)[k]
        stat=g.size() if count and not actual and not avg else g.mean()
        title="count" if count and not actual and not avg else "mean "+label
        return prefix+f"{group} · {title}\n"+"\n".join(f"{v}: {int(x) if title=='count' else fmt(x)}" for v,x in stat.sort_values(ascending=False).head(30).items())
    if actual:
        return prefix+f"Actual conversion {frame.deposit.mean():.1%} ({int(frame.deposit.sum())}/{len(frame)})."
    if avg or has("median|sum|total balance"):
        agg="median" if has("median") else "sum" if has("sum|total balance") else "mean"
        return prefix+f"{agg.title()} {label} = {fmt(frame[k].agg(agg))} ({len(frame)} rows)."
    if has("top|best|highest|maximum|max|sabse zyada|lowest|minimum|min|bottom|kisko|kise|rank"):
        n=re.search(r"(?:top|bottom)\s*(\d+)",q)
        best=frame.sort_values(k,ascending=has("lowest|minimum|min|bottom"),kind="stable").head(min(50,int(n[1])) if n else 1)
        return prefix+f"Ranked by {label} ({len(best)} of {len(frame)})\n"+"\n".join(
            f"{r.get('customer_id','Row '+str(i+1))} · {fmt(r[k])}" for i,r in best.iterrows())
    if count or filters or has("summary|total|overview|describe|batao|customers|leads|score|balance|age"):
        return prefix+f"{len(frame)} rows · average score {frame.model_score.mean():.1%} · average age {frame.age.mean():.1f} · average balance {frame.balance.mean():,.2f}"
    return "Try: Top 5 by score, average balance by job, age > 40 count, or actual conversion."


def connect_browser(frame, source):
    import sys
    if sys.platform != "emscripten":
        return
    import js
    from pyodide.ffi import create_proxy
    global channel, callback
    if "channel" in globals():
        channel.close()
        callback.destroy()
    channel=js.BroadcastChannel.new(open("channel.txt").read())
    def handle(event):
        if frame is not None:
            channel.postMessage("reply:"+reply(frame,str(event.data)))
    callback=create_proxy(handle)
    channel.onmessage=callback
    channel.postMessage("source:"+source)


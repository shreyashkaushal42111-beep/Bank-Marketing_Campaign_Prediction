"""Local, bounded SQL analysis of one upload. The model never runs Python."""
import json
import re
import time
import pandas as pd


def prepare(frame):
    data = frame.copy()
    data.columns = [str(k).strip() for k in data]
    if not data.columns.is_unique or len(set(c.casefold() for c in data)) != len(data.columns):
        raise ValueError("Use distinct column names.")
    for name in data:
        col = data[name]
        if name.lower().endswith(("id","code","phone","zip")):
            continue
        numeric = pd.to_numeric(col, errors="coerce")
        if numeric.notna().sum() == col.notna().sum() and numeric.notna().any():
            data[name] = numeric
    return data


def schema(data):
    columns=[]
    for k, col in data.items():
        kind = "NUMBER" if pd.api.types.is_numeric_dtype(col) else "TEXT"
        if kind=="TEXT" and col.nunique() <= 12 and not re.search("id|phone|name|email",k,re.I):
            kind += " " + json.dumps([str(x)[:32] for x in col.dropna().unique()[:8]],ensure_ascii=False)
        columns.append(json.dumps(k)+" "+kind)
    return "customers (" + ", ".join(columns) + ")"


def execute(data, text):
    import sqlite3
    sql = re.sub(r"^```(?:sql|sqlite)?\s*|\s*```$", "", text.strip(), flags=re.I).strip().rstrip(";")
    if len(sql)>2400 or not re.match(r"^(select|with)\b",sql,re.I) or ";" in sql or re.search(r"\b(recursive|pragma|attach|load_extension|randomblob|zeroblob|printf|format|group_concat|replace|json_group_array)\b",sql,re.I):
        raise ValueError("Only one read-only query is allowed.")
    con = sqlite3.connect(":memory:")
    try:
        data.to_sql("customers",con,index=False)
        con.execute("PRAGMA query_only=ON")
        if hasattr(con,"setlimit"):
            con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000000)
        deadline=time.monotonic()+3
        con.set_progress_handler(lambda: int(time.monotonic()>deadline),10000)
        functions=set("count avg sum min max total round abs coalesce nullif upper lower length trim substr like date strftime julianday ifnull rank dense_rank row_number lag lead sqrt pow".split())
        reads=[]
        def allow(action,a,b,*args):
            if action==sqlite3.SQLITE_READ and a=="customers":
                reads.append(a)
                return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_SELECT or (action==sqlite3.SQLITE_FUNCTION and (b or "").lower() in functions):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        con.set_authorizer(allow)
        cur=con.execute(sql)
        if not reads:
            raise ValueError("The question must use the uploaded table.")
        rows=cur.fetchmany(51)
        header=[x[0] for x in cur.description]
        def fmt(v):
            if v is None: return "N/A"
            return f"{v:,.4f}".rstrip("0").rstrip(".") if isinstance(v,float) else str(v)[:160]
        result = " | ".join(header)+"\n"+"\n".join(" | ".join(map(fmt,row)) for row in rows[:50])
        if not rows: result="No matching rows."
        if len(rows)>50: result+="\nShowing the first 50 results."
        return result+"\n\nCalculation\n"+sql
    finally:
        con.close()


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
        req=json.loads(str(event.data))
        if req["source"]!=source or frame is None:
            return
        try:
            result={"answer":execute(frame,req["sql"])}
        except Exception as exc:
            result={"error":str(exc)[:180]}
        channel.postMessage(json.dumps(dict(result,source=source,id=req["id"])))
    callback=create_proxy(handle)
    channel.onmessage=callback
    channel.postMessage(json.dumps(dict(source=source,schema=schema(frame) if frame is not None else "")))
    return channel


def local_answer(data,question,history):
    from assistant_ai import generate
    prompt="Translate the question into one SQLite SELECT query. Return SQL only. Use the table in the supplied schema. Use English aliases.\n"+question
    sql=generate(prompt,{"schema":schema(data),"previous":history[-2:]},[],sql_mode=True)
    return execute(data,sql)

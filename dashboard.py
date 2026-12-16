"""Full-file profiling, chart selection and unsupervised segmentation."""
import io
import re
import numpy as np
import pandas as pd

PRIVATE = re.compile(r"(?:^|[ _-])(id|code|zip|phone|email|name|address|mobile|postcode|account|ssn|password|identifier|uuid|index)(?:$|[ _-])", re.I)
ADDITIVE = re.compile(r"^(?:total[ _])?(sales|revenue|amount|profit|cost|spend|units|quantity|expenses|orders|income)(?:[ _](?:usd|inr|eur))?$", re.I)


def load_table(content):
    first = content.decode("utf-8-sig").splitlines()
    if not first:
        raise ValueError("The CSV is empty.")
    sep = None if any(x in first[0] for x in [",",";","\t","|"]) else ","
    raw = pd.read_csv(io.BytesIO(content), sep=sep, engine="python", dtype=str, encoding="utf-8-sig")
    if raw.empty:
        raise ValueError("The CSV needs at least one data row.")
    raw.columns = raw.columns.str.strip()
    return raw.replace(r"^\s*$", np.nan, regex=True)


def segment(df, fields):
    """Two reproducible K-means clusters on robustly scaled numeric columns."""
    cols = [k for k in fields if df[k].nunique()>2 and df[k].notna().mean()>=.8][:12]
    if len(cols)<2 or len(df)<30:
        return None
    x = df[cols].astype(float)
    spread = x.quantile(.75)-x.quantile(.25)
    x = ((x-x.median())/spread.where(spread>0,x.std())).fillna(0).clip(-4,4).to_numpy()
    a = x[np.argmax((x*x).sum(axis=1))]
    b = x[np.argmax(((x-a)**2).sum(axis=1))]
    for _ in range(15):
        mask = ((x-a)**2).sum(axis=1) < ((x-b)**2).sum(axis=1)
        if min(mask.sum(),(~mask).sum()) < 3:
            return None
        centers = np.array([x[mask].mean(axis=0),x[~mask].mean(axis=0)])
        if np.allclose(centers,[a,b]):
            break
        a,b = centers
    key = cols[np.argmax(abs(a-b))]
    return key, mask, df.loc[mask,key].mean(), df.loc[~mask,key].mean()


def profile(df):
    numeric, categories, dates, rows = [], [], {}, []
    missing = df.isna().sum()
    unique = df.nunique()
    for k in df:
        s = df[k]
        kind = "Text"
        outliers = None
        if not unique[k]:
            kind = "Empty"
        elif PRIVATE.search(k) or k.lower().endswith(("_id","email","phone")):
            kind = "Identifier or private field"
        elif pd.api.types.is_numeric_dtype(s):
            kind = "Numeric"
            if np.isfinite(s.dropna()).all():
                numeric.append(k)
                if s.count()>=8:
                    lo,hi=s.quantile([.25,.75])
                    gap=1.5*(hi-lo)
                    outliers=int(((s<lo-gap)|(s>hi+gap)).sum())
            else:
                kind="Non-finite values"
        else:
            sample=s.dropna().astype(str).head(30)
            if re.search("date|time|timestamp",k,re.I) or sample.str.match(r"^\d{4}[-/]\d{1,2}[-/]").mean()>.8:
                parsed=pd.to_datetime(s,errors="coerce",utc=True,format="mixed")
                if parsed.notna().sum()>=.8*s.count():
                    dates[k]=parsed.dt.tz_localize(None)
                    kind="Date"
            if kind=="Text" and unique[k]<=min(100,max(12,len(df)//3)) and sample.str.len().mean()<50:
                kind="Category"
                categories.append(k)
        rows.append([k,kind,int(missing[k]),int(unique[k]),outliers])
    return numeric,categories,dates,pd.DataFrame(rows,columns=["Column","Type","Missing","Distinct","IQR outliers"])


def analyze(df, scored=False):
    numeric,categories,dates,summary=profile(df)
    items=[]
    charts=[]
    missing=int(df.isna().sum().sum())
    dup=int(df.duplicated().sum())
    if missing:
        worst=df.isna().sum().idxmax()
        items.append(f"{worst} has the most missing values ({df[worst].isna().sum():,} of {len(df):,} rows).")
    if dup:
        items.append(f"{dup:,} rows repeat earlier rows. Totals include these records.")
    primary=next((k for k in numeric if ADDITIVE.search(k)),None)
    if scored:
        primary="model_score"
    if primary is None and numeric:
        primary=next((k for k in numeric if k.lower()=="balance"),numeric[0])
    additive=bool(primary and ADDITIVE.search(primary))
    def fmt(x):
        if pd.isna(x):return "N/A"
        return f"{x:.1%}" if scored else f"{x:,.2f}".rstrip("0").rstrip(".")
    label="Rows"
    if primary:
        label=("Total " if additive else "Average ")+primary.replace("_"," ")
        value=df[primary].sum() if additive else df[primary].mean()
        if scored:
            items.append(f"Mean predicted subscription score is {fmt(value)}. At or above 50%: {int((df[primary]>=.5).sum()):,} of {len(df):,}. These are estimates.")
        else:
            items.append(f"{label} is {fmt(value)}. The median is {fmt(df[primary].median())} across {df[primary].count():,} valid rows.")
    def aggregate(groups):
        if not primary:return df.groupby(groups).size()
        g=df[primary].groupby(groups)
        values=g.sum(min_count=1) if additive else g.mean()
        return (values*100 if scored else values).dropna()
    unit=label+(" (%)" if scored else "")
    meta=dict(metric=primary,sum=additive,percent=scored)
    if dates:
        k=next(iter(dates))
        d=dates[k]
        monthly=(d.max()-d.min()).days>=60
        trend=aggregate(d.dt.strftime("%Y-%m" if monthly else "%Y-%m-%d")).sort_index()
        if len(trend)>1:
            trend.attrs.update(meta)
            charts.append(("line",unit+" by "+("month" if monthly else "day"),trend,k))
            peak=trend.idxmax()
            items.append(f"{unit} peaked in {peak} at {fmt(trend.max()/(100 if scored else 1))}. Periods reflect available rows only.")
    cats=sorted([k for k in categories if df[k].nunique()>1],key=lambda k:(k.lower() not in ("job","city","region","category","department","product"),-df[k].nunique()))
    if cats:
        k=cats[0]
        by=aggregate(df[k]).sort_values(ascending=False)
        if len(by):
            by.attrs.update(meta)
            charts.append(("bar",unit+" by "+k,by.head(10),k))
            count=int((df[k]==by.index[0]).sum())
            unit_name="record" if count==1 else "records"
            items.append(f"{by.index[0]} ranks first by {label.lower()} ({fmt(by.iloc[0]/(100 if scored else 1))} across {count:,} {unit_name}).")
    if scored and "deposit" in df:
        labels=df.deposit.astype(str).str.lower().map({"yes":1,"no":0,"0":0,"1":1}).dropna()
        if len(labels):
            items.insert(0,f"Observed conversion was {labels.mean():.1%} across {len(labels):,} labelled rows ({int(labels.sum()):,} subscriptions).")
    if primary:
        x=df[primary].dropna()
        if x.nunique()>1:
            counts,edges=np.histogram(x,bins=min(10,max(3,int(len(x)**.5))))
            names=[f"{a:.3g}–{b:.3g}" for a,b in zip(edges,edges[1:])]
            bins=pd.Series(counts,index=names)
            bins.attrs["edges"]=edges.tolist()
            charts.append(("hist",primary.replace("_"," ").title()+" distribution",bins,primary))
    if categories and (primary or len(cats)>1):
        k=cats[1] if len(cats)>1 else (cats or categories)[0]
        charts.append(("bar","Rows by "+k,df[k].value_counts().head(10),k))
    if not charts:
        charts.append(("bar","Available values by column",df.count().head(10),"Column"))
    if len(df)>=10 and len(numeric)>=2:
        cols=[c for c in numeric if c!="model_score"][:24]
        corr=df[cols].corr(min_periods=10)
        pairs=[(abs(corr.loc[a,b]),a,b) for i,a in enumerate(cols) for b in cols[:i] if pd.notna(corr.loc[a,b])]
        if pairs:
            _,a,b=max(pairs)
            points=df[[a,b]].dropna()
            items.append(f"Strongest measured linear relationship: {a} and {b} (Pearson r = {corr.loc[a,b]:.2f}, {len(points):,} complete pairs). This does not establish causation.")
            charts.append(("scatter",b+" vs "+a,points.sample(min(1000,len(points)),random_state=42),a))
    odd=summary.dropna(subset=["IQR outliers"]).sort_values("IQR outliers",ascending=False)
    if len(odd) and odd.iloc[0,4]>0:
        items.append(f"{odd.iloc[0,0]} has {int(odd.iloc[0,4]):,} unusual values outside the standard 1.5 × IQR limits. Review them before drawing conclusions.")
    groups=segment(df,[c for c in numeric if c!="model_score"])
    if groups:
        key,mask,a,b=groups
        items.append(f"K-means found two exploratory groups of {mask.sum():,} and {(~mask).sum():,} rows. Their mean {key} values are {a:,.2f} and {b:,.2f}.")
    return items,charts,summary,missing,dup


def mark_filter(chart, position):
    """Store values, not bar positions, so sorting cannot change a selection."""
    kind,title,values,key=chart
    if kind=="scatter":
        a,b=values.columns
        x,y=values.iloc[position]
        return ("point",(a,b),(x,y),f"{a} = {x:g} and {b} = {y:g}")
    label=values.index[position]
    if kind=="hist":
        edges=values.attrs["edges"]
        lo,hi=edges[position:position+2]
        last=position==len(edges)-2
        return ("bin",key,(lo,hi,last),f"{lo:.8g} <= {key} {'<=' if last else '<'} {hi:.8g}")
    if kind=="line":
        return ("date",key,label,f"{key} in {label}")
    if title=="Available values by column":
        return ("present",label,None,f"{label} is present")
    return ("category",key,label,f"{key} = {label}")


def apply_marks(frame,marks,skip=None):
    mask=pd.Series(True,index=frame.index)
    for i,(kind,key,val,_) in marks.items():
        if i==skip:continue
        if kind=="point":
            mask &= frame[key[0]].eq(val[0]) & frame[key[1]].eq(val[1])
        elif kind=="bin":
            lo,hi,last=val
            mask &= frame[key].between(lo,hi,inclusive="both" if last else "left")
        elif kind=="date":
            d=pd.to_datetime(frame[key],errors="coerce",format="mixed",utc=True)
            mask &= d.dt.strftime("%Y-%m" if len(val)==7 else "%Y-%m-%d").eq(val)
        elif kind=="present":
            mask &= frame[key].notna()
        else:
            mask &= frame[key].eq(val)
    return frame.loc[mask.fillna(False)]


def redraw(chart,frame):
    """Keep dimensions, bin edges and time granularity fixed during drill-down."""
    kind,title,values,key=chart
    if kind=="scatter":
        v=frame[list(values.columns)].dropna()
        v=v.sample(min(1000,len(v)),random_state=42)
    elif kind=="hist":
        edges=values.attrs["edges"]
        v=pd.Series(np.histogram(frame[key].dropna(),bins=edges)[0],index=values.index)
    elif title=="Available values by column":
        v=frame[values.index].count()
    elif title=="Rows by "+str(key):
        v=frame[key].value_counts().head(10)
    else:
        group=frame[key]
        if kind=="line":
            d=pd.to_datetime(group,errors="coerce",format="mixed",utc=True)
            group=d.dt.strftime("%Y-%m" if len(values.index[0])==7 else "%Y-%m-%d")
        metric=values.attrs["metric"]
        if metric is None:
            v=frame.groupby(group).size()
        else:
            g=frame[metric].groupby(group)
            v=g.sum(min_count=1) if values.attrs["sum"] else g.mean()
            v=v.dropna()*(100 if values.attrs["percent"] else 1)
        v=v.sort_index() if kind=="line" else v.sort_values(ascending=False).head(10)
    v.attrs.update(values.attrs)
    return kind,title,v,key


def chart_changed(widget,slot,chart):
    import streamlit as st
    state=st.session_state
    picked=state[widget].get("selection",{}).get("focus",[])
    if not picked:return
    pos=int(picked[0]["pick"])
    if not 0<=pos<len(chart[2]):return
    value=mark_filter(chart,pos)
    marks=dict(state.chart_marks)
    if marks.get(slot)==value:marks.pop(slot)
    else:marks[slot]=value
    state.chart_marks=marks
    state.chart_epoch+=1


def clear_marks(slot=None):
    import streamlit as st
    marks=dict(st.session_state.chart_marks)
    if slot is None:
        marks.clear()
    else:
        marks.pop(slot,None)
    st.session_state.chart_marks=marks
    st.session_state.chart_epoch+=1


def chart_panel():
    import streamlit as st
    marks=st.session_state.get("chart_marks",{})
    if marks:
        st.caption("CHART SELECTIONS   /   Remove a selection to broaden the results")
        cols=st.columns(min(4,len(marks)+1))
        for j,(slot,selection) in enumerate(marks.items()):
            cols[j%len(cols)].button("×  "+selection[-1],key=f"drop_{slot}",width="stretch",
                on_click=clear_marks,args=(slot,))
        cols[-1].button("Clear chart filters",width="stretch",on_click=clear_marks)
    st.caption("Click a bar, histogram bin or data point to filter the dashboard. Click it again to undo. Selections across charts combine.")
    return marks



def filter_panel(frame,identity):
    import streamlit as st
    numeric,categories,dates,_=profile(frame)
    if st.session_state.get("active_file")!=identity:
        st.session_state.active_file=identity
        st.session_state.filter_rev=st.session_state.get("filter_rev",0)+1
    with st.container(border=True):
        heading,clear=st.columns([5,1])
        heading.markdown("#### Explore your data")
        if clear.button("Reset filters",width="stretch"):
            st.session_state.filter_rev+=1
        prefix=str(st.session_state.filter_rev)+"_"
        a,b=st.columns(2)
        selected=a.multiselect("Filter by category",categories,placeholder="Choose fields",key=prefix+"cats") if categories else []
        nums=[k for k in numeric if frame[k].nunique()>1]
        ranges=b.multiselect("Filter by range",nums,placeholder="Choose measures",key=prefix+"nums") if nums else []
        mask=pd.Series(True,index=frame.index)
        filters=[]
        for k in selected:
            options=sorted(frame[k].dropna().unique(),key=str)
            chosen=st.multiselect(k,options,placeholder="All values",key=prefix+"cat_"+k)
            if chosen:
                mask &= frame[k].isin(chosen)
                filters.append(k+" in "+", ".join(map(str,chosen)))
        for k in ranges:
            low,high=float(frame[k].min()),float(frame[k].max())
            left,right=st.slider(k,low,high,(low,high),step=max((high-low)/500,1e-9),format="%.4f",key=prefix+"range_"+k)
            if (left,right)!=(low,high):
                mask &= frame[k].between(left,right)
                filters.append(f"{k} from {left:,.6g} to {right:,.6g}")
        for k,d in dates.items():
            start,end=d.min().date(),d.max().date()
            if start!=end:
                pair=st.date_input(k+" range",(start,end),min_value=start,max_value=end,key=prefix+"date_"+k)
                if len(pair)==2 and pair!=(start,end):
                    mask &= d.dt.date.between(*pair)
                    filters.append(f"{k} from {pair[0]} to {pair[1]}")
        scope=(identity,prefix,tuple(filters))
        if st.session_state.get("chart_scope")!=scope:
            st.session_state.chart_scope=scope
            st.session_state.chart_marks={}
            st.session_state.chart_epoch=st.session_state.get("chart_epoch",0)+1
    return frame.loc[mask],filters


def style_app():
    import streamlit as st
    st.markdown("""<style>
    .stApp {background:#f3f6fa;color:#142e48}
    [data-testid="stHeader"]{background:transparent}
    .block-container{padding-top:3.6rem;max-width:1530px}
    .lab-head{background:linear-gradient(112deg,#102943,#153f58);color:white;padding:22px 30px;border-radius:14px;margin-bottom:12px;border-left:6px solid #22c3ab}
    .lab-head b{font:600 11px system-ui;letter-spacing:2.6px;color:#93e2d9}
    .lab-head h1{color:white;font-size:32px;padding:5px 0 0;letter-spacing:-1px}
    [data-testid="stVerticalBlockBorderWrapper"],[data-testid="stLayoutWrapper"]>div[style*="border: 1px"]{background:white;border-radius:12px}
    [data-testid="stMetric"]{background:white;border-radius:12px;padding:15px 18px;border:1px solid #dde6f0;border-top:4px solid #087e79}
    [data-testid="stMetricValue"]{color:#102943;font-size:1.65rem;font-weight:650}
    [data-testid="stMetricLabel"]{color:#526982}
    [data-baseweb="tab-highlight"]{background-color:#008675}
    [data-baseweb="tab"][aria-selected="true"]{color:#00766a;font-weight:700}
    [data-testid="stDownloadButton"] button[kind="primary"]{background:#00766a;border-color:#00766a}
    @media(prefers-color-scheme:dark){.stApp{background:var(--background-color);color:var(--text-color)}[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stLayoutWrapper"]>div[style*="border: 1px"]{background:var(--secondary-background-color)}}
    </style><div class="lab-head"><b>CAMPAIGN LAB &nbsp; / &nbsp; BUSINESS INTELLIGENCE</b><h1>Campaign analytics</h1></div>""",unsafe_allow_html=True)


def render_dashboard(df,scored=False,filename='upload.csv',filters=None,total=None,base=None,layout=None,marks=None):
    import streamlit as st
    import altair as alt
    items,charts,summary,missing,dup=analyze(df,scored)
    from report import build_report
    marks=marks or {}
    display=charts
    if marks:
        display=[redraw(c,apply_marks(base,marks,i)) for i,c in enumerate(layout)]
        charts=[redraw(c,df) for c in layout]
        charts=[c for c in charts if len(c[2])]
    st.caption(f"{len(df):,} of {total or len(df):,} rows selected · KPIs, findings, downloads and CSV chat use this selection.")
    active=list(filters or [])
    active.insert(0,f"{len(df):,} of {total or len(df):,} rows selected")
    cards=[("Selected rows",f"{len(df):,}"),("CSV columns",str(len(df.columns)-int(scored))),
           ("Missing cells",f"{missing:,}"),("Repeated rows",f"{dup:,}")]
    if scored:
        cards[1]=("Mean model score",f"{df.model_score.mean():.1%}")
    else:
        measure=next((k for k in df.select_dtypes(include="number") if ADDITIVE.search(k)),None)
        if measure and df[measure].count():cards[1]=("Total "+measure,f"{df[measure].sum():,.2f}")
    if not items:
        items=["No missing cells or repeated rows were detected in this selection."]
    title,download=st.columns([3,1])
    title.subheader("Performance overview")
    download.download_button("Download PDF report",build_report(filename,active,cards,items,charts),
        "campaign-report.pdf",mime="application/pdf",type="primary",width="stretch",on_click="ignore")
    for box,(name,value) in zip(st.columns(4),cards):
        box.metric(name,value)
    with st.container(border=True):
        st.markdown("#### Key findings")
        for item in items:st.text("• "+item)
    for index,(kind,title,values,key) in enumerate(display):
        if index%2==0:panels=st.columns(2)
        with panels[index%2].container(border=True):
            st.markdown("**"+title+"**")
            if not len(values):
                st.caption("No values for this selection.")
                continue
            chart=display[index]
            selected=marks.get(index)
            opacity=alt.value(1)
            if selected:
                st.text("Selected · "+selected[-1])
                hit=next((n for n in range(len(values)) if mark_filter(chart,n)==selected),-1)
                opacity=alt.condition(alt.datum.pick==hit,alt.value(1),alt.value(.28))
            if kind=="scatter":
                points=values.copy()
                a,b=points.columns
                points.columns=["x","y"]
                points["pick"]=range(len(points))
                graph=alt.Chart(points).mark_circle(size=64,color="#087e79").encode(opacity=opacity,
                    x=alt.X("x:Q",title=a,scale=alt.Scale(zero=False)),
                    y=alt.Y("y:Q",title=b,scale=alt.Scale(zero=False)),tooltip=["x:Q","y:Q"])
            else:
                table=pd.DataFrame({"group":values.index.astype(str),"value":values.to_numpy(),"order":range(len(values)),"pick":range(len(values))})
                base=alt.Chart(table).encode(tooltip=[alt.Tooltip("group:N",title=key),alt.Tooltip("value:Q",format=",.3~f")])
                if kind=="line":
                    graph=base.mark_line(color="#00766a",strokeWidth=3).encode(
                        x=alt.X("group:O",title=None,axis=alt.Axis(labelAngle=-35,labelOverlap=True)),
                        y=alt.Y("value:Q",title=None,scale=alt.Scale(zero=False)))
                else:
                    graph=base.mark_bar(color="#4568b1" if kind=="hist" else "#098577",cornerRadiusEnd=3).encode(opacity=opacity,
                        y=alt.Y("group:N",title=None,sort=alt.SortField(field="order"),axis=alt.Axis(labelLimit=135)),
                        x=alt.X("value:Q",title=None))
            from functools import partial
            widget=f"visual_{st.session_state.get('chart_epoch',0)}_{index}"
            focus=alt.selection_point(name="focus",fields=["pick"],toggle=False,clear=False,on="click")
            if kind=="line":
                dots=base.mark_circle(size=105,color="#00766a",cursor="pointer").encode(
                    x=alt.X("group:O",title=None),y=alt.Y("value:Q",title=None),opacity=opacity).add_params(focus)
                graph=graph+dots
            else:
                graph=graph.add_params(focus)
            graph=graph.properties(height=245).configure_view(stroke=None).configure_axis(gridColor="#e4eaf1",domain=False,labelFontSize=11).configure_mark(cursor="pointer")
            st.altair_chart(graph,width="stretch",key=widget,selection_mode="focus",
                on_select=partial(chart_changed,widget,index,chart))
            if kind=="bar":st.caption("Up to 10 categories shown.")
            if kind=="scatter":st.caption("Up to 1,000 points displayed. Correlation uses all complete pairs.")
    with st.expander("Column quality and analysis details"):
        st.dataframe(summary,hide_index=True)
        st.caption("Correlations use up to 24 numeric fields with at least 10 complete pairs. Two-group K-means uses up to 12 varying numeric fields, at least 30 rows and median imputation. Identifier-like fields are excluded from these calculations.")
    st.download_button("Download filtered CSV",df.to_csv(index=False),"selection.csv",mime="text/csv",on_click="ignore")
    st.download_button("Download findings", "\n\n".join(items), "findings.txt",mime="text/plain")

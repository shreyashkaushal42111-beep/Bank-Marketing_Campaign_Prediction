"""Vector PDF report shared by the hosted and local dashboards."""
from datetime import date
from io import BytesIO
from textwrap import wrap

NAVY="#102943"
TEAL="#007F78"
MUTED="#526982"
BLUE="#3868CE"


def build_report(filename, filters, cards, items, charts):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.colors import HexColor
    out=BytesIO()
    pdf=Canvas(out,pagesize=(842,595),pageCompression=1)
    pdf.setTitle("Campaign Lab | Dashboard report")
    def box(x,y,w,h,color,r=0):
        pdf.setFillColor(HexColor(color))
        pdf.roundRect(x,y,w,h,r,fill=1,stroke=0)
    def text(x,y,value,size=10,color=NAVY,bold=False,width=700,right=False):
        font="Helvetica-Bold" if bold else "Helvetica"
        value=" ".join(str(value).split()).encode("cp1252","replace").decode("cp1252")
        if pdf.stringWidth(value,font,size)>width:
            value=value[:max(1,int(width/size*3))]
            while value and pdf.stringWidth(value+"...",font,size)>width:value=value[:-1]
            value+="..."
        pdf.setFont(font,size)
        pdf.setFillColor(HexColor(color))
        (pdf.drawRightString if right else pdf.drawString)(x,y,value)
    def line(x,y,X,Y,color="#DCE5EF",w=1):
        pdf.setLineWidth(w)
        pdf.setStrokeColor(HexColor(color))
        pdf.line(x,y,X,Y)
    def page(title):
        box(0,0,842,595,"#F1F5F9")
        box(0,513,842,82,NAVY)
        box(30,536,4,37,"#44D2B3")
        text(47,561,"CAMPAIGN LAB    /    ANALYTICS",9,"#8FE2D6",True)
        text(46,532,title,22,"#FFFFFF",True)
        text(810,556,filename,11,"#FFFFFF",True,338,True)
        text(810,536,date.today().isoformat(),10,"#CBD9E8",right=True)
        line(30,34,812,34)
        text(30,17,"Calculated from selected rows. Missing values are excluded from individual metrics.",9,MUTED)
        text(811,17,"PAGE  %02d"%pdf.getPageNumber(),9,MUTED,True,right=True)
    page("Executive overview")
    for j,(label,value) in enumerate(cards):
        x=30+j*198
        box(x,409,188,81,"#FFFFFF",8)
        box(x+12,471,24,3,TEAL if j!=1 else BLUE)
        text(x+12,451,label,10,MUTED,True,165)
        text(x+12,422,value,20,NAVY,True,165)
    y=382
    for heading,entries in [("Selection",filters or ["All rows included"]),("Key findings",items)]:
        if y<107:pdf.showPage();page("Overview continued");y=482
        text(30,y,heading,15,NAVY,True)
        y-=24
        for entry in entries:
            for j,part in enumerate(wrap(str(entry),108) or [""]):
                if y<54:pdf.showPage();page(heading);y=480
                if j==0:box(32,y+2,5,5,TEAL,2)
                text(48,y,part,11,width=757)
                y-=16
            y-=6
        y-=16
    pdf.showPage()
    for i,(kind,title,v,key) in enumerate(charts):
        if i%4==0:page("Visual analysis")
        x=30+(i%2)*396
        y=274-((i%4)//2)*229
        box(x,y,386,218,"#FFFFFF",8)
        text(x+14,y+192,title,12,NAVY,True,355)
        if kind in ("line","scatter"):
            if kind=="line":
                xs=list(range(len(v)));ys=list(v)
                left,right=v.index[0],v.index[-1]
            else:
                xs,ys=v.iloc[:,0].tolist(),v.iloc[:,1].tolist()
                left,right=f"{min(xs):,.2f}",f"{max(xs):,.2f}"
            xl,xh,yl,yh=min(xs),max(xs),min(ys),max(ys)
            for n in range(5):
                yy=y+38+n*33
                line(x+75,yy,x+365,yy)
                text(x+69,yy-3,f"{yl+(yh-yl)*n/4:,.3g}",8,MUTED,width=58,right=True)
            prev=None
            for a,b in zip(xs,ys):
                xx=x+77+285*(a-xl)/(xh-xl or 1)
                yy=y+38+132*(b-yl)/(yh-yl or 1)
                if prev and kind=="line":line(*prev,xx,yy,TEAL,2)
                pdf.setFillColor(HexColor(TEAL if kind=="line" else BLUE))
                pdf.circle(xx,yy,2 if len(xs)<80 else 1,fill=1,stroke=0)
                prev=(xx,yy)
            text(x+74,y+15,left,8,MUTED,width=135)
            text(x+365,y+15,right,8,MUTED,width=135,right=True)
        else:
            lo=min(0,min(v));hi=max(0,max(v))
            def coord(a):return x+127+178*(a-lo)/(hi-lo or 1)
            step=min(35,163/len(v))
            line(coord(0),y+175-step*len(v),coord(0),y+177)
            for j,(name,val) in enumerate(v.items()):
                yy=y+175-step*(j+.5)
                text(x+119,yy-3,name,9,MUTED,width=106,right=True)
                box(min(coord(val),coord(0)),yy-5,abs(coord(val)-coord(0)),10,BLUE if kind=="hist" else TEAL,1)
                text(x+373,yy-3,f"{val:,.2f}".rstrip("0").rstrip("."),9,NAVY,True,63,True)
    pdf.save()
    return out.getvalue()

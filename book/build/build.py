import json,re,os,csv,math,sys
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, Color, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from PIL import Image, ImageOps
from datetime import date

HOME=os.path.expanduser('~')
# BOOK_WORK: work folder (holds img/, data.json, S.js, fonts/). PORTFOLIO: the portfolio folder (index.html, notes.md, commons-upload/).
BK=os.environ.get('BOOK_WORK',os.path.dirname(os.path.abspath(__file__))); P=os.environ.get('PORTFOLIO',f'{HOME}/mnt/timeseries porfolio')
F=f'{BK}/fonts'
for n,f in [('Disp','Lit-Disp'),('DispI','Lit-DispItal'),('Body','Lit-Body'),('Bold','Lit-Bold'),('Ital','Lit-Ital'),('Fig','Fig-Reg'),('FigS','Fig-Semi')]:
    pdfmetrics.registerFont(TTFont(n,f'{F}/{f}.ttf'))
addMapping('Body',0,0,'Body');addMapping('Body',1,0,'Bold');addMapping('Body',0,1,'Ital');addMapping('Body',1,1,'Bold')

INK=HexColor('#1c201b'); DIM=HexColor('#6a7165'); GOLD=HexColor('#9c6d14'); RULE=HexColor('#d9d6cc')
TW,TH=8.5*inch,11*inch; B=0.125*inch; PW,PH=TW+B,TH+2*B
TOP,BOT,OUT,INN=0.7*inch,0.8*inch,0.6*inch,0.85*inch
G=0.11*inch

d=json.load(open(f'{BK}/data.json')); O={int(k):v for k,v in d['O'].items()}; SRC=d['src']
s_js=open(f'{BK}/S.js',encoding='utf-8').read()
s_js=s_js[s_js.index('['):s_js.rindex(']')+1]
s_js=re.sub(r'([{,]\s*)(\w+):',r'\1"\2":',s_js)
S=json.loads(s_js)
GROUPS=[]
for s in S:
    if s['g'] not in GROUPS: GROUPS.append(s['g'])

# Commons gallery per observation (uploaded only)
up={r['File'] for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')) if r['Status']=='uploaded'}
COMMONS={}; SERIESURL={}
for r in csv.DictReader(open(f'{P}/commons-upload/upload-batch.csv',encoding='utf-8-sig')):
    if r['File'] in up and r['SeriesPage']:
        u='https://commons.wikimedia.org/wiki/'+r['SeriesPage'].replace(' ','_')
        COMMONS[int(r['Obs'])]=u; SERIESURL[r['Series']]=u
SERIES_ROOT='https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series'

CFILE={}
for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')):
    if r['Status']=='uploaded': CFILE[r['File'].split('_')[0]]='commons.wikimedia.org/wiki/File:'+r['Title'].replace(' ','_')
SUPPORT={406258913,406451182,407925409,413400285,404201726,413400017,403994840,410012355,406200623}
def picks(oid):
    ph=[abs(p) for p in O[oid][4]]
    if oid in SUPPORT: return ph[:1]
    rest=ph[1:]; good=[p for p in rest if SRC[str(p)][0]!='inat'] or rest
    if len(good)<=2: return [ph[0]]+good
    return [ph[0], good[(len(good)-1)//2], good[-1]]

FIG={}
def number_figs():
    for g in GROUPS:
        for s_ in [x for x in S if x['g']==g]:
            for o in s_['o']:
                for p in picks(o):
                    if p not in FIG: FIG[p]=len(FIG)+1
def figlabel(bk,p,x,y):
    c=bk.c; t=str(FIG[p]); c.setFont('FigS',6.5); w=c.stringWidth(t,'FigS',6.5)+6
    c.setFillColor(Color(0.07,0.09,0.07,0.72)); c.roundRect(x+4,y+4,w,10,2,stroke=0,fill=1)
    c.setFillColor(white); c.drawString(x+7,y+7,t)
def img(p): return f'{BK}/img/{p}.jpg'
_sz={}
def size(p):
    if p not in _sz: _sz[p]=Image.open(img(p)).size
    return _sz[p]
def sq(p):
    out=f'{BK}/img/sq_{p}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); w,h=im.size; m=min(w,h)
        im.crop(((w-m)//2,(h-m)//2,(w-m)//2+m,(h-m)//2+m)).resize((1100,1100),Image.LANCZOS).save(out,quality=90)
    return out

def dt(oid): return O[oid][0]
def fdate(oid,long=False):
    y,m,dd=map(int,dt(oid)[:10].split('-')); x=date(y,m,dd)
    return x.strftime('%A, %B ')+str(dd) if long else x.strftime('%b ')+str(dd)
def ftime(oid):
    h,mi=map(int,dt(oid)[11:16].split(':')); return f"{(h%12) or 12}:{mi:02d} {'AM' if h<12 else 'PM'}"
def esc(t): return t.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

class Book:
    def __init__(s,path,pagemap):
        s.c=canvas.Canvas(path,pagesize=(PW,PH)); s.n=1; s.pm=pagemap; s.newpm={}
        s.c.setTitle("Map of Saint John's Arboretum Mycology Timeseries, Fall 2026"); s.c.setAuthor('Jacob Hadjiyanis, assisted by Claude')
    @property
    def recto(s): return s.n%2==1
    @property
    def x0(s): return 0 if s.recto else B
    def box(s):
        l=s.x0+(INN if s.recto else OUT); r=s.x0+TW-(OUT if s.recto else INN)
        return l,r,B+BOT,PH-B-TOP
    def end(s,num=True):
        c=s.c
        if num:
            c.setFont('Fig',8); c.setFillColor(DIM)
            y=B+0.42*inch
            if s.recto: c.drawRightString(s.x0+TW-OUT,y,str(s.n))
            else: c.drawString(s.x0+OUT,y,str(s.n))
        c.showPage(); s.n+=1
    def mark(s,key): s.newpm[key]=s.n
    def text(s,x,y,t,font,size,color=INK,cs=0,right=False):
        c=s.c; c.setFont(font,size); c.setFillColor(color)
        if cs:
            to=c.beginText(); to.setTextOrigin(x if not right else x-c.stringWidth(t,font,size)-cs*(len(t)-1),y); to.setCharSpace(cs); to.setFont(font,size); to.textOut(t); to.setCharSpace(0); c.drawText(to)
        elif right: c.drawRightString(x,y,t)
        else: c.drawString(x,y,t)
    def para(s,html,x,ytop,w,style):
        p=Paragraph(html,style); _,h=p.wrap(w,10000); p.drawOn(s.c,x,ytop-h); return h
    def bleedimg(s,path,shade_to,alpha,key):
        out=f'{BK}/img/fb_{key}.jpg'
        if not os.path.exists(out):
            from PIL import Image as I
            im=I.open(path).convert('RGB'); W_,H_=round(PW/72*300),round(PH/72*300)
            sc=max(W_/im.width,H_/im.height); im=im.resize((round(im.width*sc),round(im.height*sc)),I.LANCZOS)
            l_=(im.width-W_)//2; t_=(im.height-H_)//2; im=im.crop((l_,t_,l_+W_,t_+H_))
            ov=I.new('RGB',(W_,H_),(13,20,15)); m=I.new('L',(1,H_))
            for yy in range(H_):
                f=(yy-(1-shade_to)*H_)/(shade_to*H_)
                m.putpixel((0,yy),int(255*alpha*max(0,min(1,f))**1.2))
            im=I.composite(ov,im,m.resize((W_,H_)))
            im.save(out,quality=91)
        s.c.drawImage(out,0,0,PW,PH)
    def fullbleed(s,path,focus=0.5):
        c=s.c; iw,ih=Image.open(path).size; sc=max(PW/iw,PH/ih); w,h=iw*sc,ih*sc
        c.saveState(); p=c.beginPath(); p.rect(0,0,PW,PH); c.clipPath(p,stroke=0,fill=0)
        c.drawImage(path,(PW-w)/2,(PH-h)*focus,w,h); c.restoreState()
    def shade(s,y0,y1,alpha):
        c=s.c; steps=40
        for i in range(steps):
            a=alpha*(1-i/steps); c.setFillColor(Color(0.05,0.08,0.06,a))
            c.rect(0,y0+(y1-y0)*i/steps,PW,(y1-y0)/steps+0.5,stroke=0,fill=1)
    def qr(s,url,x,y,size):
        w=QrCodeWidget(url); w.barLevel='M'; b=w.getBounds(); bw,bh=b[2]-b[0],b[3]-b[1]
        dr=Drawing(size,size,transform=[size/bw,0,0,size/bh,0,0]); dr.add(w); renderPDF.draw(dr,s.c,x,y)
        s.c.linkURL(url,(x,y,x+size,y+size),relative=0)

def layouts(ims,W,H):
    """ims: list of (path,aspect,pxw). returns best list of rects (x,y_from_top,w,h)"""
    a=[t[1] for t in ims]; n=len(a)
    def row(Wx,items,x=0,y=0):
        h=(Wx-G*(len(items)-1))/sum(a[i] for i in items); r=[];xx=x
        for i in items: r.append((i,xx,y,a[i]*h,h)); xx+=a[i]*h+G
        return r,h
    opts=[]
    if n==1: opts.append(lambda Wx:([(0,0,0,Wx,Wx/a[0])],Wx/a[0]))
    if n>=2: opts.append(lambda Wx:row(Wx,list(range(n))))
    if n==2:
        def col2(Wx): h0=Wx/a[0];h1=Wx/a[1]; return [(0,0,0,Wx,h0),(1,0,h0+G,Wx,h1)],h0+G+h1
        opts.append(col2)
    if n==3:
        def toprow(Wx):
            h0=Wx/a[0]; r,h=row(Wx,[1,2],0,h0+G); return [(0,0,0,Wx,h0)]+r,h0+G+h
        def leftcol(Wx):
            k=1/a[1]+1/a[2]; wl=((Wx-G)*k+G)/(1/a[0]+k); wr=Wx-G-wl
            if wr<=0.5*inch: return None
            h1=wr/a[1]; return [(0,0,0,wl,wl/a[0]),(1,wl+G,0,wr,h1),(2,wl+G,h1+G,wr,wr/a[2])],wl/a[0]
        opts+= [toprow,leftcol]
    best=None
    for f in opts:
        lo,hi=0.5*inch,W
        if f(hi) is None: continue
        for _ in range(40):
            mid=(lo+hi)/2; r=f(mid)
            ok = r is not None and r[1]<=H and all(w<=ims[i][2]/250*inch for i,x,y,w,h in r[0])
            if ok: lo=mid
            else: hi=mid
        r=f(lo)
        if r is None: continue
        areas=[w*h for i,x,y,w,h in r[0]]
        score=sum(math.sqrt(A) for A in areas)+ (0.6*math.sqrt(areas[0]) if n>1 else 0)
        if best is None or score>best[0]: best=(score,r,lo)
    return best[1][0],best[2]

def obs_page(bk,story,oid,idx,total,pagekey):
    c=bk.c; l,r,b,t=bk.box(); W=r-l; bk.mark(pagekey)
    o=O[oid]; sci,common,note=o[1],o[2],o[3]
    qs=0.68*inch
    url=f'https://www.inaturalist.org/observations/{oid}'
    qx = r-qs if bk.recto else l
    bk.qr(url,qx,t-qs,qs)
    c.setFont('Fig',5.8); c.setFillColor(DIM); c.drawCentredString(qx+qs/2,t-qs-7,f'iNat {oid}')
    tx = l if bk.recto else l+qs+0.22*inch; tw=W-qs-0.22*inch
    meta=f"{fdate(oid).upper()}, 2026   ·   {ftime(oid)}   ·   {idx} OF {total}"
    bk.text(tx,t-8,meta,'FigS',7.5,GOLD,cs=0.9)
    y=t-14
    st=ParagraphStyle('t',fontName='Disp',fontSize=25,leading=28,textColor=INK)
    y-=bk.para(esc(common),tx,y-4,tw,st)+4
    ss=ParagraphStyle('s',fontName='Ital',fontSize=11.5,leading=14,textColor=DIM)
    y-=bk.para(esc(sci),tx,y-2,tw,ss)+2
    y=min(y,t-qs-14)
    if note.strip():
        ns=ParagraphStyle('n',fontName='Body',fontSize=9.8,leading=14.2,textColor=INK)
        y-=12
        y-=bk.para('<br/>'.join(esc(x) for x in note.strip().split('\n')),l,y,W*0.94,ns)
    y-=0.22*inch
    ph=picks(oid)
    ims=[(img(p),size(p)[0]/size(p)[1],size(p)[0]) for p in ph]
    rects,used=layouts(ims,W,y-b)
    off=l+(W-used)/2
    for i,x,yy,w,h in rects:
        c.drawImage(ims[i][0],off+x,y-yy-h,w,h); figlabel(bk,ph[i],off+x,y-yy-h); bk.figpage.setdefault(ph[i],bk.n)
        if SRC[str(ph[i])][0]=='inat': bk.lowres.append((oid,ph[i]))
        bk.placed.append((oid,ph[i],size(ph[i])[0]/(w/inch)))
    bk.used_photos+=len(ph)
    bk.end()

def story_opener(bk,story):
    c=bk.c; l,r,b,t=bk.box(); W=r-l; bk.mark('s:'+story['id'])
    bk.text(l,t-8,story['g'].upper(),'FigS',8,GOLD,cs=1.4)
    y=t-20
    y-=bk.para(esc(story['n']),l,y-6,W,ParagraphStyle('h',fontName='Disp',fontSize=40,leading=44,textColor=INK))+6
    y-=bk.para(esc(story['s'])+(f"   ·   {esc(story['tag'])}" if story.get('tag') else ''),l,y-2,W,ParagraphStyle('s',fontName='DispI',fontSize=17,leading=21,textColor=DIM))+2
    obs=story['o']; first,last=min(obs,key=dt),max(obs,key=dt)
    span=fdate(first) if dt(first)[:10]==dt(last)[:10] else f"{fdate(first)} – {fdate(last)}"
    nph=sum(len(O[o][4]) for o in obs)
    y-=16; bk.text(l,y-9,f"{len(obs)} observation{'s' if len(obs)>1 else ''}   ·   {span}, 2026   ·   {nph} photos taken",'Fig',9.5,DIM)
    y-=30
    c.setStrokeColor(RULE); c.setLineWidth(0.6); c.line(l,y,r,y); y-=0.25*inch
    n=len(obs); H=y-b; lab=0.42*inch
    best=None
    for cols in range(1,6):
        rows=math.ceil(n/cols); side=min((W-G*(cols-1))/cols,(H-rows*(lab+G))/rows)
        if best is None or side>best[1]+0.01: best=(cols,side)
    cols,side=best; side=min(side,3.4*inch)
    gw=cols*side+(cols-1)*G*1.4; x0=l+(W-gw)/2
    for k,oid in enumerate(obs):
        rr,cc=divmod(k,cols); x=x0+cc*(side+G*1.4); yy=y-rr*(side+lab+G)
        hero=abs(O[oid][4][0]); c.drawImage(sq(hero),x,yy-side,side,side)
        c.linkRect('',f'o:{oid}',(x,yy-side,x+side,yy),relative=0)
        bk.text(x,yy-side-11,f"{fdate(oid).upper()}",'FigS',7,GOLD,cs=0.8)
        bk.text(x+side,yy-side-11,f"Fig. {FIG[hero]}",'Fig',6.5,DIM,right=True)
        nm=O[oid][2]
        if nm.lower()!=story['n'].lower():
            c.setFont('Ital',7.5); c.setFillColor(DIM)
            t2=nm
            while c.stringWidth(t2,'Ital',7.5)>side and len(t2)>4: t2=t2[:-2]+'…'
            c.drawString(x,yy-side-21,t2)
    bk.end()

def o_of(p):
    return next(k for k,v in O.items() if p in [abs(x) for x in v[4]])
def g_nophoto(g): return g=='Human'
def divider(bk,group,stories):
    c=bk.c; bk.mark('g:'+group)
    cand=[abs(O[stories[0]['cover']][4][0])]+[abs(O[o][4][0]) for st in stories for o in st['o'] if O[o][4][0]>0]
    cand=[p for p in cand if SRC[str(p)][0]!='inat' and o_of(p) not in SUPPORT]
    if g_nophoto(group) or not cand:
        c.setFillColor(HexColor('#16211a')); c.rect(0,0,PW,PH,stroke=0,fill=1)
    else:
        bk.bleedimg(img(cand[0]),0.45,0.85,'g_'+re.sub(r'\W','',group))
        c.setFont('Fig',7); c.setFillColor(Color(1,1,1,0.75)); xr=bk.x0+TW-(OUT if bk.recto else INN)
        c.drawRightString(xr,B+0.45*inch,f'Fig. {FIG[cand[0]]}')
    l=bk.x0+(INN if bk.recto else OUT)
    bk.text(l,B+1.55*inch,group,'Disp',50,white)
    c.setFont('Fig',10.5); c.setFillColor(Color(1,1,1,0.85))
    c.drawString(l,B+1.15*inch,'   ·   '.join(s['n'] for s in stories))
    c.showPage(); bk.n+=1

def build(path,pm):
    number_figs(); bk=Book(path,pm); bk.figpage={}; bk.lowres=[]; bk.placed=[]; bk.used_photos=0; c=bk.c
    # 1 cover / title
    bk.bleedimg(img(abs(O[405318852][4][0])),0.5,0.88,'cover')
    l=INN
    bk.text(l,B+0.95*inch,'BY JACOB HADJIYANIS, ASSISTED BY CLAUDE','FigS',9.5,Color(1,1,1,0.85),cs=1.6)
    bk.text(l,B+1.4*inch,'Fall 2026','DispI',24,Color(1,1,1,0.92))
    p=Paragraph("Map of Saint John's Arboretum<br/>Mycology Timeseries",ParagraphStyle('c',fontName='Disp',fontSize=38,leading=43,textColor=white)); _,h=p.wrap(TW-INN-OUT,1000); p.drawOn(c,l,B+1.85*inch)
    c.showPage(); bk.n+=1
    # 2 colophon
    l,r,b,t=bk.box(); W=r-l
    cs=ParagraphStyle('k',fontName='Body',fontSize=9,leading=13.5,textColor=INK,spaceAfter=7)
    txt=["<b>Map of Saint John's Arboretum Mycology Timeseries, Fall 2026</b>",
     "By Jacob Hadjiyanis, assisted by Claude.",
     "Photographs and field notes by Jacob Hadjiyanis, Saint John's Arboretum, Collegeville, Minnesota, September 27 – November 7, 2026. Every photograph was taken on a Samsung Galaxy S24 Ultra.",
     "Photographs and text are licensed under Creative Commons Attribution 4.0 (CC BY 4.0). Credit: Jacob Hadjiyanis.",
     "Each observation page carries a QR code to its record on iNaturalist (observer: ieatfrogsandbugsanddirt), where identifications, locations and every photo of the visit live. Full-resolution photographs are on Wikimedia Commons as User:Manly unicorn 496. All links are listed at the back of the book.",
     "Project files, scripts and source for this book: github.com/bapbapbapbap/Minnesota-2026-fall-mushroom-flush",
     f"This book shows up to three photographs per visit: the photo the observation leads with on iNaturalist, plus two more. Every photograph carries a figure number; the Image sources list at the back gives each figure's iNaturalist and Wikimedia Commons link.",
     f"Cover: Fig. {FIG[abs(O[405318852][4][0])]}, golden pholiota, October 2, 2026."]
    yy=b+3.2*inch
    for p in txt: yy-=bk.para(p,l,yy,W*0.8,cs)+7
    bk.end(num=False)
    # 3 contents
    l,r,b,t=bk.box(); W=r-l; bk.mark('contents')
    bk.text(l,t-30,'Contents','Disp',30,INK); y=t-75
    def line(label,key,font,size,indent=0,col=INK):
        nonlocal y
        pg=str(pm.get(key,'')); c.setFont(font,size); c.setFillColor(col); c.drawString(l+indent,y,label)
        c.setFont('Fig',size-1); c.setFillColor(DIM); c.drawRightString(r,y,pg)
        if pg: c.linkRect('',key,(l,y-3,r,y+size),relative=0)
    for g in GROUPS:
        sts=[s for s in S if s['g']==g]
        y-=6; line(g,'g:'+g,'Disp',15); y-=21
        for s in sts: line(s['n'],'s:'+s['id'],'Body',10.5,0.25*inch); y-=16
        y-=8
    y-=6; line('About the photographs','about','Disp',15); y-=24
    line('Index of links','index','Disp',15); y-=24
    line('Image sources','figs','Disp',15)
    bk.end()
    # body
    for g in GROUPS:
        sts=[s for s in S if s['g']==g]
        c.bookmarkPage('g:'+g); c.addOutlineEntry(g,'g:'+g,0)
        if not bk.recto: bk.end(num=False)   # dividers open on a right-hand page
        c.bookmarkPage('g:'+g)
        divider(bk,g,sts)
        for s in sts:
            c.bookmarkPage('s:'+s['id']); c.addOutlineEntry(s['n'],'s:'+s['id'],1)
            story_opener(bk,s)
            for k,oid in enumerate(s['o'],1):
                c.bookmarkPage(f'o:{oid}')
                obs_page(bk,s,oid,k,len(s['o']),f'o:{oid}')
    # about
    l,r,b,t=bk.box(); W=r-l; c.bookmarkPage('about'); c.addOutlineEntry('About the photographs','about',0); bk.mark('about')
    bk.text(l,t-30,'About the photographs','Disp',28,INK)
    md=open(f'{P}/notes.md',encoding='utf-8').read().split('## How these photos got to Wikimedia Commons')[1]
    paras=[x.strip() for x in md.split('\n\n') if x.strip() and not x.strip().startswith('Scripts')]
    y=t-62; ab=ParagraphStyle('a',fontName='Body',fontSize=9.4,leading=13.6,textColor=INK)
    for p in paras:
        p=esc(p); p=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',p); p=re.sub(r'\[(.+?)\]\((.+?)\)',r'\1',p); p=re.sub(r'`(.+?)`',r'\1',p)
        y-=bk.para(p,l,y,W,ab)+8
    bk.end()
    # index of links
    def idxpage(first):
        l,r,b,t=bk.box()
        if first:
            c.bookmarkPage('index'); c.addOutlineEntry('Index of links','index',0); bk.mark('index')
            bk.text(l,t-30,'Index of links','Disp',28,INK)
            y=t-58
            for lab,u in [('All observations on iNaturalist','https://www.inaturalist.org/observations?user_id=ieatfrogsandbugsanddirt&verifiable=any'),('All time series on Wikimedia Commons',SERIES_ROOT),('Project repository (GitHub)','https://github.com/bapbapbapbap/Minnesota-2026-fall-mushroom-flush')]:
                bk.text(l,y,lab,'FigS',8,INK); c.setFont('Fig',7.6); c.setFillColor(GOLD); c.drawString(l+1.95*inch,y,u.replace('https://','')); c.linkURL(u,(l,y-2,r,y+8),relative=0); y-=13
            return l,r,b,y-14
        return l,r,b,t-10
    l,r,b,y=idxpage(True)
    for g in GROUPS:
        for s in [s for s in S if s['g']==g]:
            need=36+13*len(s['o'])
            if y-need<b: bk.end(); l,r,b,y=idxpage(False)
            bk.text(l,y,f"{s['n']}",'Disp',12.5,INK); bk.text(r,y,g.upper(),'FigS',6.5,DIM,cs=1,right=True); y-=13
            su=SERIESURL.get(s['n']) or next((COMMONS[o] for o in s['o'] if o in COMMONS),None)
            if su:
                c.setFont('Fig',7.4); c.setFillColor(DIM); c.drawString(l,y,'Commons gallery'); c.setFillColor(GOLD); c.drawString(l+0.95*inch,y,su.replace('https://',''))
                c.linkURL(su,(l,y-2,r,y+8),relative=0); y-=13
            for oid in s['o']:
                u=f'inaturalist.org/observations/{oid}'
                c.setFont('Fig',7.6); c.setFillColor(DIM); c.drawString(l,y,fdate(oid))
                c.setFillColor(INK); c.setFont('Body',8); c.drawString(l+0.5*inch,y,O[oid][2])
                c.setFont('Fig',7.6); c.setFillColor(GOLD); c.drawString(l+2.45*inch,y,u); c.linkURL('https://www.'+u,(l+2.45*inch,y-2,l+4.6*inch,y+8),relative=0)
                c.setFillColor(DIM); c.drawRightString(r,y,'p. '+str(pm.get(f'o:{oid}','')))
                y-=12.5
            y-=11
    bk.end()
    # image sources
    l,r,b,t=bk.box(); c.bookmarkPage('figs'); c.addOutlineEntry('Image sources','figs',0); bk.mark('figs')
    bk.text(l,t-30,'Image sources','Disp',28,INK)
    bk.para('Every photograph in this book, by figure number. All photographs by Jacob Hadjiyanis, CC BY 4.0. Each has an iNaturalist photo page and, where a full-resolution original exists, a Wikimedia Commons file page.',l,t-44,r-l,ParagraphStyle('i',fontName='Body',fontSize=8.6,leading=12,textColor=DIM))
    y=t-84; ind=0.42*inch
    for p,n in sorted(FIG.items(),key=lambda kv:kv[1]):
        if y-30<b: bk.end(); l,r,b,t=bk.box(); y=t-10
        o=o_of(p)
        c.setFont('FigS',8.5); c.setFillColor(GOLD); c.drawRightString(l+ind-10,y,str(n))
        c.setFont('Bold',8.3); c.setFillColor(INK); nm=O[o][2]; c.drawString(l+ind,y,nm)
        xx=l+ind+c.stringWidth(nm,'Bold',8.3)
        c.setFont('Ital',8.3); c.setFillColor(DIM); c.drawString(xx,y,'  '+O[o][1]); xx+=c.stringWidth('  '+O[o][1],'Ital',8.3)
        c.setFont('Fig',7.6); c.drawString(xx,y,f"   {fdate(o)}, 2026   ·   p. {pm.get('fig:'+str(p),'')}")
        y-=10
        for lab,u in [('iNaturalist',f'inaturalist.org/photos/{p}'),('Wikimedia Commons',CFILE.get(str(p)))]:
            c.setFont('Fig',6.6); c.setFillColor(DIM); c.drawString(l+ind,y,lab)
            if u:
                fs=6.6
                while c.stringWidth(u,'Fig',fs)>r-(l+ind+0.95*inch) and fs>5: fs-=0.1
                c.setFont('Fig',fs); c.setFillColor(INK); c.drawString(l+ind+0.95*inch,y,u); c.linkURL('https://'+u,(l+ind+0.95*inch,y-2,r,y+7),relative=0)
            else:
                c.setFont('Ital',6.6); c.drawString(l+ind+0.95*inch,y,'not on Commons')
            y-=8.6
        y-=6
    bk.end()
    for p,pg in bk.figpage.items(): bk.newpm['fig:'+str(p)]=pg
    if (bk.n-1)%2: bk.end(num=False)
    c.save()
    return bk

pm={}
for rnd in range(2):
    bk=build(f'{BK}/book.pdf',pm); pm=bk.newpm
print('pages',bk.n-1,'photos placed',bk.used_photos,'lowres',bk.lowres)
print('min effective ppi',sorted(bk.placed,key=lambda x:x[2])[:5])
with open(f'{BK}/picks.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['story','obs','date','name','photos_in_book','sources','page'])
    for s in S:
        for oid in s['o']: ph=picks(oid); w.writerow([s['n'],oid,dt(oid),O[oid][2],' '.join(map(str,ph)),' '.join(SRC[str(p)][0] for p in ph),pm.get(f'o:{oid}')])

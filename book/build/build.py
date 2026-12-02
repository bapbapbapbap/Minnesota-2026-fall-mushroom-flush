"""Print build, flowing layout. Several visits per page, justified photo rows that
stretch to fill each page, photo choice per visit from picks.json.
Run after prep.py:  python3 build.py [output.pdf]"""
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
from PIL import Image
from datetime import date

HOME=os.path.expanduser('~')
# BOOK_WORK: work folder (holds img/, data.json, S.js, fonts/). PORTFOLIO: the portfolio folder (index.html, notes.md, commons-upload/).
BK=os.environ.get('BOOK_WORK',os.path.dirname(os.path.abspath(__file__))); P=os.environ.get('PORTFOLIO',f'{HOME}/mnt/timeseries porfolio')
HERE=os.path.dirname(os.path.abspath(__file__))
F=f'{BK}/fonts'
for n,f in [('Disp','Lit-Disp'),('DispI','Lit-DispItal'),('Body','Lit-Body'),('Bold','Lit-Bold'),('Ital','Lit-Ital'),('Fig','Fig-Reg'),('FigS','Fig-Semi')]:
    pdfmetrics.registerFont(TTFont(n,f'{F}/{f}.ttf'))
addMapping('Body',0,0,'Body');addMapping('Body',1,0,'Bold');addMapping('Body',0,1,'Ital');addMapping('Body',1,1,'Bold')

INK=HexColor('#1c201b'); DIM=HexColor('#6a7165'); GOLD=HexColor('#9c6d14'); RULE=HexColor('#d9d6cc')
TW,TH=8.5*inch,11*inch; B=0.125*inch; PW,PH=TW+B,TH+2*B
TOP,BOT,OUT,INN=0.6*inch,0.72*inch,0.55*inch,0.75*inch
G=0.07*inch          # gap between photos
BLOCKGAP=0.3*inch   # gap between visits on a page
PPI=330              # photos are resampled to this many pixels per inch at their printed size

d=json.load(open(f'{BK}/data.json')); O={int(k):v for k,v in d['O'].items()}; SRC=d['src']
s_js=open(f'{BK}/S.js',encoding='utf-8').read()
s_js=s_js[s_js.index('['):s_js.rindex(']')+1]
s_js=re.sub(r'([{,]\s*)(\w+):',r'\1"\2":',s_js)
S=json.loads(s_js)
GROUPS=[]
for s in S:
    if s['g'] not in GROUPS: GROUPS.append(s['g'])
PICKS={int(k):v for k,v in json.load(open(f'{HERE}/picks.json')).items() if not k.startswith('_')}
STORY=json.load(open(f'{HERE}/stories.json',encoding='utf-8'))
GRADES=json.load(open(f'{HERE}/grades.json',encoding='utf-8')); RG=set(GRADES['research'])
BLIPS={k:v for k,v in json.load(open(f'{HERE}/blips.json',encoding='utf-8')).items() if not k.startswith('_')}
VERSION='Version 3, December 2026.'
DOI='10.5281/zenodo.24735472'
def ital(t): return re.sub(r'\*(.+?)\*',r'<i>\1</i>',esc(t))
def blip_html(b): return ital(b['text'])+'<br/><font name="Fig" size="7">\u2014 '+'; '.join(ital(l) for l,_ in b['sources'])+'</font>'
def blip_sources():
    seen={}
    for k in BLIPS:
        for b in BLIPS[k]:
            for l,u in b['sources']: seen.setdefault(u,l)
    return [(l,u) for u,l in seen.items()]
def sci_line(oid):
    """scientific name, marked when the visit is research grade on iNaturalist (see grades.json)"""
    return esc(O[oid][1])+('   \u00b7   <font name="Body">research grade</font>' if oid in RG else '')
FIX=[("Appologies","Apologies"),("Scot's pine","Scots pine")]
def note_of(oid):
    t=O[oid][3]
    for a,b in FIX: t=t.replace(a,b)
    return t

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

EXTRA={}          # photos added automatically to fill pages that would otherwise end half empty
GROW=True
def picks(oid):
    ph=[abs(p) for p in O[oid][4]]
    ix=sorted(set(PICKS.get(oid,[0]))|set(EXTRA.get(oid,[])))
    return [ph[i] for i in ix if i<len(ph)]

FIG={}
def number_figs():
    FIG.clear()
    for g in GROUPS:
        for s_ in [x for x in S if x['g']==g]:
            for o in s_['o']:
                for p in picks(o):
                    if p not in FIG: FIG[p]=len(FIG)+1
def img(p): return f'{BK}/img/{p}.jpg'
_sz={}
def size(p):
    if p not in _sz: _sz[p]=Image.open(img(p)).size
    return _sz[p]
def aspect(p): w,h=size(p); return w/h
def placed(p,w_pt):
    """copy of photo p resampled for printing w_pt wide at PPI (never upscaled)"""
    W0,H0=size(p); want=round(w_pt/72*PPI)
    if want>=W0*0.9: return img(p)
    want=int(math.ceil(want/40)*40); out=f'{BK}/img/r{want}_{p}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); icc=im.info.get('icc_profile')
        im.resize((want,round(H0*want/W0)),Image.LANCZOS).save(out,quality=90,icc_profile=icc)
    return out
def sq(p):
    out=f'{BK}/img/sq_{p}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); w,h=im.size; m=min(w,h)
        im.crop(((w-m)//2,(h-m)//2,(w-m)//2+m,(h-m)//2+m)).resize((600,600),Image.LANCZOS).save(out,quality=90)
    return out

def dt(oid): return O[oid][0]
def d_of(oid): y,m,dd=map(int,dt(oid)[:10].split('-')); return date(y,m,dd)
def fdate(oid): x=d_of(oid); return x.strftime('%b ')+str(x.day)
def ftime(oid):
    h,mi=map(int,dt(oid)[11:16].split(':')); return f"{(h%12) or 12}:{mi:02d} {'AM' if h<12 else 'PM'}"
def esc(t): return t.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

class Book:
    def __init__(s,path,pagemap):
        s.c=canvas.Canvas(path,pagesize=(PW,PH),initialFontName='Body',initialFontSize=10,initialLeading=12)
        s.n=1; s.pm=pagemap; s.newpm={}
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
            y=B+0.38*inch
            if s.recto: c.drawRightString(s.x0+TW-OUT,y,str(s.n))
            else: c.drawString(s.x0+OUT,y,str(s.n))
        c.showPage(); s.n+=1
    def mark(s,key): s.newpm.setdefault(key,s.n)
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
    def qr(s,url,x,y,size):
        w=QrCodeWidget(url); w.barLevel='M'; b=w.getBounds(); bw,bh=b[2]-b[0],b[3]-b[1]
        dr=Drawing(size,size,transform=[size/bw,0,0,size/bh,0,0]); dr.add(w); renderPDF.draw(dr,s.c,x,y)
        s.c.linkURL(url,(x,y,x+size,y+size),relative=0)

def figlabel(c,p,x,y):
    t=str(FIG.get(p,0)); c.setFont('FigS',6.3); w=c.stringWidth(t,'FigS',6.3)+6
    c.setFillColor(Color(0.07,0.09,0.07,0.72)); c.roundRect(x+3.5,y+3.5,w,9.5,2,stroke=0,fill=1)
    c.setFillColor(white); c.drawString(x+6.5,y+6.3,t)

# ---------- justified photo rows ----------
def jrows(asp,W,T,Tfirst,hmax):
    """split photos (in order) into rows that each span the full width; row heights
    as close as possible to T (Tfirst for the first row). returns [(idx list, h, w_used)]"""
    n=len(asp); INF=float('inf'); best=[(0,[])]+[(INF,None)]*n
    for i in range(n):
        if best[i][0]==INF: continue
        for j in range(i+1,min(n,i+5)+1):
            seg=list(range(i,j)); h=(W-G*(len(seg)-1))/sum(asp[k] for k in seg)
            tgt=Tfirst if i==0 else T; cap=min(hmax,tgt*1.55)
            full=h<=cap; hh=min(h,cap)
            cost=((hh-tgt)/tgt)**2*len(seg)
            if not full: cost+= 0.6 if j==n else 50
            if best[i][0]+cost<best[j][0]:
                best[j]=(best[i][0]+cost,best[i][1]+[(seg,hh,sum(asp[k] for k in seg)*hh+G*(len(seg)-1))])
    return best[n][1]

QS=0.56*inch
ST_T=ParagraphStyle('t',fontName='Disp',fontSize=17,leading=19.5,textColor=INK)
ST_S=ParagraphStyle('s',fontName='Ital',fontSize=10,leading=12.5,textColor=DIM)
ST_N=ParagraphStyle('n',fontName='Body',fontSize=9,leading=12.6,textColor=INK)

class Visit:
    def __init__(v,story,oid,idx):
        v.story=story; v.oid=oid; v.idx=idx; v.ph=picks(oid); v.asp=[aspect(p) for p in v.ph]
        first=min(story['o'],key=dt); v.day=(d_of(oid)-d_of(first)).days
    def header(v,W):
        tw=W-QS-0.18*inch; h=11
        h+=Paragraph(esc(O[v.oid][2]),ST_T).wrap(tw,9999)[1]+1
        h+=Paragraph(sci_line(v.oid),ST_S).wrap(tw,9999)[1]
        n=note_of(v.oid).strip()
        nh=Paragraph('<br/>'.join(esc(x) for x in n.split('\n')),ST_N).wrap(tw,9999)[1]+5 if n else 0
        return max(h+nh,QS+10)+0.1*inch
    def height(v,W,T,hmax):
        rows=jrows(v.asp,W,T,T*1.45,hmax)
        return v.header(W)+sum(r[1] for r in rows)+G*(len(rows)-1), rows
    def draw(v,bk,l,ytop,W,rows):
        c=bk.c; oid=v.oid; o=O[oid]; c.bookmarkPage(f'o:{oid}'); bk.mark(f'o:{oid}')
        tw=W-QS-0.18*inch
        url=f'https://www.inaturalist.org/observations/{oid}'
        bk.qr(url,l+W-QS,ytop-QS,QS)
        c.setFont('Fig',5.6); c.setFillColor(DIM); c.drawCentredString(l+W-QS/2,ytop-QS-6.5,f'iNat {oid}')
        n=len(v.story['o'])
        meta=f"{fdate(oid).upper()}, 2026   ·   {ftime(oid)}   ·   " + (f"DAY {v.day}   ·   " if n>1 else '') + f"VISIT {v.idx} OF {n}"
        bk.text(l,ytop-7,meta,'FigS',7.2,GOLD,cs=0.8)
        y=ytop-11
        y-=bk.para(esc(o[2]),l,y,tw,ST_T)+1
        y-=bk.para(sci_line(oid),l,y,tw,ST_S)
        nt=note_of(oid).strip()
        if nt: y-=5; y-=bk.para('<br/>'.join(esc(x) for x in nt.split('\n')),l,y,tw,ST_N)
        y=min(y,ytop-QS-10)-0.1*inch
        for seg,h,wu in rows:
            x=l+(W-wu)/2
            for k in seg:
                p=v.ph[k]; w=v.asp[k]*h
                c.drawImage(placed(p,w),x,y-h,w,h); figlabel(c,p,x,y-h)
                bk.figpage.setdefault(p,bk.n); bk.placed.append((oid,p,size(p)[0]/(w/inch),w/inch,h/inch))
                x+=w+G
            y-=h+G
        bk.used_photos+=len(v.ph)

def comps(n,mx=5):
    if n==0: yield []; return
    for k in range(1,min(n,mx)+1):
        for rest in comps(n-k,mx): yield [k]+rest

MINROW=1.55*inch
MINFLOOR=1.5*inch  # no photo prints shorter than this   # smallest row height accepted when packing visits onto a page
def options(v,W,Hmax):
    """every way to break the visit's photos into full-width rows: (photo height, rows)"""
    seen={}
    for cp in comps(len(v.asp)):
        rows=[];i=0
        for k in cp:
            seg=list(range(i,i+k)); h=(W-G*(k-1))/sum(v.asp[j] for j in seg); rows.append((seg,h)); i+=k
        if min(h for _,h in rows)<1.0*inch: continue
        ph=sum(h for _,h in rows)+G*(len(rows)-1)
        key=round(ph/inch,2)
        # prefer a big lead photo: fewer photos in the first row
        if key not in seen or len(rows[0][0])<len(seen[key][1][0][0]): seen[key]=(ph,rows)
    o=sorted(seen.values(),key=lambda x:x[0])
    ok=[x for x in o if max(h for _,h in x[1])<=0.72*Hmax] or o[:1]
    if len(ok)>14: ok=[ok[round(i*(len(ok)-1)/13)] for i in range(14)]
    return ok

def arrange(visits,W,H):
    """choose a row split for each visit and one scale factor so the page is as full as possible.
    returns (score, s, [(header_h, rows)]) or None"""
    import itertools
    hd=[v.header(W) for v in visits]
    A=H-sum(hd)-BLOCKGAP*(len(visits)-1)
    if A<=0: return None
    opts=[sorted(options(v,W,H),key=lambda o:o[0]) for v in visits]
    best=None
    for combo in itertools.product(*opts):
        P=sum(o[0] for o in combo)
        s=min(1,A/P)
        if s<0.6: continue
        main=[h for v,o in zip(visits,combo) if v.oid not in SUPPORT for _,h in o[1]] or [h for o in combo for _,h in o[1]]
        side=[h for v,o in zip(visits,combo) if v.oid in SUPPORT for _,h in o[1]]
        minrow=min(main)*s
        if minrow<MINFLOOR or (side and min(side)*s<1.1*inch): continue
        area=P*s*s
        lead=sum(o[1][0][1]/len(o[1][0][0]) for o in combo)*s*0.5
        score=area+lead
        if best is None or score>best[0]: best=(score,s,list(zip(hd,[o[1] for o in combo])),minrow,P*s)
    if best is None and len(visits)==1:
        o=min(opts[0],key=lambda o:o[0]); s=A/o[0]
        best=(0,s,[(hd[0],o[1])],min(h for _,h in o[1])*s,A)
    return best

ST_STORY=ParagraphStyle('st',fontName='Body',fontSize=10.3,leading=15,textColor=INK,spaceAfter=6)
ST_BLIP=ParagraphStyle('bl',fontName='Body',fontSize=8.6,leading=12.4,textColor=DIM,spaceAfter=6)
def story_paras(bk,key):
    t=STORY.get(key,'').strip()
    t=re.sub(r'\{page:([^}]+)\}',lambda m:str(bk.pm.get(m.group(1),'00')),t)
    return [esc(p.strip()) for p in t.split('\n\n') if p.strip()]
def paras_h(ps,w,style):
    return sum(Paragraph(p,style).wrap(w,9999)[1]+style.spaceAfter for p in ps)
def story_header(bk,story,l,ytop,W,draw=True):
    """title, stats and a dated strip of every visit. returns height used"""
    c=bk.c; obs=story['o']; y=ytop
    if draw:
        bk.mark('s:'+story['id']); c.bookmarkPage('s:'+story['id'])
        bk.text(l,y-8,story['g'].upper(),'FigS',7.5,GOLD,cs=1.4)
    y-=16
    hs=ParagraphStyle('h',fontName='Disp',fontSize=31,leading=34,textColor=INK)
    h=Paragraph(esc(story['n']),hs).wrap(W,999)[1]
    if draw: bk.para(esc(story['n']),l,y,W,hs)
    y-=h+1
    sub=esc(story['s'])+(f"   ·   {esc(story['tag'])}" if story.get('tag') else '')
    ss=ParagraphStyle('s',fontName='DispI',fontSize=14,leading=17,textColor=DIM)
    h=Paragraph(sub,ss).wrap(W,999)[1]
    if draw: bk.para(sub,l,y,W,ss)
    y-=h+5
    first,last=min(obs,key=dt),max(obs,key=dt)
    span=fdate(first) if dt(first)[:10]==dt(last)[:10] else f"{fdate(first)} – {fdate(last)}"
    days=(d_of(last)-d_of(first)).days
    nph=sum(len(O[o][4]) for o in obs); nin=sum(len(picks(o)) for o in obs)
    stat=f"{len(obs)} visit{'s' if len(obs)>1 else ''}   ·   {span}, 2026" + (f"   ·   {days} days" if days else '') + f"   ·   {nph} photos taken, {nin} shown"
    if draw: bk.text(l,y-9,stat,'Fig',8.6,DIM)
    y-=21
    ps=story_paras(bk,story['id']); tw=W
    if ps:
        for p in ps:
            if draw: bk.para(p,l,y,tw,ST_STORY)
            y-=Paragraph(p,ST_STORY).wrap(tw,9999)[1]+ST_STORY.spaceAfter
    for b in BLIPS.get(story['id'],[]):
        bh=blip_html(b)
        if draw: bk.para(bh,l,y,tw*0.86,ST_BLIP)
        y-=Paragraph(bh,ST_BLIP).wrap(tw*0.86,9999)[1]+ST_BLIP.spaceAfter
    if ps or BLIPS.get(story['id']): y-=6
    if len(obs)>1:
        side=min((W-G*(len(obs)-1))/len(obs),0.95*inch)
        if draw:
            for k,oid in enumerate(obs):
                x=l+k*(side+G); hero=picks(oid)[0]
                c.drawImage(sq(hero),x,y-side,side,side)
                c.linkRect('',f'o:{oid}',(x,y-side,x+side,y),relative=0)
                bk.text(x,y-side-9,fdate(oid).upper(),'FigS',6.3,GOLD,cs=0.5)
                dd=(d_of(oid)-d_of(first)).days
                c.setFont('Fig',6); c.setFillColor(DIM); c.drawRightString(x+side,y-side-9,f'day {dd}')
                nm=O[oid][2]
                if nm.lower()!=story['n'].lower():
                    c.setFont('Ital',6.6); t2=nm
                    while c.stringWidth(t2,'Ital',6.6)>side and len(t2)>4: t2=t2[:-2]+'…'
                    c.drawString(x,y-side-17,t2)
        y-=side+(22 if any(O[o][2].lower()!=story['n'].lower() for o in obs) else 14)
    if draw:
        c.setStrokeColor(RULE); c.setLineWidth(0.6); c.line(l,y,l+W,y)
    y-=0.2*inch
    return ytop-y

def story_pages(bk,story):
    visits=[Visit(story,o,i) for i,o in enumerate(story['o'],1)]
    first=True
    while visits:
        l,r,b,t=bk.box(); W=r-l
        hh=story_header(bk,story,l,t,W,draw=False) if first else 0
        H=t-b-hh
        page=[visits.pop(0)]; best=arrange(page,W,H)
        while visits and len(page)<4:
            tr=arrange(page+[visits[0]],W,H)
            fill=(sum(h for h,_ in best[2])+best[4]+BLOCKGAP*(len(page)-1))/H
            if tr and (tr[3]>=MINROW or (fill<0.7 and tr[3]>=1.2*inch)): page.append(visits.pop(0)); best=tr
            else: break
        def fillof(bst): return (sum(h for h,_ in bst[2])+bst[4]+BLOCKGAP*(len(page)-1))/H
        while GROW and fillof(best)<0.8:
            v=page[-1]; allix=range(len(O[v.oid][4]))
            have=set(PICKS.get(v.oid,[0]))|set(EXTRA.get(v.oid,[]))
            spare=[i for i in allix if i not in have]
            if not spare: break
            pick=None
            for i in spare:
                EXTRA.setdefault(v.oid,[]).append(i); v.ph=picks(v.oid); v.asp=[aspect(p) for p in v.ph]
                tr=arrange(page,W,H)
                if tr and tr[3]>=MINFLOOR and fillof(tr)>fillof(best)+0.02 and (pick is None or fillof(tr)>fillof(pick[1])): pick=(i,tr)
                EXTRA[v.oid].pop()
            if pick is None:
                v.ph=picks(v.oid); v.asp=[aspect(p) for p in v.ph]; break
            EXTRA[v.oid].append(pick[0]); v.ph=picks(v.oid); v.asp=[aspect(p) for p in v.ph]; best=pick[1]
        if first: story_header(bk,story,l,t,W)
        _,sc,lay,_,used=best
        tot=sum(h for h,_ in lay)+used+BLOCKGAP*(len(page)-1)
        extra=min((H-tot)/(len(page)-1),0.5*inch) if len(page)>1 and H>tot else 0
        y=t-hh
        for k,(v,(h,rows)) in enumerate(zip(page,lay)):
            if k:
                y-=(BLOCKGAP+extra)/2; bk.c.setStrokeColor(RULE); bk.c.setLineWidth(0.5); bk.c.line(l,y,r,y); y-=(BLOCKGAP+extra)/2
            rr=[(seg,hgt*sc,sum(v.asp[j] for j in seg)*hgt*sc+G*(len(seg)-1)) for seg,hgt in rows]
            v.draw(bk,l,y,W,rr); y-=h+sum(x[1] for x in rr)+G*(len(rr)-1)
        bk.end(); first=False

def o_of(p):
    return next(k for k,v in O.items() if p in [abs(x) for x in v[4]])
SUPPORT={406258913,406451182,407925409,413400285,404201726,413400017,403994840,410012355,406200623}
DIVIDER={'Peak fall colors 2026':749742814,'Stinky dick':750706107}   # Oct 11, the gold day
def divider(bk,group,stories):
    c=bk.c; bk.mark('g:'+group)
    cand=[abs(O[stories[0]['cover']][4][0])]+[abs(O[o][4][0]) for st in stories for o in st['o'] if O[o][4][0]>0]
    cand=[p for p in cand if SRC[str(p)][0]!='inat' and o_of(p) not in SUPPORT and p in FIG]
    if group in DIVIDER: cand=[DIVIDER[group]]+cand
    if group=='About the author' or not cand:
        c.setFillColor(HexColor('#16211a')); c.rect(0,0,PW,PH,stroke=0,fill=1)
    else:
        bk.bleedimg(img(cand[0]),0.75,0.94,'g_'+re.sub(r'\W','',group))
        c.setFont('Fig',7); c.setFillColor(Color(1,1,1,0.75)); xr=bk.x0+TW-(OUT if bk.recto else INN)
        c.drawRightString(xr,B+0.45*inch,f'Fig. {FIG.get(cand[0],0)}')
    l=bk.x0+(INN if bk.recto else OUT); Wd=TW-INN-OUT
    fs=50
    while c.stringWidth(group,'Disp',fs)>Wd and fs>24: fs-=1
    bk.text(l,B+1.55*inch,group,'Disp',fs,white)
    c.setFont('Fig',10.5); c.setFillColor(Color(1,1,1,0.85))
    c.drawString(l,B+1.15*inch,'   ·   '.join(s['n'] for s in stories))
    ps=story_paras(bk,'group:'+group)
    if ps:
        st=ParagraphStyle('dv',fontName='Body',fontSize=10.8,leading=15.5,textColor=Color(1,1,1,0.93),spaceAfter=7)
        h=paras_h(ps,Wd*0.82,st); y=B+1.55*inch+fs*0.9+0.25*inch+h
        for p in ps: y-=bk.para(p,l,y,Wd*0.82,st)+st.spaceAfter
    c.showPage(); bk.n+=1

def build(path,pm):
    number_figs(); bk=Book(path,pm); bk.figpage={}; bk.placed=[]; bk.used_photos=0; c=bk.c
    # 1 cover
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
     "By Jacob Hadjiyanis, assisted by Claude. "+VERSION,
     "Photographs and field notes by Jacob Hadjiyanis, Saint John's Arboretum, Collegeville, Minnesota, September 27 – November 7, 2026. Every photograph was taken on a Samsung Galaxy S24 Ultra.",
     "Photographs and text are licensed under Creative Commons Attribution 4.0 (CC BY 4.0). Credit: Jacob Hadjiyanis.",
     "Each visit carries its date, time, and the number of days since the first visit in its series, with a QR code to its record on iNaturalist (observer: ieatfrogsandbugsanddirt), where identifications, locations and every photo of the visit live. Full-resolution photographs are on Wikimedia Commons as User:Manly unicorn 496. All links are listed at the back of the book.",
     f"Identifications are the photographer's. A visit marked <i>research grade</i> has had its identification confirmed by the iNaturalist community as of {date.fromisoformat(GRADES['as_of']).strftime('%B')} {date.fromisoformat(GRADES['as_of']).day}, {date.fromisoformat(GRADES['as_of']).year}; other visits carry the photographer's identification. The QR code on each visit shows its current status.",
     f"DOI: doi.org/{DOI}",
     "Project files, scripts and source for this book: github.com/bapbapbapbap/Minnesota-2026-fall-mushroom-flush",
     f"This book shows {len(FIG)} of the {sum(len(v[4]) for v in O.values())} photographs taken on these visits, each led by the photo its observation leads with on iNaturalist. Every photograph carries a figure number; the Image sources list at the back gives each figure's iNaturalist and Wikimedia Commons link.",
     f"Cover: Fig. {FIG[abs(O[405318852][4][0])]}, golden pholiota, October 2, 2026."]
    yy=b+max(3.4*inch,sum(Paragraph(p,cs).wrap(W*0.8,9999)[1]+7 for p in txt))
    for p in txt: yy-=bk.para(p,l,yy,W*0.8,cs)+7
    bk.end(num=False)
    # 3 contents
    l,r,b,t=bk.box(); W=r-l; bk.mark('contents')
    bk.text(l,t-30,'Contents','Disp',30,INK); y=t-75
    def line(label,key,font,size,indent=0,col=INK):
        pg=str(pm.get(key,'')); c.setFont(font,size); c.setFillColor(col); c.drawString(l+indent,y,label)
        c.setFont('Fig',size-1); c.setFillColor(DIM); c.drawRightString(r,y,pg)
        if pg: c.linkRect('',key,(l,y-3,r,y+size),relative=0)
    line('Introduction','intro','Disp',15); y-=30
    for g in GROUPS:
        sts=[s for s in S if s['g']==g]
        y-=6; line(g,'g:'+g,'Disp',15); y-=21
        for s in sts: line(s['n'],'s:'+s['id'],'Body',10.5,0.25*inch); y-=16
        y-=8
    y-=6; line('About the photographs','about','Disp',15); y-=24
    line('Index of links','index','Disp',15); y-=24
    line('Image sources','figs','Disp',15)
    bk.end()
    # introduction
    l,r,b,t=bk.box(); W=r-l; c.bookmarkPage('intro'); c.addOutlineEntry('Introduction','intro',0); bk.mark('intro')
    bk.text(l,t-30,'Introduction','Disp',30,INK); y=t-66
    st=ParagraphStyle('in',fontName='Body',fontSize=11.5,leading=17.5,textColor=INK,spaceAfter=10)
    for p in story_paras(bk,'intro'): y-=bk.para(p,l,y,W*0.86,st)+st.spaceAfter
    bk.end()
    # body
    for g in GROUPS:
        sts=[s for s in S if s['g']==g]
        c.bookmarkPage('g:'+g); c.addOutlineEntry(g,'g:'+g,0)
        divider(bk,g,sts)
        for s in sts:
            c.addOutlineEntry(s['n'],'s:'+s['id'],1)
            story_pages(bk,s)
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
    srcs=blip_sources()
    if srcs:
        if y-30-22*len(srcs)<b: bk.end(); l,r,b,y=idxpage(False)
        bk.text(l,y,'Sources for the notes in the series openers','Disp',12.5,INK); y-=15
        for lab,u in srcs:
            c.setFont('Body',8); c.setFillColor(INK); c.drawString(l,y,re.sub(r'\*(.+?)\*',r'\1',lab)); y-=10
            uu=u.replace('https://',''); fs=7.2
            while c.stringWidth(uu,'Fig',fs)>r-l and fs>5: fs-=0.1
            c.setFont('Fig',fs); c.setFillColor(GOLD); c.drawString(l,y,uu); c.linkURL(u,(l,y-2,r,y+8),relative=0); y-=12
    bk.end()
    # image sources, two columns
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

if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else os.path.join(BK,'book.pdf')
    pm={}
    for rnd in range(3):
        GROW=(rnd==0)
        bk=build(out,pm); pm=bk.newpm
    print('photos added to fill pages',{k:v for k,v in EXTRA.items()})
    print('pages',bk.n-1,'photos placed',bk.used_photos,'figs',len(FIG))
    sm=sorted(bk.placed,key=lambda x:x[3]*x[4])[:5]; print('smallest prints (in)',[(p,round(a,2),round(b,2)) for o,p,x,a,b in sm])
    print('lowest effective ppi',[(o,p,round(x)) for o,p,x,*_ in sorted(bk.placed,key=lambda x:x[2])[:4]])
    with open(f'{BK}/picks.csv','w',newline='') as f:
        w=csv.writer(f); w.writerow(['story','obs','date','name','photos_in_book','sources','page'])
        for s in S:
            for oid in s['o']: ph=picks(oid); w.writerow([s['n'],oid,dt(oid),O[oid][2],' '.join(map(str,ph)),' '.join(SRC[str(p)][0] for p in ph),pm.get(f'o:{oid}')])

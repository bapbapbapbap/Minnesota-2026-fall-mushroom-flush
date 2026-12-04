"""Print and screen PDFs, book v5: one visit at a time, the lead photo large, time drawn to scale.
Photos from ../photo-picks.csv, text from stories.json, blips.json and the iNaturalist notes,
layout choices from layout.json. Run after prep.py:
  python3 build.py out.pdf print     (8.5x11 with bleed)
  python3 build.py out.pdf screen    (8.5x11, no bleed)
BOOK_WORK: work folder prep.py filled (img/). PORTFOLIO: folder with index.html, commons-upload/*.csv (notes.md comes from this repository).
PPI (default 330) sets the resolution photos are resampled to."""
import json,re,os,csv,math,sys
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, Color, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
ParagraphStyle.defaults.update(fontName='Body',bulletFontName='Body')
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing, STATE_DEFAULTS
STATE_DEFAULTS['fontName']='Body'   # QR drawings would otherwise reference an unembedded Times-Roman
from reportlab.graphics import renderPDF
from PIL import Image, ImageOps, ImageDraw
from datetime import date

HERE=os.path.dirname(os.path.abspath(__file__))
BK=os.environ.get('BOOK_WORK',HERE); P=os.environ.get('PORTFOLIO',os.path.expanduser('~/mnt/timeseries porfolio'))
F=f'{HERE}/fonts'
LAYOUT=json.load(open(f'{HERE}/layout.json',encoding='utf-8'))
for n,f in [('Disp','Lit-Disp'),('DispI','Lit-DispItal'),('Body','Lit-Body'),('Bold','Lit-Bold'),('Ital','Lit-Ital'),('Fig','Fig-Reg'),('FigS','Fig-Semi')]:
    pdfmetrics.registerFont(TTFont(n,f'{F}/{f}.ttf'))
addMapping('Body',0,0,'Body');addMapping('Body',1,0,'Bold');addMapping('Body',0,1,'Ital');addMapping('Body',1,1,'Bold')
addMapping('Fig',0,0,'Fig');addMapping('Fig',0,1,'Ital');addMapping('Fig',1,0,'FigS');addMapping('Fig',1,1,'FigS')   # species names in captions and source lines set in italic

INK=HexColor('#1c201b'); DIM=HexColor('#7a8075'); GOLD=HexColor('#9c6d14'); RULE=HexColor('#d9d6cc'); FAINT=HexColor('#b9bab2')
MODE=sys.argv[2] if len(sys.argv)>2 else 'screen'
TW,TH=8.5*inch,11*inch; B=0.125*inch if MODE=='print' else 0
PW,PH=TW+B,TH+2*B
TOP,BOT,OUT,INN=0.62*inch,1.0*inch,0.62*inch,0.78*inch
G=0.085*inch        # gap between photos, across
VG=0.17*inch        # gap between rows, down (room for the figure number)
PPI=int(os.environ.get("PPI","330"))
TITLE="Fall Flush at Saint John's Arboretum (2026)"
VERSION='Version 5, December 2026.'
DOI='10.5281/zenodo.24735471'   # concept DOI: always resolves to the newest version
JOURNAL='https://www.inaturalist.org/journal/ieatfrogsandbugsanddirt/140603-fall-flush-at-saint-john-s-arboretum-2026-a-free-photo-book'
REPO='github.com/bapbapbapbap/fall-flush-saint-johns-arboretum'

# ---------- data ----------
h=open(f'{P}/index.html',encoding='utf-8').read(); body=h.split('const O =')[1].split('const S =')[0]
O={}
for m in re.finditer(r'(\d+):\[(.*?)\]\],?\n',body): O[int(m.group(1))]=json.loads('['+m.group(2)+']]')
s_js=open(f'{HERE}/S.js',encoding='utf-8').read(); s_js=s_js[s_js.index('['):s_js.rindex(']')+1]
S=json.loads(re.sub(r'([{,]\s*)(\w+):',r'\1"\2":',s_js))
GROUPS=[]
for s in S:
    if s['g'] not in GROUPS: GROUPS.append(s['g'])
PH_OF={}; SRC={}
for r in csv.DictReader(open(f'{HERE}/../photo-picks.csv')):
    PH_OF[int(r['obs'])]=[int(p) for p in r['photos_in_book'].split()]
    for p,sx in zip(r['photos_in_book'].split(),r['sources'].split()): SRC[int(p)]=sx
STORY=json.load(open(f'{HERE}/stories.json',encoding='utf-8'))
GRADES=json.load(open(f'{HERE}/grades.json',encoding='utf-8')); RG=set(GRADES['research'])
BLIPS={k:v for k,v in json.load(open(f'{HERE}/blips.json',encoding='utf-8')).items() if not k.startswith('_')}
FIX=[("Appologies","Apologies"),("Scot's pine","Scots pine")]
def note_of(oid):
    t=O[oid][3]
    for a,b in FIX: t=t.replace(a,b)
    return t.strip()
def esc(t): return t.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
def ital(t): return re.sub(r'\*(.+?)\*',r'<i>\1</i>',esc(t))

up={r['File'] for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')) if r['Status']=='uploaded'}
COMMONS={}; SERIESURL={}
for r in csv.DictReader(open(f'{P}/commons-upload/upload-batch.csv',encoding='utf-8-sig')):
    if r['File'] in up and r['SeriesPage']:
        u='https://commons.wikimedia.org/wiki/'+r['SeriesPage'].replace(' ','_'); COMMONS[int(r['Obs'])]=u; SERIESURL[r['Series']]=u
SERIES_ROOT='https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series'
CFILE={}
for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')):
    if r['Status']=='uploaded': CFILE[int(r['File'].split('_')[0])]='commons.wikimedia.org/wiki/File:'+r['Title'].replace(' ','_')
# a phone photo reused on several iNat photos was uploaded once; manifest.csv lists every iNat photo it covers
_mf=f'{P}/commons-upload/manifest.csv'
if os.path.exists(_mf):
    _byfile={r['File']:r['Title'] for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')) if r['Status']=='uploaded'}
    for r in csv.DictReader(open(_mf,encoding='utf-8-sig')):
        if r['File'] in _byfile:
            for u in r['iNatPhotos'].split(): CFILE.setdefault(int(u.rsplit('/',1)[1]),'commons.wikimedia.org/wiki/File:'+_byfile[r['File']].replace(' ','_'))

FIG={}
for g in GROUPS:
    for s_ in [x for x in S if x['g']==g]:
        for o in s_['o']:
            for p in PH_OF[o]: FIG.setdefault(p,len(FIG)+1)
def img(p): return f'{BK}/img/{p}.jpg'
def fullres(p):
    """where a click on photo p goes: its original file on Wikimedia Commons, else iNaturalist's largest copy"""
    cu=CFILE.get(p)
    return 'https://commons.wikimedia.org/wiki/Special:FilePath/'+cu.split('/File:',1)[1] if cu else f'https://inaturalist-open-data.s3.amazonaws.com/photos/{p}/original.jpg'
_sz={}
def size(p):
    if p not in _sz: _sz[p]=Image.open(img(p)).size
    return _sz[p]
def aspect(p): w,h=size(p); return w/h
def placed(p,w_pt):
    W0,H0=size(p); want=round(w_pt/72*PPI)
    if want>=W0*0.9: return img(p)
    want=int(math.ceil(want/40)*40); out=f'{BK}/img/r{want}_{p}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); icc=im.info.get('icc_profile')
        im.resize((want,round(H0*want/W0)),Image.LANCZOS).save(out,quality=90,icc_profile=icc)
    return out
def thumb(p,w_pt,h_pt):
    """the photo cropped from its centre to w x h, at print resolution"""
    pw=int(math.ceil(w_pt/72*PPI/20)*20); ph=round(pw*h_pt/w_pt); out=f'{BK}/img/th_{p}_{pw}x{ph}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); W0,H0=im.size; a=w_pt/h_pt
        cw,ch=(W0,W0/a) if W0/H0<a else (H0*a,H0)
        im.crop((round((W0-cw)/2),round((H0-ch)/2),round((W0+cw)/2),round((H0+ch)/2))).resize((pw,ph),Image.LANCZOS).save(out,quality=90)
    return out
def dt(oid): return O[oid][0]
def d_of(oid): y,m,dd=map(int,dt(oid)[:10].split('-')); return date(y,m,dd)
def fdate(oid): x=d_of(oid); return x.strftime('%b ')+str(x.day)
def ftime(oid):
    h,mi=map(int,dt(oid)[11:16].split(':')); return f"{(h%12) or 12}:{mi:02d} {'AM' if h<12 else 'PM'}"
def first_of(story): return min(story['o'],key=dt)
def day(story,oid): return (d_of(oid)-d_of(first_of(story))).days
def span(story): return max(day(story,o) for o in story['o'])

# ---------- page machinery ----------
class Book:
    def __init__(s,path,pm):
        s.c=canvas.Canvas(path,pagesize=(PW,PH),initialFontName='Body',initialFontSize=10,initialLeading=12); s.n=1; s.pm=pm; s.newpm={}; s.figpage={}; s.placed=[]
        s.c.setTitle(TITLE); s.c.setAuthor('Jacob Hadjiyanis, assisted by Claude')
    @property
    def recto(s): return s.n%2==1
    @property
    def x0(s): return 0 if s.recto else B
    def box(s):
        l=s.x0+(INN if s.recto else OUT); r=s.x0+TW-(OUT if s.recto else INN)
        return l,r,B+BOT,PH-B-TOP
    def folio(s):
        c=s.c; c.setFont('Fig',7.5); c.setFillColor(DIM)
        y=B+0.36*inch; c.drawCentredString(s.x0+TW/2+(INN-OUT)/2*(1 if s.recto else -1),y,str(s.n))
    def end(s,num=True):
        if num: s.folio()
        s.c.showPage(); s.n+=1
    def mark(s,key): s.newpm.setdefault(key,s.n)
    def text(s,x,y,t,font,size,color=INK,cs=0,right=False,center=False):
        c=s.c; c.setFont(font,size); c.setFillColor(color)
        w=c.stringWidth(t,font,size)+cs*(len(t)-1)
        if right: x-=w
        if center: x-=w/2
        if cs:
            to=c.beginText(); to.setTextOrigin(x,y); to.setCharSpace(cs); to.setFont(font,size); to.textOut(t); to.setCharSpace(0); c.drawText(to)
        else: c.drawString(x,y,t)
        return w
    def para(s,html,x,ytop,w,style):
        p=Paragraph(html,style); _,h=p.wrap(w,10000); p.drawOn(s.c,x,ytop-h); return h
    def bleedimg(s,path,shade_to,alpha,key,focus=0.5):
        out=f'{BK}/img/fb_{MODE}_{key}.jpg'
        if not os.path.exists(out):
            im=Image.open(path).convert('RGB'); W_,H_=round(PW/72*300),round(PH/72*300)
            sc=max(W_/im.width,H_/im.height); im=im.resize((round(im.width*sc),round(im.height*sc)),Image.LANCZOS)
            l_=(im.width-W_)//2; t_=int((im.height-H_)*focus); im=im.crop((l_,t_,l_+W_,t_+H_))
            ov=Image.new('RGB',(W_,H_),(13,20,15)); m=Image.new('L',(1,H_))
            for yy in range(H_):
                f=(yy-(1-shade_to)*H_)/(shade_to*H_); m.putpixel((0,yy),int(255*alpha*max(0,min(1,f))**1.25))
            im=Image.composite(ov,im,m.resize((W_,H_))); im.save(out,quality=91)
        s.c.drawImage(out,0,0,PW,PH)
    def qr(s,url,x,y,size,color=INK):
        w=QrCodeWidget(url); w.barLevel='M'; w.barFillColor=color; b=w.getBounds(); bw,bh=b[2]-b[0],b[3]-b[1]
        dr=Drawing(size,size,transform=[size/bw,0,0,size/bh,0,0]); dr.add(w); renderPDF.draw(dr,s.c,x,y)
        s.c.linkURL(url,(x,y,x+size,y+size),relative=0)

# ---------- photo arrangement ----------
def comps(n,maxrow=4):
    """every way to cut n photos, in order, into rows of at most maxrow"""
    if n==0: yield []; return
    for k in range(1,min(n,maxrow)+1):
        for rest in comps(n-k,maxrow): yield [k]+rest

def lay_rows(asp,idx,cut,W,y=0):
    """rows of photos, each row justified to width W; returns placements, bottom y"""
    out=[]; i=0
    for m in cut:
        seg=list(range(i,i+m)); h=(W-G*(m-1))/sum(asp[k] for k in seg); x=0
        for k in seg: out.append((idx[k],x,y,asp[k]*h,h)); x+=asp[k]*h+G
        y+=h+VG; i+=m
    return out,y-VG

def lay_side(a0,i0,asp,idx,cut,W):
    """the lead photo on the left, photos asp in rows (cut) beside it, both columns the same height"""
    A=sum(1/sum(asp[k] for k in range(sum(cut[:r]),sum(cut[:r+1]))) for r in range(len(cut)))
    Bc=-G*sum((m-1)/sum(asp[k] for k in range(sum(cut[:r]),sum(cut[:r+1]))) for r,m in enumerate(cut))+VG*(len(cut)-1)
    wc=(W-G-a0*Bc)/(1+a0*A); wh=W-G-wc
    if wc<0.17*W or wh<0.3*W: return None
    hh=wh/a0; pl=[(i0,0,0,wh,hh)]
    sub,_=lay_rows(asp,idx,cut,wc); pl+=[(p,x+wh+G,y,w,h) for p,x,y,w,h in sub]
    return pl,hh

def shapes(asp,idx,hero):
    """layout recipes: each is a function of the block width returning (placements, height)"""
    n=len(asp); R=[]
    if not hero or n==1:
        for cut in comps(n): R.append(lambda W,cut=cut: lay_rows(asp,idx,cut,W))
        return R
    a0=asp[0]; rest=asp[1:]; ri=idx[1:]
    for cut in comps(n):                                   # rows, the lead photo first
        R.append(lambda W,cut=cut: lay_rows(asp,idx,cut,W))
    for k in range(1,min(len(rest),5)+1):                  # lead photo with k photos beside it, the rest in rows below
        for cs in comps(k,2):
            for cb in comps(len(rest)-k):
                def f(W,k=k,cs=cs,cb=cb):
                    t=lay_side(a0,idx[0],rest[:k],ri[:k],cs,W)
                    if t is None: return None
                    pl,hh=t
                    if not cb: return pl,hh
                    sub,yb=lay_rows(rest[k:],ri[k:],cb,W,hh+VG); return pl+sub,yb
                R.append(f)
    for cut in comps(len(rest)):                           # lead photo full width, the rest in narrower rows centred under it
        for fr in (0.5,0.6,0.7,0.8):
            def f(W,cut=cut,fr=fr):
                hh=W/a0; sub,yb=lay_rows(rest,ri,cut,W*fr,hh+VG); dx=W*(1-fr)/2
                return [(idx[0],0,0,W,hh)]+[(p,x+dx,y,w,h) for p,x,y,w,h in sub],yb
            R.append(f)
    if len(rest)<=3:                                       # lead photo large, the rest in a narrower column, bottoms aligned
        for fr in (0.24,0.28,0.33,0.38,0.44):
            def f(W,fr=fr):
                wc=W*fr; wh=W-wc-G; hh=wh/a0
                hs=[wc/a for a in rest]; ch=sum(hs)+VG*(len(rest)-1)
                if ch>hh: return None
                pl=[(idx[0],0,0,wh,hh)]; y=hh-ch
                for k,a in enumerate(rest): pl.append((ri[k],wh+G,y,wc,hs[k])); y+=hs[k]+VG
                return pl,hh
            R.append(f)
    return R

def fit(f,W,H):
    """widest block of this recipe that fits W x H; placements centred across"""
    r=f(W)
    if r is None: return None
    if r[1]>H:
        lo,hi=0.25*W,W
        for _ in range(28):
            m=(lo+hi)/2; t=f(m)
            if t is None or t[1]>H: hi=m
            else: lo=m
        r=f(lo)
        if r is None or r[1]>H+0.5: return None
    pl,bh=r; bw=max(x+w for _,x,_,w,_ in pl); dx=(W-bw)/2
    return [(p,x+dx,y,w,h) for p,x,y,w,h in pl],bh

def score(pl,hero):
    area=[w*h for _,_,_,w,h in pl]; short=min(min(w,h) for *_,w,h in pl)
    if short<(1.3 if hero else 1.45)*inch: return None
    if hero and len(pl)>1 and area[0]<max(area[1:])*1.25: return None
    bw=max(x+w for _,x,_,w,_ in pl)-min(x for _,x,*_ in pl); bh=max(y+h for _,_,y,_,h in pl)
    hole=bw*bh-sum(area)-G*bh*1.5                         # paper inside the block that no photo covers
    return sum(area)-HOLE*max(0,hole)+MINW*min(area)*(len(pl)-1)+(0.15*area[0] if hero else min(area))

HOLE=float(os.environ.get('HOLE','0.8')); MINW=float(os.environ.get('MINW','0.4'))
def best(asp,idx,W,H,hero=True):
    b=None
    for f in shapes(asp,idx,hero):
        r=fit(f,W,H)
        if r is None: continue
        sc=score(r[0],hero)
        if sc is not None and (b is None or sc>b[0]): b=(sc,r[0],r[1])
    return b


# ---------- type ----------
ST_T=ParagraphStyle('t',fontName='Disp',fontSize=19,leading=22,textColor=INK)
ST_S=ParagraphStyle('s',fontName='Ital',fontSize=10,leading=13,textColor=DIM)
ST_N=ParagraphStyle('n',fontName='Body',fontSize=8.9,leading=12.8,textColor=INK)
NUMW=1.18*inch

WOW=set(LAYOUT['full_bleed'])
ONE_PAGE={int(o) for o in LAYOUT.get('one_page',[])}   # visits kept to one page even when the lead photo comes out smaller
class Visit:
    def __init__(v,story,oid,k):
        v.story=story; v.oid=oid; v.k=k
        v.wow=[p for p in PH_OF[oid] if p in WOW]; v.ph=[p for p in PH_OF[oid] if p not in WOW] or PH_OF[oid]
        if v.ph==PH_OF[oid]: v.wow=[]
        v.asp=[aspect(p) for p in v.ph]
        v.multi=len(story['o'])>1; v.day=day(story,oid)
    def header(v,bk,l,ytop,W,draw):
        """big day number at left, name / science / note beside it. returns height"""
        c=bk.c; o=O[v.oid]; tx=l+NUMW; tw=W-NUMW
        y=ytop
        if draw:
            if v.multi:
                bk.text(l,y-7,'DAY','FigS',7,GOLD,cs=1.6)
                bk.text(l-2,y-52,str(v.day),'Disp',50,INK)
                bk.text(l,y-68,f"{v.k} / {len(v.story['o'])}",'Fig',7.5,DIM,cs=0.6)
            else:
                bk.text(l,y-7,fdate(v.oid).split()[0].upper(),'FigS',7,GOLD,cs=1.6)
                bk.text(l-2,y-52,fdate(v.oid).split()[1],'Disp',50,INK)
        meta=f"{fdate(v.oid).upper()}, 2026   ·   {ftime(v.oid)}"
        if draw: bk.text(tx,y-7,meta,'FigS',7,GOLD,cs=1.0)
        y-=13
        same=getattr(v,'merged',False) and o[2].lower()==v.story['n'].lower()   # the opener right above already names it
        if not same: y-=(bk.para(esc(o[2]),tx,y,tw,ST_T) if draw else Paragraph(esc(o[2]),ST_T).wrap(tw,9999)[1])+1
        sci=('' if same else esc(o[1]))+(('' if same else '   ·   ')+'<font name="Body" size="8.5">research grade</font>' if v.oid in RG else '')
        if sci: y-=(bk.para(sci,tx,y,tw,ST_S) if draw else Paragraph(sci,ST_S).wrap(tw,9999)[1])
        nt=note_of(v.oid)
        if nt:
            y-=6; nh='<br/>'.join(esc(x) for x in nt.split('\n'))
            y-=(bk.para(nh,tx,y,tw*0.92,ST_N) if draw else Paragraph(nh,ST_N).wrap(tw*0.92,9999)[1])
        return max(ytop-y,74)+0.26*inch

def draw_photos(bk,pl,l,ytop,oid):
    c=bk.c
    for p,x,y,w,h in pl:
        X=l+x; Y=ytop-y-h
        c.drawImage(placed(p,w),X,Y,w,h); c.linkURL(fullres(p),(X,Y,X+w,Y+h),relative=0)
        c.setFont('Fig',5.8); c.setFillColor(FAINT); c.drawString(X,Y-7.2,str(FIG[p]))
        bk.figpage.setdefault(p,bk.n); bk.placed.append((oid,p,size(p)[0]/(w/inch),w/inch,h/inch))

def timeline(bk,story,cur,x,y,w):
    """the series drawn to scale: a hairline from day 0 to the last day, a dot per visit, this visit in gold"""
    c=bk.c; sp=span(story)
    if len(story['o'])<2: return
    c.setStrokeColor(FAINT); c.setLineWidth(0.5); c.line(x,y,x+w,y)
    stack={}
    for o in story['o']:
        d=day(story,o); xx=x+(w*d/sp if sp else w/2); k=stack.get(d,0); stack[d]=k+1
        yy=y+k*4.2
        if o==cur: continue
        c.setFillColor(DIM); c.circle(xx,yy,1.35,stroke=0,fill=1)
    stack={}
    for o in story['o']:
        d=day(story,o); xx=x+(w*d/sp if sp else w/2); k=stack.get(d,0); stack[d]=k+1
        if o==cur:
            c.setFillColor(GOLD); c.circle(xx,y+k*4.2,2.9,stroke=0,fill=1)
    c.setFont('Fig',5.8); c.setFillColor(DIM)
    c.drawString(x,y-9,'0'); c.drawRightString(x+w,y-9,f'{sp} days' if sp else '')

def running(bk,story):
    l,r,b,t=bk.box()
    bk.text(l,t+0.24*inch,story['n'].upper(),'FigS',6.5,DIM,cs=1.5)

def visit_pages(bk,v,top0=None):
    c=bk.c; l,r,b,t=bk.box(); W=r-l
    if top0: t=top0; v.merged=True
    hh=v.header(bk,l,t,W,False); H1=t-b-hh
    n=len(v.ph); plan=None
    one=best(v.asp,v.ph,W,H1,True)
    HA=lambda b_: b_[1][0][3]*b_[1][0][4]/(inch*inch)
    if one and (HA(one)>=19 or v.oid in ONE_PAGE): plan=[one]
    else:
        H2=bk.box()[3]-b
        cands=[]
        for k in range(1,n):
            p1=best(v.asp[:k],v.ph[:k],W,H1,True); p2=best(v.asp[k:],v.ph[k:],W,H2,False)
            if p1 and p2 and HA(p1)>=24: cands.append((p1[0]+p2[0]*0.9,[p1,p2]))
        plan=max(cands,key=lambda x:x[0])[1] if cands else [one or best(v.asp,v.ph,W,H1,False)]
    for i,pg in enumerate(plan):
        l,r,b,t=bk.box(); W=r-l
        if i==0 and top0: t=top0
        else: running(bk,v.story)
        if i==0:
            bk.mark(f'o:{v.oid}'); c.bookmarkPage(f'o:{v.oid}')
            v.header(bk,l,t,W,True); top=t-hh; Hh=H1
        else: top=t; Hh=t-b
        _,pl,bh=pg
        off=(Hh-bh)*0.42
        draw_photos(bk,pl,l,top-off,v.oid)
        # footer: the series to scale, and the record
        timeline(bk,v.story,v.oid,l,B+0.66*inch,2.4*inch)
        if i==0:
            QS=0.56*inch; url=f'https://www.inaturalist.org/observations/{v.oid}'
            bk.qr(url,r-QS,B+0.26*inch,QS,INK)
            c.setFont('Fig',5.6); c.setFillColor(DIM); c.drawRightString(r-QS-5,B+0.34*inch,f'iNat {v.oid}')
        bk.end()
        if i==0:
            for p in v.wow: bleed_page(bk,v,p)

def bleed_page(bk,v,p):
    c=bk.c
    bk.bleedimg(f'{BK}/img/full_{p}.jpg',0.22,0.55,f'w{p}'); c.linkURL(fullres(p),(0,0,PW,PH),relative=0)
    bk.figpage.setdefault(p,bk.n); bk.placed.append((v.oid,p,Image.open(f'{BK}/img/full_{p}.jpg').size[1]/(PH/72),PW/72,PH/72))
    l=bk.x0+(INN if bk.recto else OUT); r=bk.x0+TW-(OUT if bk.recto else INN)
    lab=(f"DAY {v.day}   ·   " if v.multi else '')+fdate(v.oid).upper()
    bk.text(l,B+0.42*inch,v.story['n'].upper()+'   ·   '+lab,'FigS',6.8,Color(1,1,1,0.82),cs=1.5)
    c.setFont('Fig',6.2); c.setFillColor(Color(1,1,1,0.6)); c.drawRightString(r,B+0.42*inch,str(FIG[p]))
    c.showPage(); bk.n+=1

PLATES=LAYOUT['plates']
def plate_page(bk,key):
    c=bk.c; spec=PLATES[key]
    c.setFillColor(HexColor('#141b16')); c.rect(0,0,PW,PH,stroke=0,fill=1)
    ink=HexColor('#efe9dc'); gold=HexColor('#c9963a'); dim=HexColor('#8f978b')
    groups=[]
    if spec=='pair':
        obs=[next(k for k,v_ in PH_OF.items() if p in v_) for p,*_ in PLATE]
        groups.append(('Golden pholiota',[(o,crop(p,cx,cy,z,900)) for o,(p,cx,cy,z) in zip(obs,PLATE)],min(obs,key=dt)))
    else:
        lr={nm:o for nm,o in lapse_rows()}
        for sid in spec:
            st=next(x for x in S if x['id']==sid)
            for nm in [n_ for n_ in lr if any(o in st['o'] for o in lr[n_])]:
                groups.append((nm,[(o,None) for o in lr[nm]],min(lr[nm],key=dt)))
    l=bk.x0+(INN if bk.recto else OUT); r=bk.x0+TW-(OUT if bk.recto else INN); W=r-l
    b=B+0.9*inch; t=B+TH-0.8*inch
    head=0.3*inch; lab=0.24*inch; gap=0.09*inch
    def fit(nc):
        nr=sum(math.ceil(len(g[1])/nc) for g in groups)
        return min((W-gap*(nc-1))/nc,((t-b)-len(groups)*head-nr*lab-(len(groups)-1)*0.25*inch)/nr),nr
    def orphan(nc): return any(len(g[1])%nc==1 and nc>1 for g in groups)
    ncol=max(range(1,min(4,max(len(g[1]) for g in groups))+1),key=lambda nc:fit(nc)[0]*(0.7 if orphan(nc) else 1))
    side,nrows=fit(ncol)
    tot=len(groups)*head+nrows*(side+lab)+(len(groups)-1)*0.25*inch
    y=t-((t-b)-tot)/2; x0=l+(W-(ncol*side+(ncol-1)*gap))/2
    for nm,items,first in groups:
        bk.text(x0,y-12,nm.upper(),'FigS',7,gold,cs=1.6); y-=head
        for k,(o,path) in enumerate(items):
            col=k%ncol
            if k and col==0: y-=side+lab
            x=x0+col*(side+gap)
            c.drawImage(path or sqc(PH_OF[o][0],round(side/72*330)),x,y-side,side,side)
            c.linkRect('',f'o:{o}',(x,y-side,x+side,y),relative=0)
            bk.text(x,y-side-11,'DAY','FigS',6,gold,cs=1.2); bk.text(x+19,y-side-11.4,str((d_of(o)-d_of(first)).days),'FigS',9,ink)
            c.setFont('Fig',6.4); c.setFillColor(dim); c.drawRightString(x+side,y-side-11,fdate(o).upper())
        y-=side+lab+0.25*inch
    c.showPage(); bk.n+=1

# ---------- series opener ----------
ST_STORY=ParagraphStyle('st',fontName='Body',fontSize=10.6,leading=16,textColor=INK,spaceAfter=7)
ST_BLIP=ParagraphStyle('bl',fontName='Body',fontSize=8.6,leading=12.4,textColor=DIM,spaceAfter=6)
def story_paras(bk,key):
    t=STORY.get(key,'').strip()
    t=re.sub(r'\{page:([^}]+)\}',lambda m:str(bk.pm.get(m.group(1),'00')),t)
    return [esc(p.strip()) for p in t.split('\n\n') if p.strip()]
def blip_html(b): return ital(b['text'])+'<br/><font name="Fig" size="7">— '+'; '.join(ital(l) for l,_ in b['sources'])+'</font>'

def opener(bk,story):
    c=bk.c; l,r,b,t=bk.box(); W=r-l; obs=story['o']
    bk.mark('s:'+story['id']); c.bookmarkPage('s:'+story['id'])
    bk.text(l,t+0.24*inch,story['g'].upper(),'FigS',6.5,GOLD,cs=1.5)
    y=t-6
    hs=ParagraphStyle('h',fontName='Disp',fontSize=40,leading=43,textColor=INK)
    y-=bk.para(esc(story['n']),l,y,W,hs)+2
    sub=esc(story['s'])+(f"   ·   {esc(story['tag'])}" if story.get('tag') else '')
    y-=bk.para(sub,l,y,W,ParagraphStyle('s',fontName='DispI',fontSize=16,leading=19,textColor=DIM))+8
    first,last=min(obs,key=dt),max(obs,key=dt)
    sp=fdate(first) if dt(first)[:10]==dt(last)[:10] else f"{fdate(first)} – {fdate(last)}"
    days=span(story)
    nph=sum(len(O[o][4]) for o in obs); nin=sum(len(PH_OF[o]) for o in obs)
    stat=f"{len(obs)} visit{'s' if len(obs)>1 else ''}   ·   {sp}, 2026" + (f"   ·   {days} days" if days else '') + f"   ·   {nph} photos taken, {nin} shown"
    bk.text(l,y-9,stat,'Fig',8.4,DIM); y-=0.42*inch
    tw=W*0.80
    for p in story_paras(bk,story['id']): y-=bk.para(p,l,y,tw,ST_STORY)+ST_STORY.spaceAfter
    for bl in BLIPS.get(story['id'],[]):
        y-=4; y-=bk.para(blip_html(bl),l,y,tw*0.92,ST_BLIP)+ST_BLIP.spaceAfter
    # the time map: every visit at its day, to scale, with its lead photo
    if len(obs)>1: timemap(bk,story,l,W,b+0.15*inch,y-0.3*inch)
    else: return y-0.32*inch            # a single visit carries on, on this page, under its series opener
    bk.end()

def timemap(bk,story,l,W,ybot,ylim):
    c=bk.c; obs=story['o']; n=len(obs); sp=span(story)
    # thumbnails as large as the page leaves room for: full width shared out, up to 3:4 tall
    side=(W-G*(n-1))/n; th=min(side*4/3,(ylim-ybot)-1.42*inch)
    if th<side*0.75: side=th/0.75
    rowW=n*side+(n-1)*G; x0=l+(W-rowW)/2
    ythumb=ybot+0.3*inch                   # bottom of thumbnails
    yaxis=ythumb+th+0.62*inch
    ax0,ax1=l,l+W
    def ax(d): return ax0+(ax1-ax0)*(d/sp if sp else 0.5)
    c.setStrokeColor(INK); c.setLineWidth(0.6); c.line(ax0,yaxis,ax1,yaxis)
    # day ticks every 7 days, faint
    c.setFont('Fig',6.2)
    for d in range(0,sp+1,7 if sp>14 else (1 if sp<=7 else 2)):
        c.setStrokeColor(FAINT); c.setLineWidth(0.4); c.line(ax(d),yaxis,ax(d),yaxis+3)
    days=sorted({day(story,o) for o in obs})
    lastx=-99; lev=0
    for d in days:
        c.setFillColor(GOLD); c.circle(ax(d),yaxis,2.4,stroke=0,fill=1)
        lev=lev+1 if ax(d)-lastx<15 else 0; lastx=ax(d)
        if lev: c.setStrokeColor(FAINT); c.setLineWidth(0.4); c.line(ax(d),yaxis+3,ax(d),yaxis+5+lev*9)
        bk.text(ax(d),yaxis+7+lev*9,f'{d}','FigS',7.5,GOLD,center=True)
    bk.text(ax0,yaxis+20+9*max(0,lev),'DAY','FigS',6,DIM,cs=1.4)
    for k,o in enumerate(obs):
        x=x0+k*(side+G); p=PH_OF[o][0]
        c.setStrokeColor(FAINT); c.setLineWidth(0.45)
        c.line(x+side/2,ythumb+th,x+side/2,ythumb+th+0.16*inch)
        c.line(x+side/2,ythumb+th+0.16*inch,ax(day(story,o)),yaxis-3)
        c.drawImage(thumb(p,side,th),x,ythumb,side,th)
        c.linkRect('',f'o:{o}',(x,ythumb,x+side,ythumb+th),relative=0)
        bk.text(x,ythumb-9,fdate(o).upper(),'FigS',6,GOLD,cs=0.5)
        c.setFont('Fig',6); c.setFillColor(DIM); c.drawRightString(x+side,ythumb-9,f'p. {bk.pm.get("o:"+str(o),"")}')
        nm=subj(o)
        if nm.lower()!=story['n'].lower():
            c.setFont('Ital',6.4); t2=nm
            while c.stringWidth(t2,'Ital',6.4)>side and len(t2)>4: t2=t2[:-2]+'…'
            c.setFillColor(DIM); c.drawString(x,ythumb-17,t2)

# ---------- dividers, cover ----------
def subj(o): return LAYOUT.get('subjects',{}).get(str(o),O[o][2])
def o_of(p): return next(k for k,v in PH_OF.items() if p in v)
SUPPORT={406258913,406451182,407925409,413400285,404201726,413400017,403994840,410012355,406200623}
DIVIDER={'Peak fall colors 2026':749742814,'Stinky dick':750706107}
def divider(bk,group,stories):
    c=bk.c; bk.mark('g:'+group); c.bookmarkPage('g:'+group)
    cand=[PH_OF[stories[0]['cover']][0]]+[PH_OF[o][0] for st in stories for o in st['o']]
    cand=[p for p in cand if SRC[p]!='inat' and o_of(p) not in SUPPORT]
    if group in DIVIDER: cand=[DIVIDER[group]]+cand
    if group=='About the author':
        c.setFillColor(HexColor('#16211a')); c.rect(0,0,PW,PH,stroke=0,fill=1)
    else:
        bk.bleedimg(img(cand[0]),0.72,0.95,'g_'+re.sub(r'\W','',group))
        c.setFont('Fig',6.5); c.setFillColor(Color(1,1,1,0.6)); xr=bk.x0+TW-(OUT if bk.recto else INN)
        c.drawRightString(xr,B+0.42*inch,f'{FIG[cand[0]]}')
    l=bk.x0+(INN if bk.recto else OUT); Wd=TW-INN-OUT
    fs=58
    while c.stringWidth(group,'Disp',fs)>Wd and fs>24: fs-=1
    bk.text(l,B+1.5*inch,group,'Disp',fs,white)
    c.setFont('Fig',9.5); c.setFillColor(Color(1,1,1,0.8))
    c.drawString(l,B+1.12*inch,'   ·   '.join(s['n'] for s in stories))
    if group=='About the author' and 'standing' in LAYOUT:
        sd=LAYOUT['standing']; a_=date.fromisoformat(sd['as_of'])
        t_=(f"{sd['project']}, iNaturalist   ·   most observations and species of {sd['observers']} observers   ·   "
            f"{sd['observations'][0]} of {sd['observations'][1]} observations   ·   {sd['species'][0]} of {sd['species'][1]} species   ·   {a_.strftime('%B')} {a_.day}, {a_.year}")
        fs_=7.6
        while c.stringWidth(t_,'Fig',fs_)>Wd and fs_>5.5: fs_-=0.1
        c.setFont('Fig',fs_); c.setFillColor(Color(1,1,1,0.6)); c.drawString(l,B+0.9*inch,t_)
        c.linkURL(sd['url'],(l,B+0.9*inch-2,l+c.stringWidth(t_,'Fig',fs_),B+0.9*inch+8),relative=0)
    ps=story_paras(bk,'group:'+group)
    if ps:
        st=ParagraphStyle('dv',fontName='Body',fontSize=10.6,leading=15.6,textColor=Color(1,1,1,0.93),spaceAfter=7)
        hh=sum(Paragraph(p,st).wrap(Wd*0.8,9999)[1]+7 for p in ps); y=B+1.5*inch+fs*0.95+0.3*inch+hh
        for p in ps: y-=bk.para(p,l,y,Wd*0.8,st)+st.spaceAfter
    c.showPage(); bk.n+=1

PLATE=[tuple(x) for x in LAYOUT['pair_crops']]
def oid_of(p): return next(k for k,v in PH_OF.items() if p in v)
def crop(p,cx,cy,z,px):
    out=f'{BK}/img/plate_{p}_{px}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); w,h=im.size; s=min(w,h)*z
        x0=min(max(0,cx*w-s/2),w-s); y0=min(max(0,cy*h-s/2),h-s)
        im.crop((round(x0),round(y0),round(x0+s),round(y0+s))).resize((px,px),Image.LANCZOS).save(out,quality=94)
    return out

def lapse_rows():
    """every series with more than one visit to the same subject: one row each, visits in the book's order"""
    rows=[]
    for g in GROUPS:
        for st in [x for x in S if x['g']==g]:
            names=[]
            for o in st['o']:
                if subj(o) not in names: names.append(subj(o))
            names.sort(key=lambda n_: n_.lower()!=st['n'].lower())
            for nm in names:
                obs=[o for o in st['o'] if subj(o)==nm]
                if len(obs)>1 and nm!='Human': rows.append((nm,obs))
    return rows
def sqc(p,px,z=0.9):
    out=f'{BK}/img/sqc_{p}_{px}.jpg'
    if not os.path.exists(out):
        im=Image.open(img(p)); w,h=im.size; s_=min(w,h)*z
        im.crop((round((w-s_)/2),round((h-s_)/2),round((w+s_)/2),round((h+s_)/2))).resize((px,px),Image.LANCZOS).save(out,quality=94)
    return out
def plate_cover(bk,ground):
    c=bk.c
    bg=HexColor('#f1ede4') if ground=='paper' else HexColor('#141b16')
    ink=INK if ground=='paper' else HexColor('#efe9dc')
    dim=DIM if ground=='paper' else HexColor('#8f978b')
    gold=GOLD if ground=='paper' else HexColor('#c9963a')
    c.setFillColor(bg); c.rect(0,0,PW,PH,stroke=0,fill=1)
    x0=bk.x0; L=x0+0.7*inch; R=x0+TW-0.55*inch
    top=B+TH; rows=lapse_rows(); mx=max(len(o) for _,o in rows)
    # an even grid: every thumbnail the same size, the subjects in book order reading left to right
    # like text, each name above the thumbnail its run starts on. Column count chosen for the largest size.
    M=0.42*inch; L=x0+M; R=x0+TW-M; W=R-L
    g=0.05*inch; lab=0.22*inch
    ytop=top-0.5*inch; ybot=B+1.66*inch; HA=ytop-ybot
    cells=[(nm,o,min(obs,key=dt),k==0) for nm,obs in rows for k,o in enumerate(obs)]; N=len(cells)
    best_=None
    for nc in range(3,11):
        nr=math.ceil(N/nc); side=min((W-g*(nc-1))/nc,(HA-lab*nr)/nr)
        if best_ is None or side>best_[1]+0.01: best_=(nc,side,nr)
    nc,side,nr=best_
    gw=nc*side+g*(nc-1); gh=nr*(side+lab); edge=(W-gw)/2
    y=ytop-(HA-gh)/2
    for i,(nm,o,f0,start) in enumerate(cells):
        col=i%nc; row=i//nc; x=L+edge+col*(side+g); yt=y-row*(side+lab)
        if start: bk.text(x,yt-lab+5.5,nm.upper(),'FigS',6.6,ink,cs=1.3)
        # a hairline over each series' run, carried onto the next line when it wraps
        nxt=cells[i+1] if i+1<N else None; same_next=nxt is not None and not nxt[3] and col<nc-1
        c.setStrokeColor(dim); c.setLineWidth(0.5); yl=yt-lab+2
        x1=x+side+(g if same_next else 0); x0_=x+(0 if not start else c.stringWidth(nm.upper(),'FigS',6.6)+1.3*len(nm)+5)
        if x1>x0_: c.line(x0_,yl,x1,yl)
        yb=yt-lab-side; c.drawImage(sqc(PH_OF[o][0],round(side/72*330)),x,yb,side,side)
        c.linkRect('',f'o:{o}',(x,yb,x+side,yb+side),relative=0)
        d=str((d_of(o)-d_of(f0)).days); c.setFont('FigS',6.4); tw_=c.stringWidth(d,'FigS',6.4)
        c.setFillColor(Color(0.05,0.08,0.06,0.62)); c.rect(x,yb,tw_+6,10,stroke=0,fill=1)
        c.setFillColor(gold); c.drawString(x+3,yb+3,d)
    L=x0+M+edge; R=x0+TW-M-edge   # title and byline on the mosaic's edges
    bk.text(L-2,B+0.9*inch,'Fall Flush','Disp',50,ink)
    bk.text(L,B+0.58*inch,"at Saint John's Arboretum, 2026",'DispI',14,dim)
    bk.text(R,B+0.9*inch,'JACOB HADJIYANIS','FigS',8.5,ink,cs=2.2,right=True)
    bk.text(R,B+0.72*inch,'ASSISTED BY CLAUDE','Fig',6.8,dim,cs=1.8,right=True)
    return rows

# ---------- the microscopy section: the print, the throw, the fall, the spores, the record ----------
MICRO=json.load(open(f'{HERE}/micro.json',encoding='utf-8'))
MDIR=os.path.join(HERE,'..','..','microscopy','pholiota-spumosa')
MF40,MF100=MICRO['frames']['40x'],MICRO['frames']['100x']
for _p in (MF40,MF100): FIG.setdefault(_p,len(FIG)+1)   # after the book's own figures, so their numbers don't move
M40=dict(photo='20261203_113325.jpg',cx=1506.5,cy=1452.5,r=1276.0,field=500.0)     # field-stop fits (microscopy/.../code)
M100=dict(photo='20261203_184155.jpg',cx=6343.0,cy=7701.0,r=4434.5,field=200.0)
MSPORE=dict(x=6019.5,y=5439.9,half=330)   # spore 2 of the 200 MP run, 7.34 x 4.34 um
DARK=HexColor('#141b16'); DINK=HexColor('#efe9dc'); DGOLD=HexColor('#c9963a'); DDIM=HexColor('#8f978b')
SPORE=HexColor('#8b5a2b'); SPORE_HI=HexColor('#b98a55'); WATER=HexColor('#cfe4ec'); WATER_S=HexColor('#5c8ea3')
CELL=HexColor('#f1e9d6'); CELL2=HexColor('#e3d5b6'); PANEL=HexColor('#faf7f0')
ST_M=ParagraphStyle('m',fontName='Body',fontSize=10.6,leading=16,textColor=INK,spaceAfter=10)
ST_MD=ParagraphStyle('md',parent=ST_M,textColor=DINK)
ST_KICK=ParagraphStyle('k',fontName='DispI',fontSize=19,leading=24,textColor=GOLD)
ST_CAP=ParagraphStyle('cap',fontName='Body',fontSize=8.8,leading=12.4,textColor=INK)
ST_FIGCAP=ParagraphStyle('fc',fontName='Fig',fontSize=7,leading=9.4,textColor=DIM)

def _mstats():
    rows=list(csv.DictReader(open(os.path.join(MDIR,'100x-water-200mp','data','clean_spores.csv'))))
    L=[float(r['L_um']) for r in rows]; W=[float(r['W_um']) for r in rows]
    return len(rows),sum(L)/len(L),sum(W)/len(W)
def _fall_minutes(Lm,Wm):
    """Stokes settling of a sphere of the spore's volume, spore density 1.1-1.2 g/cm3, over the page height"""
    de=(Lm*Wm*Wm)**(1/3)*1e-6
    v=[(rho-1.2)*9.81*de*de/(18*1.81e-5) for rho in (1100,1200)]
    m=[TH/72*0.0254/x/60 for x in v]
    words='zero one two three four five six seven eight nine ten'.split()
    lo,hi=math.floor(min(m)),math.ceil(max(m))
    return f"{words[lo]} to {words[hi]}" if hi>lo else f"about {words[lo]}"
def cited(p,subs,dim=DIM):
    h=ital(p['text'].format(**subs))
    if p['sources']:
        h+=f'<br/><font name="Fig" size="7" color="{dim.hexval().replace("0x","#")}">— '+'; '.join(ital(l) for l,_ in p['sources'])+'</font>'
    return h
def paras(bk,ps,x,y,w,subs,style=ST_M,dim=DIM):
    st=ParagraphStyle('src',fontName='Fig',fontSize=7,leading=9.4,textColor=dim)
    for p in ps:
        y-=bk.para(ital(p['text'].format(**subs)),x,y,w,style)
        if p['sources']: y-=2; y-=bk.para('— '+'; '.join(ital(l) for l,_ in p['sources']),x,y,w,st)
        y-=style.spaceAfter
    return y
def _photo(bk,p,x,y,w,h):
    c=bk.c; c.drawImage(placed(p,w),x,y,w,h); c.linkURL(fullres(p),(x,y,x+w,y+h),relative=0)
    c.setFont('Fig',5.8); c.setFillColor(FAINT); c.drawString(x,y-7.2,str(FIG[p]))
def _head(bk,spec,l,t,ink=INK,gold=GOLD):
    bk.text(l,t+0.24*inch,spec['label'],'FigS',6.5,gold,cs=1.5)
    bk.text(l,t-38,spec['title'],'Disp',40,ink)
    return t-0.86*inch

# --- drawing helpers ---
def _bez(p0,p1,p2,p3,n=24):
    return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*cc+t**3*d for a,b,cc,d in zip(p0,p1,p2,p3)) for t in (i/n for i in range(n+1))]
def _tube(c,pts,w0,w1,fill,stroke=INK,lw=0.7):
    """a tapering horn along a centreline: width w0 at the start, w1 at the tip"""
    L,R=[],[]
    for i,(x,y) in enumerate(pts):
        a=pts[min(i+1,len(pts)-1)]; b=pts[max(i-1,0)]; dx,dy=a[0]-b[0],a[1]-b[1]; n=math.hypot(dx,dy) or 1
        nx,ny=-dy/n,dx/n; w=(w0+(w1-w0)*i/(len(pts)-1))/2
        L.append((x+nx*w,y+ny*w)); R.append((x-nx*w,y-ny*w))
    p=c.beginPath(); p.moveTo(*L[0])
    for q in L[1:]: p.lineTo(*q)
    tip=pts[-1]; p.curveTo(L[-1][0]+(tip[0]-pts[-2][0])*0.6,L[-1][1]+(tip[1]-pts[-2][1])*0.6,R[-1][0]+(tip[0]-pts[-2][0])*0.6,R[-1][1]+(tip[1]-pts[-2][1])*0.6,*R[-1])
    for q in R[-2::-1]: p.lineTo(*q)
    p.close(); c.setFillColor(fill); c.setStrokeColor(stroke); c.setLineWidth(lw); c.drawPath(p,stroke=1,fill=1)
def _sporeshape(c,x,y,a,b,ang,fill=SPORE,stroke=INK,hi=True,lw=0.7):
    """a spore seen side on: one side fuller, the inner (adaxial, local -y) side flatter, a small peg at the base"""
    c.saveState(); c.translate(x,y); c.rotate(ang)
    p=c.beginPath(); N=72
    for i in range(N+1):
        t=2*math.pi*i/N; px=a*math.cos(t); s=math.sin(t); py=b*s*(1.0 if s>0 else 0.72)
        px*=1-0.06*(1 if math.cos(t)>0 else -1)*(1-abs(s))   # a touch blunter at the far end
        (p.moveTo if i==0 else p.lineTo)(px,py)
    p.close(); c.setFillColor(fill); c.setStrokeColor(stroke); c.setLineWidth(lw); c.drawPath(p,stroke=1,fill=1)
    c.setFillColor(fill); c.circle(-a*0.93,-b*0.42,b*0.2,stroke=1,fill=1)        # the hilar peg
    if hi:
        c.setFillColor(SPORE_HI); c.setFillAlpha(0.55); c.ellipse(a*0.05,b*0.22,a*0.62,b*0.68,stroke=0,fill=1); c.setFillAlpha(1)
    c.restoreState()
def _lens(c,x,y,a,b,ang,lw=0.6):
    c.saveState(); c.translate(x,y); c.rotate(ang)
    c.setFillColor(WATER); c.setStrokeColor(WATER_S); c.setLineWidth(lw); c.ellipse(-a,-b,a,b,stroke=1,fill=1)
    c.setFillColor(white); c.setFillAlpha(0.8); c.ellipse(-a*0.5,b*0.05,a*0.05,b*0.55,stroke=0,fill=1); c.setFillAlpha(1)
    c.restoreState()
def _lab(bk,x,y,t,tx,ty,col=INK,right=False,size=7.4):
    """a label at (tx,ty) with a hairline to the point (x,y)"""
    c=bk.c; c.setStrokeColor(col); c.setLineWidth(0.4); w=c.stringWidth(t,'Fig',size)
    ax=tx-2 if right else tx+w+2
    sx=(tx-w if right else tx); c.line(x,y,(sx+w+2) if not right and x>tx+w else (sx-2 if x<sx else sx+w/2),ty+2.4)
    bk.text(tx,ty,t,'Fig',size,col,right=right)

def launch_panel(bk,x,y,w,h,stage):
    """one moment of the throw, close up: the head of a spore-making cell enters from the left; on its horn, the spore"""
    c=bk.c; u=h/10.9; X=lambda v:x+(v+1.4)*u; Y=lambda v:y+v*u
    c.saveState(); p=c.beginPath(); p.roundRect(x,y,w,h,5); c.clipPath(p,stroke=0,fill=0)
    c.setFillColor(PANEL); c.rect(x,y,w,h,stroke=0,fill=1)
    hx,hy,hr=1.3,1.7,3.6
    p=c.beginPath(); p.moveTo(X(-3),Y(hy-hr*0.8)); p.curveTo(X(-1),Y(hy-hr*0.95),X(hx-1),Y(hy-hr),X(hx),Y(hy-hr))
    p.curveTo(X(hx+hr*0.56),Y(hy-hr),X(hx+hr),Y(hy-hr*0.56),X(hx+hr),Y(hy)); p.curveTo(X(hx+hr),Y(hy+hr*0.56),X(hx+hr*0.56),Y(hy+hr),X(hx),Y(hy+hr))
    p.curveTo(X(hx-1),Y(hy+hr),X(-1),Y(hy+hr*0.95),X(-3),Y(hy+hr*0.8)); p.close()
    c.setFillColor(CELL); c.setStrokeColor(INK); c.setLineWidth(0.8); c.drawPath(p,stroke=1,fill=1)
    def horn(a_deg,tip,bend):
        a=math.radians(a_deg); bx,by=hx+(hr-0.15)*math.cos(a),hy+(hr-0.15)*math.sin(a)
        pts=_bez((X(bx),Y(by)),(X(bx+bend[0]),Y(by+bend[1])),(X(tip[0]-0.9),Y(tip[1]-0.1)),(X(tip[0]),Y(tip[1])),20)
        _tube(c,pts,1.15*u,0.28*u,CELL,lw=0.8); return X(tip[0]),Y(tip[1])
    horn(-12,(7.6,0.25),(0.9,-0.2))
    tx,ty=horn(52,(6.3,6.0),(0.5,0.9))
    A,Bb,ang=3.6*u,2.1*u,15; r=math.radians(ang); ux,uy=math.cos(r),math.sin(r); nx,ny=math.sin(r),-math.cos(r)
    px,py=-0.93*A,-0.42*Bb
    sx,sy=tx-(px*ux-py*uy),ty-(px*uy+py*ux)          # the spore's peg sits on the horn's tip
    film=lambda cx,cy,th: _lens(c,cx-0.12*A*ux+Bb*0.80*nx,cy-0.12*A*uy+Bb*0.80*ny,A*0.46,th*u,ang)
    if stage<4:
        _sporeshape(c,sx,sy,A,Bb,ang,lw=0.8)
        if stage>=2: film(sx,sy,0.24 if stage==2 else 0.3)
        if stage==2: _lens(c,tx+0.62*u*nx+0.15*u*ux,ty+0.62*u*ny+0.15*u*uy,0.6*u,0.6*u,0)
        if stage==3: _lens(c,tx+1.12*u*nx+0.45*u*ux,ty+1.12*u*ny+0.45*u*uy,1.12*u,1.12*u,0)
    else:
        dx,dy=6.2*u,0.9*u
        for k,off in enumerate((-1.0,0,1.0)):
            c.setStrokeColor(Color(GOLD.red,GOLD.green,GOLD.blue,0.3+0.25*k)); c.setLineWidth(1.0)
            c.line(sx-A*0.3+off*0.25*u,sy+off*1.05*u+dy*0.2,sx+dx-A-0.5*u,sy+dy+off*0.85*u)
        _sporeshape(c,sx+dx,sy+dy,A,Bb,ang,lw=0.8)
        _lens(c,sx+dx-0.1*A*ux+Bb*0.92*nx,sy+dy-0.1*A*uy+Bb*0.92*ny,A*0.58,0.55*u,ang)
        c.setFillColor(INK); c.circle(tx,ty,0.16*u,stroke=0,fill=1)
    c.restoreState()
    c.setStrokeColor(RULE); c.setLineWidth(0.6); c.roundRect(x,y,w,h,5,stroke=1,fill=0)
    return dict(u=u,sx=sx,sy=sy,A=A,B=Bb,nx=nx,ny=ny,ux=ux,uy=uy,tip=(tx,ty),X=X,Y=Y)

def _lead(bk,x0,y0,x1,y1,t,col,right=False):
    """a hairline from the label end (x1,y1) to the point (x0,y0), the label set beyond it"""
    c=bk.c; c.setStrokeColor(col); c.setLineWidth(0.45); c.line(x0,y0,x1,y1)
    bk.text(x1+(-3 if right else 3),y1-2.6,t,'Fig',7.4,col,right=right)

def throw_figure(bk,x,ytop,w,caps):
    gap=0.24*inch; pw=(w-gap)/2; ph=1.5*inch; y=ytop
    for row in range(2):
        hh=0
        for col in range(2):
            k=row*2+col; px=x+col*(pw+gap); py=y-ph
            g=launch_panel(bk,px,py,pw,ph,k+1); u=g['u']; X,Y=g['X'],g['Y']
            bk.text(px+8,py+ph-22,str(k+1),'Disp',17,GOLD)
            if k==0:
                _lead(bk,g['sx']+g['A']*0.62,g['sy']+g['B']*0.45,X(15.2),Y(8.9),'spore',INK)
                _lead(bk,g['tip'][0]-0.9*u,g['tip'][1]-0.45*u,X(8.8),Y(3.4),'horn',INK)
                bk.text(X(1.6),Y(1.55),'cell','Fig',7.4,INK,center=True)
            if k==1:
                tx,ty=g['tip']; _lead(bk,tx+0.95*u*g['nx'],ty+0.95*u*g['ny'],X(10.6),Y(1.6),'drop of water',WATER_S)
                fx,fy=g['sx']+g['B']*1.0*g['nx']+0.2*g['A']*g['ux'],g['sy']+g['B']*1.0*g['ny']+0.2*g['A']*g['uy']
                _lead(bk,fx,fy,X(15.0),Y(4.0),'film of water',WATER_S)
            hh=max(hh,Paragraph(caps[k],ST_CAP).wrap(pw,999)[1])
        for col in range(2): bk.para(caps[row*2+col],x+col*(pw+gap),y-ph-6,pw,ST_CAP)
        y-=ph+6+hh+14
    return y

def fall_figure(bk,x,y,w,h):
    """the cap on the paper, cut across its gills: one spore thrown and falling, every gap raining spores, the print piling up below"""
    c=bk.c; import random; rnd=random.Random(7)
    paper=y+0.36*inch; top=y+h-0.42*inch; bot=paper+0.55*inch
    c.setFillColor(CELL2); p=c.beginPath(); p.moveTo(x,top); p.curveTo(x+w*0.22,y+h+0.06*inch,x+w*0.78,y+h+0.06*inch,x+w,top); p.close(); c.drawPath(p,stroke=0,fill=1)
    c.setStrokeColor(INK); c.setLineWidth(0.8); c.line(x,top,x+w,top); bk.text(x+w/2,top+0.16*inch,'cap','Ital',9,INK,center=True)
    n=4; sp=w/n; xs=[x+sp*(i+0.5) for i in range(n)]; gaps=[(xs[i]+xs[i+1])/2 for i in range(n-1)]
    gw_t,gw_b=0.24*inch,0.08*inch
    half=lambda yy: gw_t/2-(gw_t-gw_b)/2*(top-yy)/(top-bot)
    # spores falling down every gap: a dotted rain, plus the dust they leave
    for g in gaps:
        if g==gaps[1]: continue          # the followed spore falls alone down its gap
        yy=bot+0.05*inch; k=0
        while yy<top-0.35*inch:
            c.setFillColor(Color(SPORE.red,SPORE.green,SPORE.blue,0.5)); c.setStrokeColor(Color(0,0,0,0)); _sporeshape(c,g+rnd.uniform(-1.2,1.2),yy,1.9,1.15,90+rnd.uniform(-15,15),fill=Color(SPORE.red,SPORE.green,SPORE.blue,0.45),stroke=Color(0,0,0,0),hi=False,lw=0.1)
            yy+=rnd.uniform(0.22,0.32)*inch; k+=1
    for gx in xs:
        p=c.beginPath(); p.moveTo(gx-gw_t/2,top); p.lineTo(gx+gw_t/2,top); p.lineTo(gx+gw_b/2,bot+gw_b/2)
        p.curveTo(gx+gw_b/2,bot-1.5,gx-gw_b/2,bot-1.5,gx-gw_b/2,bot+gw_b/2); p.close()
        c.setFillColor(CELL); c.setStrokeColor(INK); c.setLineWidth(0.7); c.drawPath(p,stroke=1,fill=1)
        for k in range(14):
            yy=top-0.1*inch-k*(top-bot-0.18*inch)/13
            for s in (1,-1): _sporeshape(c,gx+s*(half(yy)+2.4),yy,2.2,1.3,0 if s>0 else 180,hi=False,lw=0.3)
    # the paper, and a heap of dust under each gap
    c.setFillColor(HexColor('#fbfaf6')); c.setStrokeColor(RULE); c.setLineWidth(0.6); c.rect(x-0.12*inch,paper-0.1*inch,w+0.24*inch,0.1*inch,stroke=1,fill=1)
    c.setStrokeColor(INK); c.setLineWidth(0.8); c.line(x-0.12*inch,paper,x+w+0.12*inch,paper)
    hw=(sp-gw_b)*0.36
    for g in gaps+[xs[0]-sp/2,xs[-1]+sp/2]:
        a,b_=max(g-hw,x-0.1*inch),min(g+hw,x+w+0.1*inch)
        if b_-a<4: continue
        p=c.beginPath(); p.moveTo(a,paper); p.curveTo(a+(b_-a)*0.28,paper+9,b_-(b_-a)*0.28,paper+9,b_,paper); p.close()
        c.setFillColor(SPORE); c.drawPath(p,stroke=0,fill=1)
        for k in range(40):
            c.setFillColor(Color(SPORE.red,SPORE.green,SPORE.blue,rnd.uniform(0.3,0.8))); xx=rnd.uniform(a,b_)
            c.circle(xx,paper+rnd.uniform(0,7.2)*(1-abs((xx-(a+b_)/2)/((b_-a)/2+0.01))),rnd.uniform(0.3,0.6),stroke=0,fill=1)
    bk.text(x+w+0.12*inch,paper-0.28*inch,'paper','Ital',8.5,INK,right=True)
    # one spore, followed: off the face of the second gill, into the gap, and down
    g0=gaps[1]; ly=top-0.1*inch-3*(top-bot-0.18*inch)/13; lx=xs[1]+half(ly)+2.4
    c.setStrokeColor(GOLD); c.setLineWidth(1.3)
    p=c.beginPath(); p.moveTo(lx+2.5,ly); p.curveTo(lx+(g0-lx)*0.55,ly+5,g0-1,ly+4,g0,ly-3); c.drawPath(p,stroke=1,fill=0)
    c.setDash(1.4,2.6); c.line(g0,ly-3,g0,paper+13); c.setDash()
    a=c.beginPath(); a.moveTo(g0-3.4,paper+16); a.lineTo(g0+3.4,paper+16); a.lineTo(g0,paper+9.5); a.close(); c.setFillColor(GOLD); c.drawPath(a,stroke=0,fill=1)
    _sporeshape(c,g0,ly-0.62*inch,2.7,1.6,90,fill=GOLD,stroke=GOLD,hi=False)
    lab=lambda tx,ty,t,col=GOLD: bk.text(tx,ty,t,'Fig',7.2,col)
    lab(g0+0.07*inch,ly+2,'thrown,'); lab(g0+0.07*inch,ly-7.3,'about 0.1 mm'); lab(g0+0.09*inch,ly-0.65*inch,'falls'); lab(g0+0.09*inch,paper+0.27*inch,'lands under its gap')
    gl=xs[-1]+0.42*inch; bk.text(gl+0.02*inch,top-0.5*inch,'gill','Fig',7.6,INK)
    c.setStrokeColor(INK); c.setLineWidth(0.4); c.line(gl,top-0.48*inch,xs[-1]+gw_t*0.38,top-0.47*inch)
    bk.text(x+w/2,paper-0.28*inch,'the print: a heap of dust under every gap, bare paper under every gill','Fig',7.6,INK,center=True)

def _htext(bk,x,y,t,font,size,col,right=False):
    c=bk.c; w=c.stringWidth(t,font,size); x0=x-w if right else x
    to=c.beginText(); to.setTextOrigin(x0,y); to.setFont(font,size); to.setTextRenderMode(1)
    c.saveState(); c.setStrokeColor(white); c.setLineWidth(2.6); c.setLineJoin(1); to.textOut(t); c.drawText(to); c.restoreState()
    bk.text(x,y,t,font,size,col,right=right)

def mn_map(bk,x,y,w,spec,live):
    """Minnesota, its counties, and where each slender pholiota in GBIF was collected"""
    c=bk.c; M=json.load(open(f'{HERE}/mn-map.json'))
    lon0,lon1,lat0,lat1=-97.25,-89.45,43.45,49.42; k=math.cos(math.radians(46.3))
    sc=w/((lon1-lon0)*k); h=(lat1-lat0)*sc
    P_=lambda lo,la:(x+(lo-lon0)*k*sc,y+(la-lat0)*sc)
    def rings(geom):
        cs=geom['c'] if isinstance(geom,dict) else geom; t=geom.get('type','Polygon') if isinstance(geom,dict) else 'Polygon'
        return [r for poly in cs for r in poly] if t=='MultiPolygon' else cs
    def path(ring):
        p=c.beginPath(); p.moveTo(*P_(*ring[0]))
        for q in ring[1:]: p.lineTo(*P_(*q))
        p.close(); return p
    shade={pt[4] for pt in spec['points']}
    for nm,g in M['counties'].items():
        for ring in rings(g):
            col=HexColor('#efe1c2') if nm==spec['here'][4] else (HexColor('#ece7dc') if nm in shade else None)
            c.setStrokeColor(RULE); c.setLineWidth(0.35)
            if col: c.setFillColor(col); c.drawPath(path(ring),stroke=1,fill=1)
            else: c.drawPath(path(ring),stroke=1,fill=0)
    for ring in M['state']: c.setStrokeColor(INK); c.setLineWidth(0.9); c.drawPath(path(ring),stroke=1,fill=0)
    for nm,when,la,lo,_,side in spec['points']:
        X,Y=P_(lo,la); c.setFillColor(INK); c.circle(X,Y,3.0,stroke=0,fill=1); rt=side=='l'; o=-6 if rt else 6
        _htext(bk,X+o,Y+1.5,nm,'Fig',7.2,INK,right=rt); _htext(bk,X+o,Y-7,when,'Fig',6.6,DIM,right=rt)
    nm,when,la,lo,_,side=spec['here']; X,Y=P_(lo,la); rt=side=='l'; o=-11 if rt else 11
    c.setFillColor(GOLD); c.circle(X,Y,3.6,stroke=0,fill=1); c.setStrokeColor(GOLD); c.setLineWidth(0.8); c.circle(X,Y,7,stroke=1,fill=0)
    _htext(bk,X+o,Y+1.5,nm,'FigS',7.4,GOLD,right=rt); _htext(bk,X+o,Y-7,when,'Fig',6.6,GOLD,right=rt)
    if not live: _htext(bk,X+o,Y-15,'not yet in GBIF','Fig',6.6,GOLD,right=rt)
    return h

def _mframe(spec,name,px):
    """the round field of view on the dark page: a square around the field stop, outside the stop set to the page colour"""
    out=f'{BK}/img/{name}_{px}.jpg'
    if not os.path.exists(out):
        Image.MAX_IMAGE_PIXELS=None
        im=ImageOps.exif_transpose(Image.open(os.path.join(MDIR,'photos',spec['photo']))).convert('RGB')
        r=spec['r']; box=(round(spec['cx']-r),round(spec['cy']-r),round(spec['cx']+r),round(spec['cy']+r))
        im=im.crop(box).resize((px,px),Image.LANCZOS)
        m=Image.new('L',(px*2,px*2),0); ImageDraw.Draw(m).ellipse((4,4,px*2-4,px*2-4),fill=255); m=m.resize((px,px),Image.LANCZOS)
        im=Image.composite(im,Image.new('RGB',(px,px),(0x14,0x1b,0x16)),m); im.save(out,quality=92)
    return out
def _mspore(px):
    out=f'{BK}/img/mspore_{px}.jpg'
    if not os.path.exists(out):
        Image.MAX_IMAGE_PIXELS=None
        im=ImageOps.exif_transpose(Image.open(os.path.join(MDIR,'photos',M100['photo']))).convert('RGB')
        h=MSPORE['half']; im=im.crop((round(MSPORE['x']-h),round(MSPORE['y']-h),round(MSPORE['x']+h),round(MSPORE['y']+h)))
        im.resize((px,px),Image.LANCZOS).save(out,quality=93)
    return out
def _bar(c,x,y,length,label,col):
    c.setFillColor(col); c.rect(x,y,length,2.2,stroke=0,fill=1)
    c.setFont('Fig',6.6); c.drawString(x,y+5,label)

def micro_pages(bk,story):
    c=bk.c; n,Lm,Wm=_mstats(); M=MICRO
    pp=M['print_photo']
    subs=dict(page_min=_fall_minutes(Lm,Wm),print_page=bk.pm.get('micro',bk.n),n=n,L=f"{Lm:.1f}",W=f"{Wm:.1f}")
    # 1. brown dust: the print, and the question it raises
    l,r,b,t=bk.box(); W=r-l; bk.mark('micro'); c.bookmarkPage('micro'); c.addOutlineEntry('Under the microscope','micro',1)
    y=_head(bk,M['print'],l,t)
    ph_=y-b-0.12*inch; pw_=min(W*0.58,ph_*0.5)
    c.drawImage(thumb(pp,pw_,ph_),l,y-ph_,pw_,ph_); c.linkURL(fullres(pp),(l,y-ph_,l+pw_,y),relative=0)
    c.setFont('Fig',5.8); c.setFillColor(FAINT); c.drawString(l,y-ph_-7.2,str(FIG[pp])); bk.figpage.setdefault(pp,bk.n)
    tx=l+pw_+0.3*inch; tw=r-tx
    gp=M['gills_photo']; gww=tw; ghh=gww/aspect(gp); gy=y-ghh       # the gills, top-aligned with the print
    _photo(bk,gp,tx,gy,gww,ghh); bk.figpage.setdefault(gp,bk.n)
    yy=gy-3-bk.para(ital(M['print']['gills_caption']),tx+0.25*inch,gy-3,gww-0.25*inch,ST_FIGCAP)
    paras(bk,M['print']['paras'],tx,yy-0.3*inch,tw,subs)
    kh=Paragraph(ital(M['print']['kicker']),ST_KICK).wrap(tw,999)[1]   # the kicker closes the page, level with the print's foot
    bk.para(ital(M['print']['kicker']),tx,y-ph_+kh-4,tw,ST_KICK)
    bk.end()
    # 2. thrown
    l,r,b,t=bk.box(); W=r-l
    y=_head(bk,M['throw'],l,t)
    y=paras(bk,M['throw']['intro'],l,y,W*0.88,subs)-4
    y=throw_figure(bk,l,y,W,M['throw']['panels'])
    y=paras(bk,M['throw']['paras'],l,y,W*0.88,subs)
    kk=M['throw']['kicker']; y-=4; y-=bk.para(ital(kk['text']),l,y,W*0.88,ST_KICK)+2
    y-=bk.para('— '+'; '.join(ital(a) for a,_ in kk['sources']),l,y,W*0.88,ParagraphStyle('src',fontName='Fig',fontSize=7,leading=9.4,textColor=DIM))
    bk.end()
    # 3. then let go
    l,r,b,t=bk.box(); W=r-l
    y=_head(bk,M['fall'],l,t)
    fh=4.1*inch; fall_figure(bk,l+0.1*inch,y-fh,W-0.2*inch,fh); y-=fh+0.12*inch
    bk.text(l,y,M['fall']['caption'],'Fig',6.9,DIM); y-=0.3*inch
    paras(bk,M['fall']['paras'],l,y,W*0.88,subs)
    bk.end()
    # 4. a fifth of a millimetre (dark ground)
    c.setFillColor(DARK); c.rect(0,0,PW,PH,stroke=0,fill=1)
    l,r,b,t=bk.box(); W=r-l
    _head(bk,M['scope'],l,t,DINK,DGOLD)
    D1=4.0*inch; D0=2.15*inch; ytop=t-0.86*inch
    x1=r-D1; x0=l; o40=(D1-D0)/2          # the 40x circle sits level with the centre of the 100x one
    f100=_mframe(M100,'m100',round(D1/72*PPI)); f40=_mframe(M40,'m40',round(D0/72*PPI))
    c.drawImage(f100,x1,ytop-D1,D1,D1); c.linkURL(fullres(MF100),(x1,ytop-D1,x1+D1,ytop),relative=0)
    c.drawImage(f40,x0,ytop-D0-o40,D0,D0); c.linkURL(fullres(MF40),(x0,ytop-D0-o40,x0+D0,ytop-o40),relative=0)
    _bar(c,x1+D1-0.25*inch-D1*20/M100['field'],ytop-D1+0.12*inch,D1*20/M100['field'],'20 µm',DINK)
    _bar(c,x0+D0/2-D0*100/M40['field']/2,ytop-D0-o40-0.2*inch,D0*100/M40['field'],'100 µm',DINK)
    bk.text(x0,ytop-D0-o40-0.4*inch,'40×   ·   THE PRINT','FigS',6.6,DGOLD,cs=1.2)
    bk.text(x1,ytop-D1-0.12*inch,'100× OIL   ·   SPORES IN WATER','FigS',6.6,DGOLD,cs=1.2)
    c.setFont('Fig',6); c.setFillColor(DDIM)
    c.drawRightString(x0+D0,ytop-D0-o40-0.4*inch,str(FIG[MF40])); c.drawRightString(x1+D1,ytop-D1-0.12*inch,str(FIG[MF100]))
    bk.figpage.setdefault(MF40,bk.n); bk.figpage.setdefault(MF100,bk.n)
    S1=2.75*inch; sy=ytop-D1-0.45*inch-S1
    sp=_mspore(round(S1/72*PPI)); c.drawImage(sp,l,sy,S1,S1); c.linkURL(fullres(MF100),(l,sy,l+S1,sy+S1),relative=0)
    span_um=2*MSPORE['half']*M100['field']/(2*M100['r'])
    _bar(c,l+S1-0.18*inch-S1*2/span_um,sy+0.14*inch,S1*2/span_um,'2 µm',INK)
    subs['mag']=f"{round(S1/72*25.4e3/span_um,-3):,.0f}"
    bk.text(l,sy-0.2*inch,'ONE SPORE, 7.3 × 4.3 µm','FigS',6.6,DGOLD,cs=1.2)
    nx=l+S1+0.35*inch
    paras(bk,M['scope']['notes'],nx,sy+S1,r-nx,subs,ST_MD,DDIM)
    bk.end()
    # 5. seven before this one
    l,r,b,t=bk.box(); W=r-l; R_=M['record']; live=R_['gbif_live']
    y=_head(bk,R_,l,t)
    mw=W*0.52; mh=mn_map(bk,l,y-(W*0.52)*(49.42-43.45)/((-89.45+97.25)*math.cos(math.radians(46.3))),mw,R_,live)
    ym=y-mh
    ym-=0.12*inch; ym-=bk.para(ital(R_['map_caption']),l,ym,mw*0.95,ST_FIGCAP)
    tx=l+mw+0.3*inch; tw=r-tx
    yy=paras(bk,R_['paras'][:1],tx,y,tw,subs)
    y2=min(yy,ym-0.22*inch)
    y2=paras(bk,R_['paras'][1:],l,y2,W*0.88,subs)
    paras(bk,[R_['reveal_live' if live else 'reveal']],l,y2,W*0.88,subs,ParagraphStyle('rv',parent=ST_M,fontSize=12,leading=18))
    bk.end()

def build(path,pm):
    bk=Book(path,pm); c=bk.c
    # cover
    plate_cover(bk,'dark')
    c.showPage(); bk.n+=1
    # colophon
    l,r,b,t=bk.box(); W=r-l
    cs=ParagraphStyle('k',fontName='Body',fontSize=8.6,leading=13,textColor=INK,spaceAfter=6)
    asof=date.fromisoformat(GRADES['as_of'])
    txt=[f"<b>{TITLE}</b>",
     "By Jacob Hadjiyanis, assisted by Claude. "+VERSION,
     "Photographs and field notes by Jacob Hadjiyanis, Saint John's Arboretum, Collegeville, Minnesota, September 27 – November 7, 2026, and through the microscope on December 3. The oak and the fly agaric in About the author were found elsewhere in Minnesota. Every photograph was taken on a Samsung Galaxy S24 Ultra.",
     "Photographs and text are licensed under Creative Commons Attribution 4.0 (CC BY 4.0). Credit: Jacob Hadjiyanis.",
     "This book records what grew and how it changed; it is not a guide to identification or edibility. Many wild mushrooms are toxic, some fatally, and dangerous species can closely resemble edible ones.",
     "Each visit carries its date, time, and the number of days since the first visit in its series, with a QR code to its record on iNaturalist (observer: ieatfrogsandbugsanddirt), where identifications, locations and every photo of the visit live. Click any photograph for its full-resolution original. Full-resolution photographs are on Wikimedia Commons as User:Manly unicorn 496. All links are listed at the back of the book.",
     f"Identifications are the photographer's. A visit marked <i>research grade</i> has had its identification confirmed by the iNaturalist community as of {asof.strftime('%B')} {asof.day}, {asof.year}; other visits carry the photographer's identification. The QR code on each visit shows its current status.",
     f"DOI: doi.org/{DOI}",
     f'This book on iNaturalist: <a href="{JOURNAL}" color="#9c6d14">the journal post “Fall Flush at Saint John\'s Arboretum (2026), a free photo book”</a> by ieatfrogsandbugsanddirt, with a photo from every series.',
     f"Project files, scripts and source for this book: {REPO}",
     f"This book shows {len(FIG)-2} of the {sum(len(v[4]) for v in O.values())} photographs taken on these visits, each led by the photo its observation leads with on iNaturalist, and two taken through the microscope. Every photograph carries a figure number; the Image sources list at the back gives each figure's iNaturalist and Wikimedia Commons link.",
     "Cover: every subject followed across more than one visit, under its name, from the lead photograph of each visit; the small numbers are days since the first visit."]
    yy=b+sum(Paragraph(p,cs).wrap(W*0.72,9999)[1]+6 for p in txt)
    for p in txt: yy-=bk.para(p,l,yy,W*0.72,cs)+6
    QD=0.85*inch; bk.qr('https://doi.org/'+DOI,r-QD,b,QD,INK)
    c.setFont('Fig',6.2); c.setFillColor(DIM); c.drawRightString(r,b-9,'doi.org/'+DOI)
    bk.end(num=False)
    # contents
    l,r,b,t=bk.box(); W=r-l; bk.mark('contents')
    bk.text(l,t-34,'Contents','Disp',34,INK); y=t-90
    def line(label,key,font,size,indent=0):
        pg=str(pm.get(key,'')); c.setFont(font,size); c.setFillColor(INK); c.drawString(l+indent,y,label)
        c.setFont('Fig',size-2); c.setFillColor(DIM); c.drawRightString(r,y,pg)
        if pg: c.linkRect('',key,(l,y-3,r,y+size),relative=0)
    line('Introduction','intro','Disp',15); y-=32
    for g in GROUPS:
        y-=4; line(g,'g:'+g,'Disp',15); y-=21
        for s in [s for s in S if s['g']==g]:
            line(s['n'],'s:'+s['id'],'Body',10.5,0.28*inch); y-=16
            if s['id']==MICRO['after']: line('Under the microscope','micro','Ital',10.5,0.56*inch); y-=16
        y-=10
    y-=4; line('About the photographs','about','Disp',15); y-=26
    line('Image sources','figs','Disp',15)
    bk.end()
    # introduction
    l,r,b,t=bk.box(); W=r-l; c.bookmarkPage('intro'); c.addOutlineEntry('Introduction','intro',0); bk.mark('intro')
    bk.text(l,t-34,'Introduction','Disp',34,INK); y=t-84
    st=ParagraphStyle('in',fontName='Body',fontSize=11.5,leading=18,textColor=INK,spaceAfter=11)
    for p in story_paras(bk,'intro'): y-=bk.para(p,l,y,W*0.8,st)+st.spaceAfter
    bk.end()
    # body
    for g in GROUPS:
        sts=[s for s in S if s['g']==g]
        c.addOutlineEntry(g,'g:'+g,0)
        divider(bk,g,sts)
        for s in sts:
            c.addOutlineEntry(s['n'],'s:'+s['id'],1)
            top0=opener(bk,s)
            for k,o in enumerate(s['o'],1): visit_pages(bk,Visit(s,o,k),top0 if k==1 else None)
            if s['id'] in PLATES: plate_page(bk,s['id'])
            if s['id']==MICRO['after']: micro_pages(bk,s)
    # about the photographs
    l,r,b,t=bk.box(); W=r-l; c.bookmarkPage('about'); c.addOutlineEntry('About the photographs','about',0); bk.mark('about')
    bk.text(l,t-34,'About the photographs','Disp',30,INK)
    md=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','notes.md'),encoding='utf-8').read().split('## How these photos got to Wikimedia Commons')[1]
    paras=[x.strip() for x in md.split('\n\n') if x.strip() and not x.strip().startswith('Scripts')]
    y=t-76; ab=ParagraphStyle('a',fontName='Body',fontSize=9.4,leading=14,textColor=INK)
    for p in paras:
        p=esc(p); p=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',p); p=re.sub(r'\[(.+?)\]\((.+?)\)',r'\1',p); p=re.sub(r'`(.+?)`',r'\1',p)
        y-=bk.para(p,l,y,W*0.86,ab)+8
    bk.end()
    sources(bk,pm)
    for p,pg in bk.figpage.items(): bk.newpm['fig:'+str(p)]=pg
    if MODE=='print' and (bk.n-1)%2: bk.end(num=False)   # print needs an even count; the screen book doesn't
    c.save(); return bk

def sources(bk,pm):
    """every link in the book, grouped the way the book is: series, visit, then each figure on one line"""
    c=bk.c
    def page(first):
        l,r,b,t=bk.box()
        if first:
            c.bookmarkPage('figs'); c.addOutlineEntry('Image sources','figs',0); bk.mark('figs'); bk.mark('index')
            bk.text(l,t-34,'Image sources','Disp',30,INK)
            bk.para('Every photograph in this book, by figure number. All photographs by Jacob Hadjiyanis, CC BY 4.0. Each has an iNaturalist photo page and, where a full-resolution original exists, a Wikimedia Commons file page.',l,t-48,(r-l)*0.8,ParagraphStyle('i',fontName='Body',fontSize=8.6,leading=12.4,textColor=DIM))
            y=t-96
            for lab,u in [('All observations on iNaturalist','https://www.inaturalist.org/observations?user_id=ieatfrogsandbugsanddirt&verifiable=any'),('All time series on Wikimedia Commons',SERIES_ROOT),('Project repository (GitHub)','https://'+REPO),('This book (DOI)','https://doi.org/'+DOI),('This book on iNaturalist (journal)',JOURNAL)]+([(LAYOUT['standing']['project']+' (iNaturalist)',LAYOUT['standing']['url'])] if 'standing' in LAYOUT else []):
                bk.text(l,y,lab,'FigS',7.6,INK); ut=u.replace('https://',''); fs=7.2
                if c.stringWidth(lab,'FigS',7.6)>1.85*inch: y-=10   # a long label puts its link on the next line
                while c.stringWidth(ut,'Fig',fs)>r-l-1.9*inch and fs>5.4: fs-=0.1
                c.setFont('Fig',fs); c.setFillColor(GOLD); c.drawString(l+1.9*inch,y,ut); c.linkURL(u,(l,y-2,r,y+8),relative=0); y-=11.5
            return l,r,b,y-16
        return l,r,b,t
    l,r,b,y=page(True)
    CI=0.3*inch; CC=l+CI+1.62*inch
    for g in GROUPS:
        for s in [s for s in S if s['g']==g]:
            if y-60<b: bk.end(); l,r,b,y=page(False)
            bk.text(l,y,s['n'],'Disp',12,INK); y-=11
            su=SERIESURL.get(s['n']) or next((COMMONS[o] for o in s['o'] if o in COMMONS),None)
            if su:
                c.setFont('Fig',6.4); c.setFillColor(GOLD); c.drawString(l,y,su.replace('https://','')); c.linkURL(su,(l,y-2,r,y+7),relative=0)
            y-=13
            for o in s['o']:
                if y-12-8.2*len(PH_OF[o])<b: bk.end(); l,r,b,y=page(False)
                u=f'inaturalist.org/observations/{o}'
                c.setFont('FigS',6.8); c.setFillColor(INK); c.drawString(l,y,fdate(o));
                c.setFont('Body',7.6); c.drawString(l+0.48*inch,y,O[o][2])
                c.setFont('Fig',6.6); c.setFillColor(GOLD); c.drawString(CC,y,u); c.linkURL('https://www.'+u,(CC,y-2,CC+1.8*inch,y+7),relative=0)
                c.setFillColor(DIM); c.drawRightString(r,y,'p. '+str(pm.get(f'o:{o}',''))); y-=9.4
                for p in PH_OF[o]:
                    c.setFont('FigS',6); c.setFillColor(GOLD); c.drawRightString(l+CI-5,y,str(FIG[p]))
                    iu=f'inaturalist.org/photos/{p}'; c.setFont('Fig',5.9); c.setFillColor(DIM); c.drawString(l+CI,y,iu); c.linkURL('https://www.'+iu,(l+CI,y-2,CC-6,y+6),relative=0)
                    cu=CFILE.get(p)
                    if cu:
                        fs=5.9
                        while c.stringWidth(cu,'Fig',fs)>r-CC-0.3*inch and fs>4.6: fs-=0.1
                        c.setFont('Fig',fs); c.setFillColor(INK); c.drawString(CC,y,cu); c.linkURL('https://'+cu,(CC,y-2,r,y+6),relative=0)
                    else: c.setFont('Ital',5.9); c.setFillColor(DIM); c.drawString(CC,y,'not on Commons')
                    c.setFont('Fig',5.6); c.setFillColor(FAINT); c.drawRightString(r,y,str(pm.get('fig:'+str(p),'')))
                    y-=8.2
                y-=5
            if s['id']==MICRO['after']:
                if y-12-8.2*2<b: bk.end(); l,r,b,y=page(False)
                c.setFont('FigS',6.8); c.setFillColor(INK); c.drawString(l,y,'Dec 3')
                c.setFont('Body',7.6); c.drawString(l+0.48*inch,y,'Under the microscope: spores from the print')
                c.setFillColor(DIM); c.setFont('Fig',6.6); c.drawRightString(r,y,'p. '+str(pm.get('micro','')+3 if pm.get('micro') else '')); y-=9.4
                for p in (MF40,MF100):
                    c.setFont('FigS',6); c.setFillColor(GOLD); c.drawRightString(l+CI-5,y,str(FIG[p]))
                    iu=f'inaturalist.org/photos/{p}'; c.setFont('Fig',5.9); c.setFillColor(DIM); c.drawString(l+CI,y,iu); c.linkURL('https://www.'+iu,(l+CI,y-2,CC-6,y+6),relative=0)
                    cu=CFILE.get(p)
                    if cu:
                        fs=5.9
                        while c.stringWidth(cu,'Fig',fs)>r-CC-0.3*inch and fs>4.6: fs-=0.1
                        c.setFont('Fig',fs); c.setFillColor(INK); c.drawString(CC,y,cu); c.linkURL('https://'+cu,(CC,y-2,r,y+6),relative=0)
                    else: c.setFont('Ital',5.9); c.setFillColor(DIM); c.drawString(CC,y,'not on Commons')
                    c.setFont('Fig',5.6); c.setFillColor(FAINT); c.drawRightString(r,y,str(pm.get('fig:'+str(p),'')))
                    y-=8.2
                y-=5
            y-=10
    srcs={}
    for k in BLIPS:
        for bl in BLIPS[k]:
            for lab,u in bl['sources']: srcs.setdefault(u,lab)
    for part in ('print','throw','fall','scope','record'):
        sp=MICRO[part]
        for nt in sp.get('intro',[])+sp.get('paras',[])+sp.get('notes',[])+[sp[k] for k in ('kicker','reveal_live' if MICRO['record']['gbif_live'] else 'reveal') if isinstance(sp.get(k),dict)]:
            for lab,u in nt['sources']: srcs.setdefault(u,lab)
    if srcs:
        if y-30-21*len(srcs)<b: bk.end(); l,r,b,y=page(False)
        bk.text(l,y,'Sources for the notes','Disp',12,INK); y-=14
        for u,lab in srcs.items():
            y+=7.6; y-=bk.para(ital(lab),l,y,r-l,ParagraphStyle('sl',fontName='Body',fontSize=7.6,leading=9.5,textColor=INK)); y-=5.6   # para's top sits a line above the old baseline
            uu=u.replace('https://',''); fs=6.6
            while c.stringWidth(uu,'Fig',fs)>r-l and fs>4.8: fs-=0.1
            c.setFont('Fig',fs); c.setFillColor(GOLD); c.drawString(l,y,uu); c.linkURL(u,(l,y-2,r,y+7),relative=0); y-=12
    bk.end()

if __name__=='__main__':
    out=sys.argv[1]; pm={}
    for rnd in range(3): bk=build(out,pm); pm=bk.newpm
    print('pages',bk.n-1,'photos placed',len(bk.placed),'unique',len({p for _,p,*_ in bk.placed}),'figs',len(FIG))
    print('smallest prints (in)',[(p,round(a,2),round(b_,2)) for o,p,x,a,b_ in sorted(bk.placed,key=lambda x:x[3]*x[4])[:4]])
    print('lowest ppi',[(p,round(x)) for o,p,x,*_ in sorted(bk.placed,key=lambda x:x[2])[:6]])
    json.dump(pm,open(f'{BK}/pagemap.json','w'))

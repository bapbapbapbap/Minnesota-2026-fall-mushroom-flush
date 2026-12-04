"""EPUB, book v5. Run after prep.py and build.py:  python3 epub.py <screen.pdf from build.py> [out.epub]
The cover is page 1 of that PDF (needs pdftoppm). BOOK_WORK and PORTFOLIO as for build.py."""
import json,re,os,csv,zipfile,uuid,html,io,sys,subprocess
from datetime import date,datetime,timezone
from PIL import Image,ImageDraw,ImageFont
HOME=os.path.expanduser('~')
# BOOK_WORK: work folder (holds img/, data.json, S.js, fonts/). PORTFOLIO: the portfolio folder (index.html, commons-upload/); notes.md comes from this repository.
_HERE=os.path.dirname(os.path.abspath(__file__))
BK=os.environ.get('BOOK_WORK',_HERE); P=os.environ.get('PORTFOLIO',f'{HOME}/mnt/timeseries porfolio')
# --- data (same as print) ---
_h=open(f'{P}/index.html',encoding='utf-8').read().split('const O =')[1].split('const S =')[0]
O={int(m.group(1)):json.loads('['+m.group(2)+']]') for m in re.finditer(r'(\d+):\[(.*?)\]\],?\n',_h)}
PH_OF={}; SRC={}
for _r in csv.DictReader(open(f'{_HERE}/../photo-picks.csv')):
    PH_OF[int(_r['obs'])]=[int(x) for x in _r['photos_in_book'].split()]
    for _p,_s in zip(_r['photos_in_book'].split(),_r['sources'].split()): SRC[_p]=(_s,)
LAYOUT=json.load(open(f'{_HERE}/layout.json',encoding='utf-8'))
s_js=open(f'{_HERE}/S.js',encoding='utf-8').read(); s_js=s_js[s_js.index('['):s_js.rindex(']')+1]
S=json.loads(re.sub(r'([{,]\s*)(\w+):',r'\1"\2":',s_js))
GROUPS=[]; [GROUPS.append(s['g']) for s in S if s['g'] not in GROUPS]
up={r['File'] for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')) if r['Status']=='uploaded'}
COMMONS={}; SERIESURL={}
for r in csv.DictReader(open(f'{P}/commons-upload/upload-batch.csv',encoding='utf-8-sig')):
    if r['File'] in up and r['SeriesPage']:
        u='https://commons.wikimedia.org/wiki/'+r['SeriesPage'].replace(' ','_'); COMMONS[int(r['Obs'])]=u; SERIESURL[r['Series']]=u
SERIES_ROOT='https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series'
CFILE={}
for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')):
    if r['Status']=='uploaded': CFILE[r['File'].split('_')[0]]='commons.wikimedia.org/wiki/File:'+r['Title'].replace(' ','_')
# a phone photo reused on several iNat photos was uploaded once; manifest.csv lists every iNat photo it covers
_mf=f'{P}/commons-upload/manifest.csv'
if os.path.exists(_mf):
    _byfile={r['File']:r['Title'] for r in csv.DictReader(open(f'{P}/commons-upload/upload-log.csv',encoding='utf-8-sig')) if r['Status']=='uploaded'}
    for r in csv.DictReader(open(_mf,encoding='utf-8-sig')):
        if r['File'] in _byfile:
            for u in r['iNatPhotos'].split(): CFILE.setdefault(u.rsplit('/',1)[1],'commons.wikimedia.org/wiki/File:'+_byfile[r['File']].replace(' ','_'))
SUPPORT={406258913,406451182,407925409,413400285,404201726,413400017,403994840,410012355,406200623}
def picks(oid): return PH_OF[oid]
def subj(o): return LAYOUT.get('subjects',{}).get(str(o),O[o][2])
STORY=json.load(open(f'{_HERE}/stories.json',encoding='utf-8'))
GRADES=json.load(open(f'{_HERE}/grades.json',encoding='utf-8')); RG=set(GRADES['research'])
_gd=date.fromisoformat(GRADES['as_of']); GDATE=f"{_gd.strftime('%B')} {_gd.day}, {_gd.year}"
BLIPS={k:v for k,v in json.load(open(f'{_HERE}/blips.json',encoding='utf-8')).items() if not k.startswith('_')}
VERSION='Version 5, December 2026.'
TITLE="Fall Flush at Saint John's Arboretum (2026)"
REPO='github.com/bapbapbapbap/fall-flush-saint-johns-arboretum'
DOI='10.5281/zenodo.24735471'   # concept DOI: always resolves to the newest version
JOURNAL='https://www.inaturalist.org/journal/ieatfrogsandbugsanddirt/140603-fall-flush-at-saint-john-s-arboretum-2026-a-free-photo-book'
def ital(t): return re.sub(r'\*(.+?)\*',r'<i>\1</i>',E(t))
def blips(key): return ''.join(f'<p class="blip">{ital(b["text"])} <span class="bsrc">\u2014 '+'; '.join(f'<a href="{E(u)}">{ital(l)}</a>' for l,u in b['sources'])+'</span></p>' for b in BLIPS.get(key,[]))
def sparas(key): return ''.join(f'<p>{E(p.strip())}</p>' for p in re.sub(r'\{page:[^}]+\}','later in this book',re.sub(r'on page \{page:[^}]+\}','later in this book',re.sub(r' \(page \{page:[^}]+\}\)','',STORY.get(key,'')))).split('\n\n') if p.strip())
FIX=[("Appologies","Apologies"),("Scot's pine","Scots pine")]
def note_of(o):
    t=O[o][3]
    for a,b in FIX: t=t.replace(a,b)
    return t
def dayn(o,obs):
    from datetime import date as _d
    f=lambda x:_d(*map(int,O[x][0][:10].split('-')))
    return (f(o)-f(min(obs,key=lambda x:O[x][0]))).days
FIG={}; FIGOBS={}; FIGSTORY={}
def _num():
    for g in GROUPS:
        for s_ in [x for x in S if x['g']==g]:
            for o in s_['o']:
                for p in picks(o):
                    if p not in FIG: FIG[p]=len(FIG)+1; FIGOBS[p]=o; FIGSTORY[p]=s_['id']
_num()
def dt(o): return O[o][0]
def fdate(o):
    y,m,dd=map(int,dt(o)[:10].split('-')); return date(y,m,dd).strftime('%b ')+str(dd)
def ftime(o):
    h,mi=map(int,dt(o)[11:16].split(':')); return f"{(h%12) or 12}:{mi:02d} {'AM' if h<12 else 'PM'}"
E=lambda t: html.escape(str(t),quote=True)

# --- images ---
EI=f'{BK}/epub_img'; os.makedirs(EI,exist_ok=True)
def eimg(p,maxside=2560,q=82):
    out=f'{EI}/{p}.jpg'
    if not os.path.exists(out):
        im=Image.open(f'{BK}/img/{p}.jpg').convert('RGB'); s=min(1,maxside/max(im.size))
        if s<1: im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
        assert im.width*im.height<=5_600_000
        im.save(out,quality=q,optimize=True,progressive=False)
    return f'{p}.jpg'
def ethumb(p):
    out=f'{EI}/t_{p}.jpg'
    if not os.path.exists(out):
        im=Image.open(f'{BK}/img/{p}.jpg'); w,h=im.size; m=min(w,h)
        im.crop(((w-m)//2,(h-m)//2,(w-m)//2+m,(h-m)//2+m)).resize((640,640),Image.LANCZOS).save(out,quality=80)
    return f't_{p}.jpg'
def efull(name):  # full-bleed composites from the print build, shrunk
    out=f'{EI}/{name}.jpg'
    if not os.path.exists(out):
        im=Image.open(f'{BK}/img/fb_screen_{name}.jpg'); s=2560/im.height
        im.resize((round(im.width*s),2560),Image.LANCZOS).save(out,quality=84)
    return f'{name}.jpg'
# cover with title, 1600x2560
def cover():
    out=f'{EI}/cover.jpg'
    subprocess.run(['pdftoppm','-jpeg','-jpegopt','quality=90','-scale-to-x','1600','-scale-to-y','-1','-f','1','-l','1','-singlefile',sys.argv[1],out[:-4]],check=True)
    return 'cover.jpg'

# --- xhtml ---
def page(title,body,cls=''):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head><meta charset="UTF-8"/><title>{E(title)}</title><link rel="stylesheet" type="text/css" href="../styles.css"/></head>
<body{f' class="{cls}"' if cls else ''}>
{body}
</body></html>'''
files={}  # name -> (title, xhtml, props)
IMGS=set(); 
def aspect_of(p):
    w,h=Image.open(f'{BK}/img/{p}.jpg').size; return w/h
def fig(p,cls='hero',K=0.95):
    """a photo and its figure number. A tall photo gets a width that keeps it about K times as tall as the
    text column is wide, set on the element itself so readers that ignore screen-height CSS still fit it"""
    IMGS.add(eimg(p)); a=aspect_of(p)
    st=f' style="width:{min(100,round(a*K*100))}%"' if cls!='detail' and a*K<1 else ''
    return f'<img class="{cls}"{st} src="../images/{p}.jpg" alt="Fig. {FIG[p]}"/><span class="fig">Fig. {FIG[p]}</span>'
def grid(cells,ncol,cls):
    """cells in a table, ncol to a row: tables lay out side by side in every reader"""
    rows=[cells[i:i+ncol] for i in range(0,len(cells),ncol)]
    w=f'{100/ncol:.1f}%'
    return f'<table class="{cls}">'+''.join('<tr>'+''.join(f'<td style="width:{w}">{c}</td>' for c in r)+''.join(f'<td style="width:{w}"></td>' for _ in range(ncol-len(r)))+'</tr>' for r in rows)+'</table>'

def lapse(st):
    """each subject followed across more than one visit in series st: (name, visits)"""
    names=[]
    for o in st['o']:
        if subj(o) not in names: names.append(subj(o))
    names.sort(key=lambda n_: n_.lower()!=st['n'].lower())
    return [(nm,[o for o in st['o'] if subj(o)==nm]) for nm in names if nm!='Human' and sum(subj(o)==nm for o in st['o'])>1]
def plate(sid):
    """time-lapse plate closing a series, as in print"""
    spec=LAYOUT['plates'][sid]; groups=[]
    if spec=='pair':
        ph=[p for p,*_ in LAYOUT['pair_crops']]; obs=[next(k for k,v in PH_OF.items() if p in v) for p in ph]
        groups.append(('Golden pholiota',list(zip(obs,ph))))
    else:
        for x in spec:
            st=next(t for t in S if t['id']==x)
            for nm,obs in lapse(st): groups.append((nm,[(o,PH_OF[o][0]) for o in obs]))
    out=['<section class="plate">']
    for nm,items in groups:
        first=min((o for o,_ in items),key=dt)
        out.append(f'<p class="kicker">{E(nm)}</p>'); cl=[]
        for o,p in items:
            IMGS.add(ethumb(p))
            cl.append(f'<a class="pt" href="{next(t["id"] for t in S if o in t["o"])}.xhtml#o{o}"><img src="../images/t_{p}.jpg" alt="{E(O[o][2])}, {E(fdate(o))}"/><span class="tdate">DAY {dayn(o,[x for x,_ in items])} <span class="tfig">{E(fdate(o))}</span></span></a>')
        out.append(grid(cl,3,'plategrid'))
    out.append('</section>')
    return ''.join(out)

# cover page
IMGS.add(cover())
files['cover.xhtml']=('Cover',page('Cover',f'<div class="coverpage"><img src="../images/cover.jpg" alt="{E(TITLE)}, by Jacob Hadjiyanis, assisted by Claude"/></div>','cover'),'')
col=f'''<section class="colophon" epub:type="copyright-page">
<h1 class="title">Fall Flush</h1>
<p class="subtitle">at Saint John's Arboretum, 2026</p>
<p class="byline">By Jacob Hadjiyanis, assisted by Claude</p>
<p>{VERSION} DOI: <a href="https://doi.org/{DOI}">doi.org/{DOI}</a></p>
<p>Photographs and field notes by Jacob Hadjiyanis, Saint John's Arboretum, Collegeville, Minnesota, September 27 – November 7, 2026. The oak and the fly agaric in About the author were found elsewhere in Minnesota. Every photograph was taken on a Samsung Galaxy S24 Ultra.</p>
<p>Photographs and text are licensed under Creative Commons Attribution 4.0 (CC BY 4.0). Credit: Jacob Hadjiyanis.</p>
<p>This book records what grew and how it changed; it is not a guide to identification or edibility. Many wild mushrooms are toxic, some fatally, and dangerous species can closely resemble edible ones.</p>
<p>Each observation links to its record on iNaturalist (observer: <a href="https://www.inaturalist.org/observations?user_id=ieatfrogsandbugsanddirt&amp;verifiable=any">ieatfrogsandbugsanddirt</a>), where identifications, locations and every photo of the visit live. Full-resolution photographs are on <a href="{SERIES_ROOT}">Wikimedia Commons</a> as User:Manly unicorn 496. All links are listed in the Index of links at the back.</p>
<p>Identifications are the photographer's. A visit marked <i>research grade</i> has had its identification confirmed by the iNaturalist community as of {GDATE}; other visits carry the photographer's identification. The link on each visit shows its current status.</p>
<p>Project files, scripts and source for this book: <a href="https://{REPO}">{REPO}</a></p>
<p>This book shows {len(FIG)} of the {sum(len(v[4]) for v in O.values())} photographs taken on these visits, each led by the photo its observation leads with on iNaturalist. Each visit carries its date, time, and the number of days since the first visit in its series. Every photograph carries a figure number; the <a href="figures.xhtml">Image sources</a> list at the back gives each figure's iNaturalist and Wikimedia Commons link.</p>
<p>Cover: every subject followed across more than one visit, under its name, from the lead photograph of each visit; the small numbers are days since the first visit.</p>
</section>'''
files['colophon.xhtml']=('Title page',page('Title page',col),'')

order=['cover.xhtml','colophon.xhtml','nav.xhtml']
files['intro.xhtml']=('Introduction',page('Introduction','<section class="intro" epub:type="introduction"><h1>Introduction</h1>'+sparas('intro')+'</section>'),'')
order.append('intro.xhtml')
nav_items=[]
for gi,g in enumerate(GROUPS):
    sts=[s for s in S if s['g']==g]
    gname=f'group{gi+1}.xhtml'
    fb='g_'+re.sub(r'\W','',g)
    if fb and os.path.exists(f'{BK}/img/fb_screen_{fb}.jpg'):
        cand=[abs(O[sts[0]['cover']][4][0])]+[abs(O[o][4][0]) for st in sts for o in st['o'] if O[o][4][0]>0]
        cand=[p for p in cand if SRC[str(p)][0]!='inat' and FIGOBS.get(p) not in SUPPORT]
        DIV={'Peak fall colors 2026':749742814,'Stinky dick':750706107}
        if g in DIV: cand=[DIV[g]]+cand
        IMGS.add(efull(fb)); art=f'<img class="divimg" src="../images/{fb}.jpg" alt="Fig. {FIG[cand[0]]}"/><span class="fig">Fig. {FIG[cand[0]]}</span>'
    else: art=''
    st_=''
    if g=='About the author' and 'standing' in LAYOUT:
        sd=LAYOUT['standing']; a_=date.fromisoformat(sd['as_of'])
        st_=f'<p class="list"><a href="{E(sd["url"])}">{E(sd["project"])}, iNaturalist</a> · most observations and species of {sd["observers"]} observers · {sd["observations"][0]} of {sd["observations"][1]} observations · {sd["species"][0]} of {sd["species"][1]} species · {a_.strftime("%B")} {a_.day}, {a_.year}</p>'
    body=f'<section class="divider" epub:type="part">{art}<h1>{E(g)}</h1><p class="list">{" · ".join(E(s["n"]) for s in sts)}</p>{st_}<div class="sstory">{sparas("group:"+g)}</div></section>'
    files[gname]=(g,page(g,body),''); order.append(gname)
    sub=[]
    for s in sts:
        fn=f"{s['id']}.xhtml"; obs=s['o']
        first,last=min(obs,key=dt),max(obs,key=dt)
        span=fdate(first) if dt(first)[:10]==dt(last)[:10] else f"{fdate(first)} – {fdate(last)}"
        nph=sum(len(O[o][4]) for o in obs)
        tl=[]
        for o in obs:
            h=abs(O[o][4][0]); IMGS.add(ethumb(h)); nm=subj(o)
            lab=f'<span class="tdate">{E(fdate(o))} <span class="tfig">Fig. {FIG[h]}</span></span>'+(f'<span class="tname">{E(nm)}</span>' if nm.lower()!=s['n'].lower() else '')
            tl.append(f'<a class="tl" href="#o{o}"><img src="../images/t_{h}.jpg" alt="{E(nm)}, {E(fdate(o))}"/>{lab}</a>')
        tag=f' · {E(s["tag"])}' if s.get('tag') else ''
        b=[f'''<section class="opener" epub:type="chapter" id="top">
<p class="kicker">{E(g)}</p><h1>{E(s["n"])}</h1><p class="ssci"><i>{E(s["s"])}</i>{tag}</p>
<p class="stats">{len(obs)} visit{"s" if len(obs)>1 else ""} · {span}, 2026 · {nph} photos taken, {sum(len(picks(x)) for x in obs)} shown</p>
<div class="sstory">{sparas(s["id"])}{blips(s["id"])}</div>
{grid(tl,3,'timeline') if len(obs)>1 else ''}</section>''']
        for k,o in enumerate(obs,1):
            sci,common,note=O[o][1],O[o][2],note_of(o); ph=picks(o); daytxt=f'DAY {dayn(o,obs)} · ' if len(obs)>1 else ''
            notes=''.join(f'<p>{E(x)}</p>' for x in note.strip().split('\n') if x.strip())
            imgs=fig(ph[0],'hero')
            if len(ph)>1: imgs+='<div class="pair">'+''.join(f'<div class="cell">{fig(p,"detail")}</div>' for p in ph[1:])+'</div>'
            links=f' · <a href="https://www.inaturalist.org/observations/{o}">iNaturalist</a>'
            if o in COMMONS: links+=f' · <a href="{COMMONS[o]}">Commons</a>'
            # header kept to a few lines so it shares the first screen with the lead photo; notes follow the photo
            dn=f'DAY <span class="dayn">{dayn(o,obs)}</span> · ' if len(obs)>1 else ''
            hero=fig(ph[0],'hero'); rest=''
            if len(ph)==2: rest=fig(ph[1],'hero')          # a lone second photo full width, like the lead
            elif len(ph)>2: rest=grid([fig(p,'detail') for p in ph[1:]],2,'pair')
            cont=len(obs)==1   # a single visit carries on under its opener, on the same screen
            b.append(f'''<section class="obs{" cont" if cont else ""}" id="o{o}">
<div class="vhead"><p class="meta">{dn}{E(fdate(o).upper())}, 2026 · {E(ftime(o))} · VISIT {k} OF {len(obs)}{links}</p>
<h2>{E(common)}</h2><p class="sci"><i>{E(sci)}</i>{" · research grade" if o in RG else ""}</p></div>
<div class="photos">{hero}</div>
<div class="notes">{notes}</div>
<div class="photos">{rest}</div></section>''')
        if s['id'] in LAYOUT['plates']: b.append(plate(s['id']))
        files[fn]=(s['n'],page(s['n'],'\n'.join(b)),''); order.append(fn); sub.append((fn,s['n']))
    nav_items.append((gname,g,sub))

# about
md=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','notes.md'),encoding='utf-8').read().split('## How these photos got to Wikimedia Commons')[1]
ps=[]
for p in [x.strip() for x in md.split('\n\n') if x.strip() and not x.strip().startswith('Scripts')]:
    p=E(p); p=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',p); p=re.sub(r'\[(.+?)\]\((.+?)\)',r'<a href="\2">\1</a>',p); p=re.sub(r'`(.+?)`',r'\1',p); ps.append(f'<p>{p}</p>')
files['about.xhtml']=('About the photographs',page('About the photographs','<section epub:type="afterword"><h1>About the photographs</h1>'+''.join(ps)+'</section>'),''); order.append('about.xhtml')
# index of links
ix=['<section epub:type="appendix"><h1>Index of links</h1>',
    f'<p class="ixtop"><a href="https://www.inaturalist.org/observations?user_id=ieatfrogsandbugsanddirt&amp;verifiable=any">All observations on iNaturalist</a><br/><a href="{SERIES_ROOT}">All time series on Wikimedia Commons</a><br/><a href="https://{REPO}">Project repository on GitHub</a><br/><a href="https://doi.org/{DOI}">This book (DOI)</a><br/><a href="{JOURNAL}">This book on iNaturalist (journal)</a>'+(f'<br/><a href="{E(LAYOUT["standing"]["url"])}">{E(LAYOUT["standing"]["project"])} (iNaturalist)</a>' if "standing" in LAYOUT else "")+'</p>']
for s in S:
    su=SERIESURL.get(s['n']) or next((COMMONS[o] for o in s['o'] if o in COMMONS),None)
    ix.append(f'<h3><a href="{s["id"]}.xhtml#top">{E(s["n"])}</a> <span class="ixg">{E(s["g"])}</span></h3>')
    if su: ix.append(f'<p class="ixc"><a href="{su}">Commons gallery</a></p>')
    ix.append('<table class="ix">')
    for o in s['o']:
        ix.append(f'<tr><td class="d">{E(fdate(o))}</td><td><a href="{s["id"]}.xhtml#o{o}">{E(O[o][2])}</a></td><td class="u"><a href="https://www.inaturalist.org/observations/{o}">inaturalist.org/observations/{o}</a></td></tr>')
    ix.append('</table>')
_seen={}
for _k in BLIPS:
    for _b in BLIPS[_k]:
        for _l,_u in _b['sources']: _seen.setdefault(_u,_l)
if _seen:
    ix.append('<h3>Sources for the notes in the series openers</h3><ul class="bsrcs">'+''.join(f'<li>{ital(l)}<br/><a href="{E(u)}">{E(u.replace("https://",""))}</a></li>' for u,l in _seen.items())+'</ul>')
ix.append('</section>')
files['index.xhtml']=('Index of links',page('Index of links','\n'.join(ix)),''); order.append('index.xhtml')
fl=['<section epub:type="appendix"><h1>Image sources</h1><p class="ixtop">Every photograph in this book, by figure number. All photographs by Jacob Hadjiyanis, CC BY 4.0. Each has an iNaturalist photo page and, where a full-resolution original exists, a Wikimedia Commons file page.</p><ol class="figs">']
for p,n in sorted(FIG.items(),key=lambda kv:kv[1]):
    o=FIGOBS[p]; cu=CFILE.get(str(p))
    cl=f'<a href="https://{E(cu)}">{E(cu)}</a>' if cu else '<i>not on Commons</i>'
    fl.append(f'<li value="{n}"><a href="{FIGSTORY[p]}.xhtml#o{o}"><b>{E(O[o][2])}</b></a> <i>{E(O[o][1])}</i> · {E(fdate(o))}, 2026<br/><span class="src">iNaturalist <a href="https://www.inaturalist.org/photos/{p}">inaturalist.org/photos/{p}</a><br/>Wikimedia Commons {cl}</span></li>')
fl.append('</ol></section>')
files['figures.xhtml']=('Image sources',page('Image sources','\n'.join(fl)),''); order.append('figures.xhtml')

# nav
nl=[]
for gname,g,sub in nav_items:
    nl.append(f'<li><a href="{gname}">{E(g)}</a><ol>'+''.join(f'<li><a href="{fn}">{E(n)}</a></li>' for fn,n in sub)+'</ol></li>')
nl.append('<li><a href="about.xhtml">About the photographs</a></li><li><a href="index.xhtml">Index of links</a></li><li><a href="figures.xhtml">Image sources</a></li>')
navx=f'<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{"".join(nl)}</ol></nav><nav epub:type="landmarks" hidden=""><ol><li><a epub:type="cover" href="cover.xhtml">Cover</a></li><li><a epub:type="toc" href="nav.xhtml">Contents</a></li><li><a epub:type="bodymatter" href="{nav_items[0][0]}">Start</a></li></ol></nav>'
files['nav.xhtml']=('Contents',page('Contents',navx),'nav')

css='''@font-face{font-family:"Literata";src:url(fonts/Lit-Body.ttf)}
@font-face{font-family:"Literata";font-style:italic;src:url(fonts/Lit-Ital.ttf)}
@font-face{font-family:"Literata";font-weight:bold;src:url(fonts/Lit-Bold.ttf)}
@font-face{font-family:"Literata Display";src:url(fonts/Lit-Disp.ttf)}
@font-face{font-family:"Figtree";src:url(fonts/Fig-Reg.ttf)}
@font-face{font-family:"Figtree";font-weight:bold;src:url(fonts/Fig-Semi.ttf)}
body{font-family:"Literata",Georgia,serif;line-height:1.5;margin:0 4%;}
h1,h2{font-family:"Literata Display","Literata",serif;font-weight:normal;line-height:1.15;}
a{color:#8a5f10;text-decoration:none}
.cover{margin:0;padding:0;text-align:center}.coverpage img{max-width:100%;max-height:100vh}
.colophon{margin-top:10%;font-size:.88em}.colophon .title{font-size:1.8em;margin-bottom:.1em}.colophon .subtitle{font-style:italic;font-size:1.3em;margin:0}.colophon .byline{font-family:"Figtree",sans-serif;letter-spacing:.2em;text-transform:uppercase;font-size:.8em;margin:1em 0 2.5em}
.divider{text-align:left;page-break-before:always;break-before:page}.divimg{display:block;width:62%;margin:0 auto 1em}.divider h1{font-size:2.6em;margin:.2em 0}.divider .list{font-family:"Figtree",sans-serif;font-size:.85em;color:#666}
.opener{page-break-before:always;break-before:page}.kicker,.meta{font-family:"Figtree",sans-serif;font-weight:bold;font-size:.7em;letter-spacing:.12em;color:#9c6d14;text-transform:uppercase;margin:0}
.opener h1{font-size:2.3em;margin:.15em 0 0}.ssci{font-size:1.15em;color:#5e655a;margin:.1em 0 .6em}.stats{font-family:"Figtree",sans-serif;font-size:.8em;color:#666;border-bottom:1px solid #ddd;padding-bottom:.8em}
.tl{display:block;color:inherit}.tl img{width:100%;display:block}.tdate{display:block;font-family:"Figtree",sans-serif;font-weight:bold;font-size:.65em;letter-spacing:.1em;color:#9c6d14;margin-top:.3em}.tname{display:block;font-style:italic;font-size:.72em;color:#666}
.obs{page-break-before:always;break-before:page}.obs.cont{page-break-before:auto;break-before:auto;margin-top:1.2em}.vhead{margin:0}.dayn{font-family:"Literata Display",serif;font-size:3.2em;line-height:1;letter-spacing:0;color:#1c201b;font-weight:normal;vertical-align:-.12em;margin-right:.08em}.obs h2{font-size:1.45em;margin:.05em 0 0}.sci{color:#5e655a;margin:0;font-size:.9em}.meta a{color:#9c6d14;text-decoration:underline}
.notes p{margin:0 0 .35em;font-size:.92em}.photos{margin:.5em 0 0}.hero{display:block;width:100%;height:auto;max-height:80vh;margin:0 auto;object-fit:contain}table.pair,table.timeline,table.plategrid{width:100%;border-collapse:collapse;margin:.3em 0}table.pair td,table.timeline td,table.plategrid td{vertical-align:top;padding:0 .2em .3em 0}.detail{display:block;width:100%;height:auto}
.plate{page-break-before:always;break-before:page;background:#141b16;padding:1.2em;margin:0 -4%}.plate .kicker{color:#c9963a;margin-top:.6em}.pt{display:block}.pt img{width:100%;display:block}.plate .tdate{color:#c9963a}.plate .tfig{color:#8f978b}
.links{font-family:"Figtree",sans-serif;font-size:.75em;color:#666}
table.ix{border-collapse:collapse;width:100%;font-size:.78em;margin-bottom:1em}table.ix td{padding:.15em .4em .15em 0;vertical-align:top}table.ix .d{font-family:"Figtree",sans-serif;color:#666;white-space:nowrap}table.ix .u{font-family:"Figtree",sans-serif;font-size:.9em}
h3{font-family:"Literata Display",serif;font-weight:normal;font-size:1.15em;margin:1.2em 0 .1em}.ixg{font-family:"Figtree",sans-serif;font-size:.55em;letter-spacing:.1em;text-transform:uppercase;color:#888}.ixc{font-family:"Figtree",sans-serif;font-size:.75em;margin:0 0 .3em}.ixtop{font-family:"Figtree",sans-serif;font-size:.85em}
span.fig{display:block;font-family:"Figtree",sans-serif;font-size:.55em;color:#999;margin:.1em 0 .25em;line-height:1.2}.photos>span.fig{text-align:center}.tfig{font-weight:normal;color:#888;letter-spacing:0}
ol.figs{font-size:.8em;padding-left:2.2em}ol.figs li{margin-bottom:.7em}ol.figs .src{font-family:"Figtree",sans-serif;font-size:.85em;color:#666;word-break:break-all}
.blip{font-size:.8em;color:#5e655a;margin:.6em 0}.bsrc{font-family:"Figtree",sans-serif;font-size:.85em}ul.bsrcs{font-size:.8em;padding-left:1.2em}ul.bsrcs li{margin-bottom:.5em;word-break:break-all}
nav#toc ol{list-style:none;padding-left:0}nav#toc ol ol{padding-left:1.2em;font-size:.92em}
'''
FONTS=['Lit-Body','Lit-Ital','Lit-Bold','Lit-Disp','Fig-Reg','Fig-Semi']
uid='urn:uuid:'+str(uuid.uuid5(uuid.NAMESPACE_URL,'fall-flush-saint-johns-arboretum'))
mod=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
man=[f'<item id="css" href="styles.css" media-type="text/css"/>']
for f in FONTS: man.append(f'<item id="f_{f}" href="fonts/{f}.ttf" media-type="font/ttf"/>')
for i in sorted(IMGS):
    iid='img_'+re.sub(r'\W','_',i); prop=' properties="cover-image"' if i=='cover.jpg' else ''
    man.append(f'<item id="{iid}" href="images/{i}" media-type="image/jpeg"{prop}/>')
def xid(fn): return 'x_'+re.sub(r'\W','_',fn)
for fn in order:
    props=files[fn][2]; pa=(' properties="%s"' % props) if props else ''
    man.append('<item id="%s" href="text/%s" media-type="application/xhtml+xml"%s/>' % (xid(fn),fn,pa))
spine=''.join('<itemref idref="%s"/>' % xid(fn) for fn in order)
opf=f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{uid}</dc:identifier>
<dc:title>{E(TITLE)}</dc:title>
<dc:creator>Jacob Hadjiyanis</dc:creator>
<dc:contributor>Claude (Anthropic), assistant</dc:contributor>
<dc:language>en</dc:language>
<dc:rights>CC BY 4.0. Photographs and text by Jacob Hadjiyanis.</dc:rights>
<dc:subject>Mycology</dc:subject><dc:subject>Fungi of Minnesota</dc:subject>
<meta property="dcterms:modified">{mod}</meta>
<meta name="cover" content="img_cover_jpg"/>
</metadata>
<manifest>{"".join(man)}</manifest>
<spine>{spine}</spine>
</package>'''
# nav href fix: nav lives in text/ alongside others, links are relative — fine.
out=sys.argv[2] if len(sys.argv)>2 else f'{BK}/book.epub'
with zipfile.ZipFile(out,'w') as z:
    z.writestr(zipfile.ZipInfo('mimetype'),'application/epub+zip',compress_type=zipfile.ZIP_STORED)
    z.writestr('META-INF/container.xml','<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',compress_type=zipfile.ZIP_DEFLATED)
    z.writestr('OEBPS/content.opf',opf,compress_type=zipfile.ZIP_DEFLATED)
    z.writestr('OEBPS/styles.css',css,compress_type=zipfile.ZIP_DEFLATED)
    for f in FONTS: z.write(f'{_HERE}/fonts/{f}.ttf',f'OEBPS/fonts/{f}.ttf',compress_type=zipfile.ZIP_DEFLATED)
    for i in sorted(IMGS): z.write(f'{EI}/{i}',f'OEBPS/images/{i}',compress_type=zipfile.ZIP_STORED)
    for fn in order: z.writestr(f'OEBPS/text/{fn}',files[fn][1],compress_type=zipfile.ZIP_DEFLATED)
print('images',len(IMGS),'files',len(order),os.path.getsize(out)//1_000_000,'MB')

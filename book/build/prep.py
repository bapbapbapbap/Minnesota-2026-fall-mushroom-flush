import re,os,glob,csv,json,sys,time
from PIL import Image, ImageOps
from concurrent.futures import ProcessPoolExecutor
P=os.environ.get('PORTFOLIO',os.path.expanduser('~/mnt/timeseries porfolio')); OUT=os.path.join(os.environ.get('BOOK_WORK',os.path.dirname(os.path.abspath(__file__))),'img')
h=open(f'{P}/index.html',encoding='utf-8').read()
body=h.split('const O =')[1].split('const S =')[0]
O={}
for m in re.finditer(r'(\d+):\[(.*?)\]\],?\n',body):
    O[int(m.group(1))]=json.loads('['+m.group(2)+']]')
HUMAN={405789023,410012355,406200623}
cu={f.split('_')[0]:f'{P}/commons-upload/{f}' for f in os.listdir(f'{P}/commons-upload') if f.endswith('.jpg')}
po={}
for p in glob.glob(f'{P}/phone-originals/**/*.jpg',recursive=True):
    m=re.match(r'\d+_(\d{9})__',os.path.basename(p)); 
    if m: po[m.group(1)]=p
sl={}
for r in csv.DictReader(open(f'{P}/slender fullres/slender-matches.csv',encoding='utf-8-sig')):
    if r['Status']=='match' and r['PhoneOriginal']: sl[r['iNatPhoto'].split('/')[-1]]=f"{P}/"+r['PhoneOriginal'].replace('\\','/')
inat={}
for p in glob.glob(f'{P}/inat-2048/**/*.jpg',recursive=True):
    if '_covers' in p: continue
    m=re.search(r'_(\d{9})\.jpg$',p)
    if m: inat[m.group(1)]=p
jobs=[];src={}
for oid,o in O.items():
    for pid in o[4]:
        k=str(abs(pid))
        if oid in HUMAN: s=('inat',inat[k])
        elif k in cu: s=('commons',cu[k])
        elif k in po: s=('phone',po[k])
        elif k in sl and os.path.exists(sl[k]): s=('slender',sl[k])
        else: s=('inat',inat[k])
        src[k]=s; jobs.append((k,s[1]))
os.makedirs(OUT,exist_ok=True); json.dump({'O':{str(k):v for k,v in O.items()},'src':src},open(os.path.join(os.path.dirname(OUT),'data.json'),'w'))
from collections import Counter; print(Counter(v[0] for v in src.values()), len(src))
def do(a):
    k,p=a; out=f'{OUT}/{k}.jpg'
    if os.path.exists(out): return None
    im=Image.open(p); icc=im.info.get('icc_profile'); im=ImageOps.exif_transpose(im).convert('RGB')
    w,hh=im.size; s=min(1,3000/max(w,hh))
    if s<1: im=im.resize((round(w*s),round(hh*s)),Image.LANCZOS)
    im.save(out,quality=92,icc_profile=icc,optimize=True); return (k,im.size)
if 'go' in sys.argv:
    t=time.time(); n=0
    todo=[j for j in jobs if not os.path.exists(f'{OUT}/{j[0]}.jpg')]
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(do,todo[:int(sys.argv[2])]): n+=1
    print('done',n,'left',len(todo)-n, round(time.time()-t),'s')

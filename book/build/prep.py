"""Gathers the book's photos into BOOK_WORK/img/ for build.py and epub.py.
Every photo in ../photo-picks.csv is copied (upright, at most 3000 px on its long side) to img/<id>.jpg;
the full-bleed photos in layout.json also get a full-resolution copy, img/full_<id>.jpg.
Sources, in order of preference: this repository's photos/ (the Commons files), then PORTFOLIO's
commons-upload/, phone-originals/, slender fullres/ and inat-2048/ (iNaturalist's 2048 px copies).
  python3 prep.py"""
import csv, os, re, json, glob
from PIL import Image, ImageOps
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(f'{HERE}/../..')
BK = os.environ.get('BOOK_WORK', HERE)
P = os.environ.get('PORTFOLIO', os.path.expanduser('~/mnt/timeseries porfolio'))
OUT = f'{BK}/img'; os.makedirs(OUT, exist_ok=True)

def index(folder):
    found = {}
    for p in glob.glob(f'{folder}/**/*.jpg', recursive=True):
        m = re.match(r'(?:\d+_)?(\d{9})(?:_|\.jpg)', os.path.basename(p))
        if m: found.setdefault(m.group(1), p)
    return found
SOURCES = [index(f'{REPO}/photos')] + [index(f'{P}/{d}') for d in ('commons-upload', 'phone-originals', 'slender fullres', 'inat-2048')]
def source(pid):
    for s in SOURCES:
        if pid in s: return s[pid]
    raise SystemExit(f'no source file for photo {pid}')

need = [p for r in csv.DictReader(open(f'{HERE}/../photo-picks.csv')) for p in r['photos_in_book'].split()]
full = {str(p) for p in json.load(open(f'{HERE}/layout.json'))['full_bleed']}

def do(pid):
    jobs = [(f'{OUT}/{pid}.jpg', 3000)] + ([(f'{OUT}/full_{pid}.jpg', None)] if pid in full else [])
    for out, cap in jobs:
        if os.path.exists(out): continue
        im = Image.open(source(pid)); icc = im.info.get('icc_profile')
        im = ImageOps.exif_transpose(im).convert('RGB')
        if cap and max(im.size) > cap:
            s = cap / max(im.size); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        im.save(out, quality=92 if cap else 94, icc_profile=icc)
    return pid

if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: done = list(ex.map(do, need))
    print('photos', len(done), 'full-bleed', len(full))

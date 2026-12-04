# Fall Flush at Saint John's Arboretum (2026)

Mushrooms photographed over and over through their lives — visit after visit, same individual — at Saint John's Arboretum,
Collegeville, Minnesota, during the fall 2026 flush. By Jacob Hadjiyanis
(iNaturalist: [ieatfrogsandbugsanddirt](https://www.inaturalist.org/people/ieatfrogsandbugsanddirt),
Wikimedia Commons: [Manly unicorn 496](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496)).
All on a Samsung Galaxy S24 Ultra. Free to use under CC BY 4.0.

This repository is the project's home: the book, the photos, and everything used to make them.

## The book

**[Download the print PDF and screen PDF (book v5)](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v5)**

*Fall Flush at Saint John's Arboretum (2026)*, by Jacob Hadjiyanis, assisted by Claude. Not for sale; free to download,
print and share. DOI: [10.5281/zenodo.24735471](https://doi.org/10.5281/zenodo.24735471), which always resolves to the newest version
(archived on [Zenodo](https://doi.org/10.5281/zenodo.24735471)).

- 174 photos across 46 visits, one visit to a page (a single-visit series shares its page with its opener), each led by its first photo with the days since its series began set large. Each page's photos are arranged to fill it.
- Every series opens with its visits drawn to scale on a day axis; every visit page carries the same axis with that visit marked.
- Nine photos are printed full-bleed, and five series close with a time-lapse plate (`book/build/layout.json`).
- The cover shows every subject followed across more than one visit, in an even grid in book order.
- Every photo has a figure number. The Image sources list at the back gives each figure's iNaturalist photo and
  Wikimedia Commons file, grouped by series and visit.
- Print PDF: 8.5×11 in, 94 pages, with bleed (8.625×11.25 in), fonts embedded, ready for a print shop or print-on-demand.
- Screen PDF: the same 94 pages trimmed to 8.5×11 in, without bleed, for reading on a screen or printing at home.
- Visits whose identification is research grade on iNaturalist are marked as such, with the date checked in the colophon (`book/build/grades.json`; refresh with `python grades.py`).
- Four short cited notes in the series openers (`book/build/blips.json`).
- A five-page microscopy section after the slender pholiota: the spore print, the launch, the fall, the spores at 100×, and the Minnesota record (`book/build/micro.json`).
- No EPUB from v5 on. The [book v4](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v4) release has one.
- Earlier versions: [book v4](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v4) (98 pages; the first under this title), [book v3](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v3) and [book v2](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v2) (several visits to a page, under the earlier title *Map of Saint John's Arboretum Mycology Timeseries, Fall 2026*); first edition (76 pages, up to three photos per visit): [book v1](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v1).

> This book records what grew and how it changed; it is not a guide to identification or edibility. Many wild mushrooms
> are toxic, some fatally, and dangerous species can closely resemble edible ones. Nothing here should be used to decide
> whether a mushroom is safe to eat.

## What's in this repository

| Where | What |
|---|---|
| [Releases](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases) | The book: print PDF and screen PDF |
| [`index.html`](index.html) | Browsable map / portfolio of every series. Download it and open it in a browser; photos load from iNaturalist. |
| [`notes.md`](notes.md) | The series list with every iNaturalist observation, and how the photos got to Wikimedia Commons |
| [`photos/`](photos/) | 224 full-resolution JPEGs — the same files as on [Wikimedia Commons](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series), camera data and exact GPS kept |
| [`photos.csv`](photos.csv) | Each photo file → its Commons page, iNaturalist photo and observation |
| [`book/`](book/) | Book sources and build scripts; [`book/photo-picks.csv`](book/photo-picks.csv) lists every visit's photos and page as built |
| [`scripts/`](scripts/) | The PowerShell pipeline that took the photos from iNaturalist and the phone to Commons |
| [`microscopy/pholiota-spumosa/`](microscopy/pholiota-spumosa/) | Spore measurements of the slender pholiota: the paper ([doi:10.5281/zenodo.24811124](https://doi.org/10.5281/zenodo.24811124)), per-spore data, micrographs and code |

## Where the photos live

- **iNaturalist** — the observations, identifications and time series: [all observations by ieatfrogsandbugsanddirt](https://www.inaturalist.org/observations?user_id=ieatfrogsandbugsanddirt&verifiable=any). iNaturalist keeps 2048 px copies.
- **[Fungus and Lichen of the Abbey Arboretum](https://www.inaturalist.org/projects/fungus-and-lichen-of-the-abbey-arboretum)** — the iNaturalist project for every fungus and lichen logged in the arboretum, these observations included.
- **Wikimedia Commons** — full resolution, one gallery page per series: [Fall 2026 time series](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series).
- **Here** — a mirror of the Commons files in [`photos/`](photos/).

Each Commons page links back to its iNaturalist observation, and each iNaturalist observation links to its Commons series
(a "Wikimedia Commons" observation field).

## Rebuilding it

### Scripts (iNaturalist → Commons)

Windows PowerShell, no installs, run locally. Put them in your working folder (they look for `inat-2048\`,
`commons-upload\` etc. next to themselves) and run with
`powershell -ExecutionPolicy Bypass -File <script>.ps1`. Each one explains itself at the top.

| Order | Script | What it does |
|---|---|---|
| 1 | `pull-timeseries.ps1` | Downloads the iNaturalist copies of every photo in the series |
| 2 | `match-phone.ps1` | Optional: lists which phone files were taken during each observation (by time) |
| 3 | `verify-originals.ps1` | Finds the exact full-resolution original for each iNat photo by comparing the images |
| 4 | `scrub-for-commons.ps1` | Lossless copies: keeps camera, date, GPS; removes device ID and Samsung extras |
| 5 | `tag-for-commons.ps1` | Titles, descriptions, categories (checked against Commons), Wikipedia picker |
| 6 | `upload-to-commons.ps1` | Sanity check (`-DryRun`), upload with a bot password, series gallery pages |
| 7 | `link-inat-to-commons.ps1` | Adds a Wikimedia Commons URL observation field (series gallery) to each iNaturalist observation; `-DryRun` first |

Your originals are only ever read. Passwords and keys are typed at run time and never saved.

### Book

[`book/build/`](book/build/) builds the print and screen PDFs with Python 3 (Pillow, ReportLab) and poppler's
`pdftoppm`. Set `PORTFOLIO` to the working folder used by the scripts above (it needs `index.html`, `notes.md`,
`commons-upload/`, and `phone-originals/` and `inat-2048/` for the photos not on Commons) and `BOOK_WORK` to an empty
work folder, then run:

```
python3 prep.py                          # gathers the photos into BOOK_WORK/img/
python3 build.py print.pdf print         # 8.5x11 with bleed
python3 build.py screen.pdf screen       # 8.5x11, no bleed
```

[`book/photo-picks.csv`](book/photo-picks.csv) sets which photos each visit shows, and
[`book/build/layout.json`](book/build/layout.json) which photos go full-bleed and which series close with a time-lapse plate.
[`book/build/stories.json`](book/build/stories.json) holds the introduction, section and series text.
`picks.json` is the photo choice the v1–v3 builds started from.
Fonts: Literata and Figtree, SIL Open Font License 1.1 (license texts in `book/build/fonts/`).

## License

- **The book, photos and text** (the PDFs, `photos/`, `notes.md`, `index.html`, the CSVs, and the photos on
  iNaturalist and Wikimedia Commons): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Credit: **Jacob Hadjiyanis** (the book: Jacob Hadjiyanis, assisted by Claude).
- **Code** (`scripts/`, `book/build/`): MIT, see [`LICENSE`](LICENSE).
- **Fonts** (`book/build/fonts/`): SIL Open Font License 1.1.

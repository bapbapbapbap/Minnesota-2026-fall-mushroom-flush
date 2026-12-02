# Fall Flush at Saint John's Arboretum (2026)

Mushrooms photographed over and over through their lives — visit after visit, same individual — at Saint John's Arboretum,
Collegeville, Minnesota, during the fall 2026 flush. By Jacob Hadjiyanis
(iNaturalist: [ieatfrogsandbugsanddirt](https://www.inaturalist.org/people/ieatfrogsandbugsanddirt),
Wikimedia Commons: [Manly unicorn 496](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496)).
All on a Samsung Galaxy S24 Ultra. Free to use under CC BY 4.0.

This repository is the project's home: the book, the photos, and everything used to make them.

> This book records what grew and how it changed; it is not a guide to identification or edibility. Many wild mushrooms
> are toxic, some fatally, and dangerous species can closely resemble edible ones. Nothing here should be used to decide
> whether a mushroom is safe to eat.

## The book

**[Download the print PDF, screen PDF and EPUB (book v3)](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v3)**

*Fall Flush at Saint John's Arboretum (2026)*, by Jacob Hadjiyanis, assisted by Claude. Not for sale; free to download,
print and share. DOI: [10.5281/zenodo.24735472](https://doi.org/10.5281/zenodo.24735472) (archived on
[Zenodo](https://zenodo.org/records/24735472)). The v3 files were built under the book's earlier title,
*Map of Saint John's Arboretum Mycology Timeseries, Fall 2026*, which still appears on their cover and colophon.

- 174 photos across 46 visits, laid out several visits to a page. Each visit is dated and counted in days from the first
  visit of its series; each series opens with an introduction.
- Every photo has a figure number. The Image sources list at the back gives each figure's iNaturalist photo and
  Wikimedia Commons file.
- Print PDF: 8.5×11 in, 54 pages, with bleed (8.625×11.25 in), ready for a print shop or print-on-demand.
- Screen PDF: the same 54 pages trimmed to 8.5×11 in, without bleed, for reading on a screen or printing at home.
- Visits whose identification is research grade on iNaturalist are marked as such, with the date checked in the colophon (`book/build/grades.json`; refresh with `python grades.py`).
- Four short cited notes in the series openers; their sources are listed in the Index of links (`book/build/blips.json`).
- Earlier versions: [book v2](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v2) (same layout, without the marks and notes); first edition (76 pages, up to three photos per visit): [book v1](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases/tag/book-v1).

## What's in this repository

| Where | What |
|---|---|
| [Releases](https://github.com/bapbapbapbap/fall-flush-saint-johns-arboretum/releases) | The book: print PDF and EPUB |
| [`index.html`](index.html) | Browsable map / portfolio of every series. Download it and open it in a browser; photos load from iNaturalist. |
| [`notes.md`](notes.md) | The series list with every iNaturalist observation, and how the photos got to Wikimedia Commons |
| [`photos/`](photos/) | 194 full-resolution JPEGs — the same files as on [Wikimedia Commons](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series), camera data and exact GPS kept |
| [`photos.csv`](photos.csv) | Each photo file → its Commons page, iNaturalist photo and observation |
| [`book/`](book/) | Book sources and build scripts; [`book/photo-picks.csv`](book/photo-picks.csv) lists every visit's photos and page as built |
| [`scripts/`](scripts/) | The PowerShell pipeline that took the photos from iNaturalist and the phone to Commons |

## Where the photos live

- **iNaturalist** — the observations, identifications and time series: [all observations by ieatfrogsandbugsanddirt](https://www.inaturalist.org/observations?user_id=ieatfrogsandbugsanddirt&verifiable=any). iNaturalist keeps 2048 px copies.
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

[`book/build/`](book/build/) builds both formats with Python 3 (Pillow, ReportLab, fontTools). Set `PORTFOLIO` to the
working folder used by the scripts above (it needs `index.html`, `notes.md`, `commons-upload/`, `phone-originals/`,
`inat-2048/`) and `BOOK_WORK` to an empty work folder holding `S.js` and `fonts/`, then run `prep.py go 300`,
`build.py` (print PDF) and `epub.py` (EPUB). [`book/build/picks.json`](book/build/picks.json) sets which photos each visit
shows (indices into the observation's photos on iNaturalist; pages that would end half empty get more photos automatically),
and [`book/build/stories.json`](book/build/stories.json) holds the introduction, section and series text.
Fonts: Literata and Figtree, SIL Open Font License 1.1 (license texts in `book/build/fonts/`).

## License

- **The book, photos and text** (print PDF, EPUB, `photos/`, `notes.md`, `index.html`, the CSVs, and the photos on
  iNaturalist and Wikimedia Commons): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Credit: **Jacob Hadjiyanis** (the book: Jacob Hadjiyanis, assisted by Claude).
- **Code** (`scripts/`, `book/build/`): MIT, see [`LICENSE`](LICENSE).
- **Fonts** (`book/build/fonts/`): SIL Open Font License 1.1.

# Minnesota 2026 fall mushroom flush

Fungus time series from fall 2026, mostly at Saint John's, Collegeville, Minnesota, by Jacob Hadjiyanis
(iNaturalist: [ieatfrogsandbugsanddirt](https://www.inaturalist.org/people/ieatfrogsandbugsanddirt),
Wikimedia Commons: [Manly unicorn 496](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496)).

- **Book (print PDF + EPUB):** *Map of Saint John's Arboretum Mycology Timeseries, Fall 2026*, by Jacob Hadjiyanis, assisted by Claude.
  Download from the [book release](https://github.com/bapbapbapbap/Minnesota-2026-fall-mushroom-flush/releases/tag/book-v2): the 8.5×11 print PDF (54 pages, KDP bleed size, 8.625×11.25 in) and the EPUB.
  174 photos across 46 visits, laid out several visits to a page; each visit is dated and counted in days from the first visit
  of its series, and each series opens with an introduction. Every photo has a figure number, and the Image sources list at the back
  gives each figure's iNaturalist photo and Wikimedia Commons file. Sources and build scripts: [`book/`](book/).
  The first edition (76 pages, up to three photos per visit) is still at [book-v1](https://github.com/bapbapbapbap/Minnesota-2026-fall-mushroom-flush/releases/tag/book-v1).
- **Map / portfolio:** [`index.html`](index.html). Photos load from iNaturalist.
- **The series and how they got to Commons:** [`notes.md`](notes.md)
- **Full-resolution photos:** [Fall 2026 time series on Wikimedia Commons](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series)
- **Same full-resolution files, mirrored here:** [`photos/`](photos/) (194 JPEGs, Samsung Galaxy S24 Ultra, GPS kept).
  [`photos.csv`](photos.csv) maps each file to its Commons page, iNaturalist photo and observation.

## Scripts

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

## Book build

[`book/build/`](book/build/) builds both editions with Python 3 (Pillow, ReportLab, fontTools). Set `PORTFOLIO` to the
working folder used by the scripts above (it needs `index.html`, `notes.md`, `commons-upload/`, `phone-originals/`,
`inat-2048/`) and `BOOK_WORK` to an empty work folder holding `S.js` and `fonts/`, then run `prep.py go 300`,
`build.py` (print PDF) and `epub.py` (EPUB). [`book/build/picks.json`](book/build/picks.json) sets which photos each visit
shows (indices into the observation's photos on iNaturalist; pages that would end half empty get more photos automatically),
and [`book/build/stories.json`](book/build/stories.json) holds the introduction, section and series text.
[`book/photo-picks.csv`](book/photo-picks.csv) lists the photos and page of every visit as built.
Fonts: Literata and Figtree, SIL Open Font License 1.1 (license texts in `book/build/fonts/`).

## License

- **Code** (`scripts/`): MIT, see [`LICENSE`](LICENSE).
- **Code** (`book/build/`): MIT, same [`LICENSE`](LICENSE).
- **The book** (print PDF, EPUB, `book/photo-picks.csv`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Jacob Hadjiyanis, assisted by Claude.
- **Text and photos** (`notes.md`, `index.html`, and the photos on iNaturalist and Wikimedia Commons):
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Jacob Hadjiyanis.

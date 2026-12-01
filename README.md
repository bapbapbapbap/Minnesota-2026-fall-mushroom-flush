# Minnesota 2026 fall mushroom flush

Fungus time series from fall 2026, mostly at Saint John's, Collegeville, Minnesota, by Jacob Hadjiyanis
(iNaturalist: [ieatfrogsandbugsanddirt](https://www.inaturalist.org/people/ieatfrogsandbugsanddirt),
Wikimedia Commons: [Manly unicorn 496](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496)).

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

Your originals are only ever read. Passwords and keys are typed at run time and never saved.

## License

- **Code** (`scripts/`): MIT, see [`LICENSE`](LICENSE).
- **Text and photos** (`notes.md`, `index.html`, and the photos on iNaturalist and Wikimedia Commons):
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Jacob Hadjiyanis.

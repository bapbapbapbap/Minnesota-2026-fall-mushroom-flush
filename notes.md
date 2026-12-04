# Fall Flush at Saint John's Arboretum (2026)

*by Jacob Hadjiyanis*

---

## Golden Trio

### Shaggy Scalycap (*Pholiota squarrosa*)

- <https://www.inaturalist.org/observations/407926539>

### Slender Pholiota (*Pholiota spumosa*)

- <https://www.inaturalist.org/observations/412858244>

### Golden Pholiota (*Pholiota aurivella*)

- <https://www.inaturalist.org/observations/404568078>
- And when I used the field knowledge to identify a cool-looking specimen of golden pholiota: <https://www.inaturalist.org/observations/405318852>

---

## Tooth Trio

### Coral Tooth Fungus (*Hericium coralloides*)

- <https://www.inaturalist.org/observations/404863900>

### Bear's Head Tooth (*Hericium americanum*)

- <https://www.inaturalist.org/observations/404864120>

### Northern Tooth (*Climacodon septentrionalis*)

- <https://www.inaturalist.org/observations/407834792>
- Same tree as northern tooth — I wrote a letter to myself unknowingly: <https://www.inaturalist.org/observations/407931877>

---

## Funny Trio

### Purple-Veiled Slippery Jack (*Suillus luteus*)

- <https://www.inaturalist.org/observations/406442311>
- Scots Pine (*Pinus sylvestris*): <https://www.inaturalist.org/observations/406451182>

### Pear-Shaped Puffball (*Apioperdon pyriforme*) — boot interaction

- <https://www.inaturalist.org/observations/408967118>

### Genus *Phallus*

- <https://www.inaturalist.org/observations/403997319>

### Ravenel's Stinkhorn (*Phallus ravenelii*)

- <https://www.inaturalist.org/observations/407919587>

---

## Human (*Homo sapiens*)

- <https://www.inaturalist.org/observations/406200623>
- <https://www.inaturalist.org/observations/410012355>

---

[All observations by ieatfrogsandbugsanddirt](https://www.inaturalist.org/observations?page=1&user_id=ieatfrogsandbugsanddirt&verifiable=any)

---

## How these photos got to Wikimedia Commons

Every photo above is also published on [Wikimedia Commons](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series) at full resolution under CC BY 4.0, as User:Manly unicorn 496. This is how, and what was checked along the way.

**1. Finding the full-resolution originals.** iNaturalist only keeps 2048 px copies and strips their metadata, so nothing inside an iNat image points back to the phone file. Each iNat copy was matched to its phone original by comparing the pictures themselves (pixels and fine detail, at 1024 px, all four rotations), not by time stamps. A match only counted if it was in the normal range for true matches and the runner-up scored at least 1.5x worse. In testing on these photos, against slightly defocused copies and sibling frames of the same mushroom, it never picked a wrong file. Result: 234 of the 235 iNat photos matched an exact original. This first pass found 205; a second pass (1 Dec) matched the rest by image features, which also finds originals of iNat copies that were cropped (3) or colour-edited (26) before upload, and their Commons pages say which. Twelve pictures are posted to two observations and share one file: 222 files. With the two micrographs of the slender pholiota's spores (3 Dec), that is 224 files, the 224 on Commons and in `photos/`. The one photo without a match (the Human entry) was left out rather than guessed.

**2. Scrubbing the copies.** Each upload is a byte-for-byte copy of the photo data (no re-compression; verified pixel-identical). Kept: camera (Samsung Galaxy S24 Ultra), date and time, exposure settings, exact GPS, orientation, color profile. Removed: the phone's unique image ID (it turned out to be the same on every photo, so it identifies the phone), Samsung's private metadata, XMP, and the hidden extras Samsung appends after the photo (HDR gain-map image and trailer).

**3. Names and categories.** Every scientific name comes from the iNaturalist export, never guessed. Research-grade or cultivated observations get a species category. Needs-ID observations get the genus only, and say so. Time-series rule: when one observation of an individual is research grade, the other observations of the same individual (same species, within 30 m) get the species too, and their pages say which research-grade observation certifies them and that the identification of the individual is the photographer's. Every category was checked against Commons, following renamed categories and falling back (species to genus, township to county) where a name doesn't exist.

**4. Pages.** Each Commons page links its iNaturalist observation and photo in the Source field, gives the date that photo was taken, the place and exact coordinates, and links its time-series gallery. The two micrographs give the arboretum as the specimen's location (`{{Object location}}`), since they were taken at the microscope, where the phone had no GPS fix. One gallery page per series, in the order taken, under [User:Manly unicorn 496/Fall 2026 time series](https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series).

**5. Wikipedia.** Only photos from research-grade observations are candidates for Wikipedia articles, placed by hand, one per article. A reader who clicks the image lands on its Commons page and from there reaches the iNaturalist observation and the whole series.

Scripts (in [`scripts/`](scripts/), run in order): `verify-originals.ps1` (matching), `scrub-for-commons.ps1`, `tag-for-commons.ps1`, `upload-to-commons.ps1`, then `link-inat-to-commons.ps1` to link each iNaturalist observation back to its Commons series.

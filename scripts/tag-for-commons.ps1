# tag-for-commons.ps1  (v2)
# Writes the Commons title, description, license and categories for every cleaned copy in commons-upload\,
# checks every category against Wikimedia Commons, and builds a picker for adding photos to Wikipedia.
#
# Reads:  commons-upload\manifest.csv (from scrub-for-commons.ps1) and your iNat export
#         (any observations-*.csv under commons-upload\inat export\).
# Writes: commons-upload\upload-batch.csv     one row per file: File, Title, Categories, Wikitext
#         commons-upload\upload-preview.txt   every page as it will appear
#         commons-upload\category-report.txt  what each category resolved to, and anything it couldn't
#         commons-upload\wikipedia-picks.html research-grade species only: your photos, the article, paste-ready line
#         commons-upload\api-cache.json       saved lookups (delete it to re-check)
# Internet: only READS from commons.wikimedia.org and en.wikipedia.org. It never edits anything anywhere.
#
# Rules:
#   - Names from your iNat export, never guessed.
#   - Species category if the observation is research grade, cultivated, OR it is the same individual as a
#     research-grade observation (same species, within 30 m, per your time-series rule). Otherwise genus only.
#     Pages upgraded by the chain rule say which research-grade observation certifies them.
#   - Every category is checked on Commons: renamed ones are followed, missing ones fall back
#     (species -> genus; place -> county) and are listed in category-report.txt.
#   - Wikipedia picks: ONLY photos from research-grade observations at species level.
#
# Run: powershell -ExecutionPolicy Bypass -File "<this folder>\tag-for-commons.ps1"

param(
    [string]$User = 'Manly unicorn 496',
    [string]$Author = 'Jacob Hadjiyanis',   # the name CC BY attribution must use
    [string]$INatUser = 'ieatfrogsandbugsanddirt',
    [string]$License = 'cc-by-4.0',
    [string]$UserCategory = 'Photographs by Manly unicorn 496',
    [int]$ChainMeters = 30,
    [string]$SeriesRoot = '',
    [switch]$Offline
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Up = Join-Path $Root 'commons-upload'
$Manifest = Join-Path $Up 'manifest.csv'
$CacheFile = Join-Path $Up 'api-cache.json'
function Stop-WithMessage([string]$msg) { Write-Host "`n$msg" -ForegroundColor Yellow; Read-Host 'Press Enter to close'; exit 1 }
if (-not (Test-Path -LiteralPath $Manifest)) { Stop-WithMessage "Can't find $Manifest - run scrub-for-commons.ps1 first." }
$exportFile = Get-ChildItem -LiteralPath (Join-Path $Up 'inat export') -Recurse -File -Filter 'observations-*.csv' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $exportFile) { Stop-WithMessage "Can't find your iNat export (observations-*.csv) under commons-upload\inat export." }

$inv = [Globalization.CultureInfo]::InvariantCulture
if (-not $SeriesRoot) { $SeriesRoot = "User:$User/Fall 2026 time series" }
# Your series = how you organized inat-2048\ (e.g. '3 Funny trio\Ravenel's stinkhorn\<observation>').
$seriesOf = @{}
foreach ($d in Get-ChildItem -LiteralPath (Join-Path $Root 'inat-2048') -Recurse -Directory -ErrorAction SilentlyContinue) {
    if ($d.Name -notmatch '\(obs (\d+)\)$') { continue }
    $id = $Matches[1]; $par = $d.Parent
    if ($par.Name -match '^\d+\s+(.+)$') { $seriesOf[$id] = @{ Series = $Matches[1]; Group = $Matches[1] } }
    else { $g = $par.Parent.Name -replace '^\d+\s+', ''; $seriesOf[$id] = @{ Series = $par.Name; Group = $g } }
}
$obs = @{}
foreach ($r in (Import-Csv -LiteralPath $exportFile.FullName)) { $obs[$r.id] = $r }
Write-Host "iNat export: $($obs.Count) observations."

# ---------------------------------------------------------------- web lookups (read-only, cached)
$cache = @{}
if (Test-Path -LiteralPath $CacheFile) {
    $raw = Get-Content -LiteralPath $CacheFile -Raw | ConvertFrom-Json
    foreach ($p in $raw.PSObject.Properties) { $cache[$p.Name] = $p.Value }
}
$script:online = -not $Offline
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
function Get-Api([string]$url) {
    if ($cache.ContainsKey($url)) { return ($cache[$url] | ConvertFrom-Json) }
    if (-not $script:online) { return $null }
    try {
        $resp = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 30 -Headers @{ 'User-Agent' = "CommonsTagger/2.0 (https://commons.wikimedia.org/wiki/User:$($User -replace ' ', '_'))" }
        $cache[$url] = [string]$resp.Content
        Start-Sleep -Milliseconds 200
        return ($cache[$url] | ConvertFrom-Json)
    } catch {
        Write-Host "  Can't reach Wikimedia ($($_.Exception.Message)). Continuing without checks." -ForegroundColor Yellow
        $script:online = $false
        return $null
    }
}
$catMemo = @{}
# Returns the name Commons actually uses, '' if it doesn't exist, $null if it couldn't be checked.
function Resolve-OneCategory([string]$name) {
    if ($catMemo.ContainsKey($name)) { return $catMemo[$name] }
    $url = 'https://commons.wikimedia.org/w/api.php?action=query&format=json&formatversion=2&redirects=1&prop=revisions&rvprop=content&rvslots=main&titles=' + [uri]::EscapeDataString("Category:$name")
    $j = Get-Api $url
    if ($null -eq $j) { return $null }
    $page = @($j.query.pages)[0]
    $res = ''
    if ($page -and -not $page.missing) {
        $res = ($page.title -replace '^Category:', '')
        $text = ''
        try { $text = [string]$page.revisions[0].slots.main.content } catch { }
        if ($text -match '\{\{\s*[Cc]ategory[ _]redirect\s*\|\s*(?:[Cc]ategory:)?\s*([^|}\r\n]+)') { $res = $Matches[1].Trim() }
    }
    $catMemo[$name] = $res
    return $res
}
$report = New-Object System.Collections.ArrayList
$resolvedMemo = @{}
# Try candidates in order; return the first that exists on Commons. Unchecked -> first candidate as-is.
function Resolve-Category([string[]]$candidates, [string]$why) {
    $key = ($candidates -join '|')
    if ($resolvedMemo.ContainsKey($key)) { return $resolvedMemo[$key] }
    $out = $null; $note = ''
    foreach ($c in $candidates) {
        $r = Resolve-OneCategory $c
        if ($null -eq $r) { $out = $candidates[0]; $note = 'NOT CHECKED (offline)'; break }
        if ($r) { $out = $r; $note = $(if ($r -ne $c) { "via '$c'" } elseif ($c -ne $candidates[0]) { "fallback for '$($candidates[0])'" } else { 'ok' }); break }
    }
    if ($null -eq $out) { $note = 'none exist - dropped' }
    [void]$report.Add(('{0,-45} -> {1,-45} {2}   [{3}]' -f $candidates[0], $(if ($out) { $out } else { '(none)' }), $note, $why))
    $resolvedMemo[$key] = $out
    return $out
}

# ---------------------------------------------------------------- your time-series rule: same species, within 30 m = same individual
function Get-Dist($a, $b) {
    $la1 = [double]::Parse($a.latitude, $inv); $lo1 = [double]::Parse($a.longitude, $inv)
    $la2 = [double]::Parse($b.latitude, $inv); $lo2 = [double]::Parse($b.longitude, $inv)
    $dy = ($la1 - $la2) * 111000; $dx = ($lo1 - $lo2) * 111000 * [math]::Cos($la1 * [math]::PI / 180)
    return [math]::Sqrt($dx * $dx + $dy * $dy)
}
$parent = @{}
foreach ($o in $obs.Values) { $parent[$o.id] = $o.id }
function Find-Root([string]$x) { while ($parent[$x] -ne $x) { $x = $parent[$x] }; return $x }
$placed = @($obs.Values | Where-Object { $_.latitude -and $_.longitude -and $_.scientific_name })
foreach ($grp in ($placed | Group-Object scientific_name)) {
    $L = @($grp.Group)
    for ($i = 0; $i -lt $L.Count; $i++) { for ($j = $i + 1; $j -lt $L.Count; $j++) {
        if ((Get-Dist $L[$i] $L[$j]) -le $ChainMeters) {
            $a = Find-Root $L[$i].id; $b = Find-Root $L[$j].id
            if ($a -ne $b) { $parent[$a] = $b }
        }
    } }
}
$certifier = @{}   # chain root -> earliest research-grade observation in it
foreach ($o in ($obs.Values | Where-Object { $_.quality_grade -eq 'research' } | Sort-Object observed_on)) {
    $r = Find-Root $o.id
    if (-not $certifier.ContainsKey($r)) { $certifier[$r] = $o }
}
function Get-Basis($o) {
    if ($o.quality_grade -eq 'research') { return 'research' }
    if ($o.captive_cultivated -eq 'true') { return 'cultivated' }
    $r = Find-Root $o.id
    if ($certifier.ContainsKey($r)) { return 'chain' }
    return 'genus'
}

# ---------------------------------------------------------------- places
function Get-Place($o) {
    $lat = 0.0; $lon = 0.0
    if ([double]::TryParse($o.latitude, [Globalization.NumberStyles]::Float, $inv, [ref]$lat) -and
        [double]::TryParse($o.longitude, [Globalization.NumberStyles]::Float, $inv, [ref]$lon)) {
        if ($lat -ge 45.570 -and $lat -le 45.585 -and $lon -ge -94.410 -and $lon -le -94.370) {
            return @{ Long = "Saint John's, Collegeville, Minnesota"; Short = 'Collegeville MN'
                      Cats = @("Saint John's University (Minnesota)", "Saint John's Abbey Arboretum", 'Collegeville Township, Stearns County, Minnesota', 'Stearns County, Minnesota') }
        }
    }
    $g = ($o.place_guess -replace ',?\s*(USA|US)$', '').Trim()
    if ($g -match '^St\.? Joseph, MN') { return @{ Long = 'St. Joseph, Minnesota'; Short = 'St. Joseph MN'; Cats = @('St. Joseph, Minnesota', 'Stearns County, Minnesota') } }
    if ($g -match '^Breitung Township') { return @{ Long = 'Breitung Township, Minnesota'; Short = 'Breitung Township MN'; Cats = @('Breitung Township, St. Louis County, Minnesota', 'St. Louis County, Minnesota') } }
    if ($g -match '^(.+?), MN') { return @{ Long = "$($Matches[1]), Minnesota"; Short = "$($Matches[1]) MN"; Cats = @("$($Matches[1]), Minnesota", 'Minnesota') } }
    return @{ Long = 'Minnesota'; Short = 'Minnesota'; Cats = @('Minnesota') }
}

# ---------------------------------------------------------------- taxon categories
$altNames = @{
    'Acer ginnala'         = @('Acer tataricum subsp. ginnala', 'Acer tataricum')
    'Apioperdon pyriforme' = @('Lycoperdon pyriforme')
}
function Get-TaxonCategory($o) {
    $name = $o.scientific_name.Trim(); $genus = ($name -split '\s+')[0]
    $basis = Get-Basis $o
    if ($basis -eq 'genus' -or $name -eq $genus) { return (Resolve-Category @($genus) 'genus (needs ID)') }
    $c = @($name); if ($altNames.ContainsKey($name)) { $c += $altNames[$name] }
    $c += $genus
    return (Resolve-Category $c "species ($basis)")
}
function Format-Taxon($o) { $s = "''$($o.scientific_name)''"; if ($o.common_name) { $s += " ($($o.common_name))" }; return $s }
function Get-GradeText($o) {
    switch (Get-Basis $o) {
        'research'   { return 'research grade' }
        'cultivated' { return 'cultivated/planted' }
        'chain'      { $c = $certifier[(Find-Root $o.id)]; return ("needs ID on its own; same individual as research-grade observation [https://www.inaturalist.org/observations/{0} {0}] (identification of the individual by the photographer)" -f $c.id) }
        default      { return 'needs ID - not yet research grade' }
    }
}
function Clean-Title([string]$t) { return ($t -replace '[#<>\[\]\|\{\}:/\\]', '-') -replace '\s+', ' ' }

# ---------------------------------------------------------------- Wikipedia (research grade, species level only)
$wpMemo = @{}
function Get-WikipediaArticle([string]$sci) {
    if ($wpMemo.ContainsKey($sci)) { return $wpMemo[$sci] }
    $url = 'https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&redirects=1&prop=pageimages&piprop=name&titles=' + [uri]::EscapeDataString($sci)
    $j = Get-Api $url
    $res = $null
    if ($j) {
        $p = @($j.query.pages)[0]
        if ($p -and -not $p.missing) { $res = [pscustomobject]@{ Title = $p.title; LeadImage = [string]$p.pageimage } }
        else { $res = [pscustomobject]@{ Title = ''; LeadImage = '' } }
    }
    $wpMemo[$sci] = $res
    return $res
}

# ---------------------------------------------------------------- build pages
$cameraCat = Resolve-Category @('Taken with Samsung Galaxy S24 Ultra') 'camera'
$midden = $null
# iNat copies that were cropped or colour-edited before upload (feature-matched to their originals): say so on the page
$edited = @{}
$matchedCsv = Join-Path $Root 'originals-matched.csv'
if (Test-Path -LiteralPath $matchedCsv) { foreach ($r in (Import-Csv -LiteralPath $matchedCsv)) { if ($r.Status -eq 'match' -and $r.Note -like 'iNat copy *') { $edited[($r.iNatPhoto -split '/')[-1]] = $r.Note } } }
# micrographs (microscopy-matches.csv): same pipeline, but the page says what was imaged and how,
# and the place goes in {{Object location}} (where the specimen grew), since the camera was at the microscope.
$micro = @{}
$microCsv = Join-Path $Root 'microscopy-matches.csv'
if (Test-Path -LiteralPath $microCsv) { foreach ($r in (Import-Csv -LiteralPath $microCsv)) { if ($r.Status -eq 'match' -and $r.iNatPhoto -like 'http*') { $micro[($r.iNatPhoto -split '/')[-1]] = $r } } }
$microCat = $null
$batch = New-Object System.Collections.ArrayList
$picks = New-Object System.Collections.ArrayList
$preview = New-Object System.Text.StringBuilder
$problems = 0
foreach ($m in (Import-Csv -LiteralPath $Manifest)) {
    if (-not $m.File) { continue }
    if (-not (Test-Path -LiteralPath (Join-Path $Up $m.File))) { Write-Host "  missing file, skipped: $($m.File)" -ForegroundColor Yellow; $problems++; continue }
    $obsIds = @($m.iNatObs -split '\s+' | Where-Object { $_ } | ForEach-Object { ($_ -split '/')[-1] })
    $photoIds = @($m.iNatPhotos -split '\s+' | Where-Object { $_ } | ForEach-Object { ($_ -split '/')[-1] })
    $os = @($obsIds | ForEach-Object { $obs[$_] } | Where-Object { $_ })
    if ($os.Count -eq 0) { Write-Host "  no export row for $($m.File), skipped" -ForegroundColor Yellow; $problems++; continue }
    $o = $os[0]
    if ($m.File -notmatch '_(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})') { Write-Host "  can't read date from $($m.File), skipped" -ForegroundColor Yellow; $problems++; continue }
    $date = '{0}-{1}-{2}' -f $Matches[1], $Matches[2], $Matches[3]
    $place = Get-Place $o
    $mi = $micro[$photoIds[0]]
    if ($mi) {
        $title = Clean-Title ('{0} spores, {1}, {2}, {3} (iNaturalist photo {4}).jpg' -f $o.scientific_name, $mi.Objective, $place.Short, $date, $photoIds[0])
        $desc = 'Spores of {0}, micrograph taken {1}: {2} mount, {3} objective, {4}. From a spore print of the collection at {5}, observed {6}. iNaturalist observation [https://www.inaturalist.org/observations/{7} {7}] ({8}), photo [https://www.inaturalist.org/photos/{9} {9}].' -f (Format-Taxon $o), $date, $mi.Mount, $mi.Objective, $mi.Scope, $place.Long, $o.observed_on, $o.id, (Get-GradeText $o), $photoIds[0]
        if ($mi.Measurements) { $desc += ' ' + $mi.Measurements }
        if ($mi.Data) { $desc += " Method and per-spore data: [$($mi.Data) GitHub]." }
    } else {
    $title = Clean-Title ('{0}, {1}, {2} (iNaturalist photo {3}).jpg' -f $o.scientific_name, $place.Short, $date, $photoIds[0])

    $desc = '{0} at {1}, photographed {2}. iNaturalist observation [https://www.inaturalist.org/observations/{3} {3}] ({4}), photo [https://www.inaturalist.org/photos/{5} {5}].' -f (Format-Taxon $o), $place.Long, $date, $o.id, (Get-GradeText $o), $photoIds[0]
    }
    $ed = $edited[$photoIds[0]]
    if ($ed -like 'iNat copy cropped*') { $desc += ' This is the full camera frame; the iNaturalist copy is cropped from it.' }
    elseif ($ed) { $desc += ' This is the unedited camera original; the iNaturalist copy is colour-adjusted.' }
    $ser = $seriesOf[$o.id]
    $seriesPage = ''
    if ($ser) { $seriesPage = "$SeriesRoot/$($ser.Series)"; $desc += " Part of the [[$seriesPage|$($ser.Series) time series]] (fall 2026)." }
    for ($k = 1; $k -lt $os.Count; $k++) {
        $x = $os[$k]
        $desc += ' Also used on iNaturalist observation [https://www.inaturalist.org/observations/{0} {0}] of {1} ({2}).' -f $x.id, (Format-Taxon $x), (Get-GradeText $x)
    }
    $cats = New-Object System.Collections.ArrayList
    foreach ($x in $os) {
        $c = Get-TaxonCategory $x
        if ($c -and -not $cats.Contains($c)) { [void]$cats.Add($c) }
        if ((Get-Basis $x) -ne 'genus' -and $x.scientific_name.Trim() -match '\s') {
            $wp = Get-WikipediaArticle $x.scientific_name.Trim()
            if ($wp -and $wp.Title) { $desc += " Wikipedia: [[:en:{0}|{0}]]." -f $wp.Title }
        }
    }
    if ($o.scientific_name -like 'Tamiasciurus*') {
        if ($null -eq $midden) { $midden = Resolve-Category @('Squirrel middens', 'Middens (animal)') 'red squirrel midden' }
        if ($midden) { [void]$cats.Add($midden) }
    }
    $pc = Resolve-Category $place.Cats "place: $($place.Long)"
    if ($pc -and -not $cats.Contains($pc)) { [void]$cats.Add($pc) }
    if ($mi) {
        if ($null -eq $microCat) { $microCat = Resolve-Category @('Microscopic images of fungal spores', 'Fungal spores', 'Spores') 'micrographs' }
        if ($microCat) { [void]$cats.Add($microCat) }
    }
    if ($cameraCat) { [void]$cats.Add($cameraCat) }
    if ($UserCategory) { [void]$cats.Add($UserCategory) }

    $loc = ''
    if ($o.latitude -and $o.longitude) { $loc = "{{$(if ($mi) { 'Object location' } else { 'Location' })|$($o.latitude)|$($o.longitude)}}`n" }
    $wiki = @"
=={{int:filedesc}}==
{{Information
 |description={{en|1=$desc}}
 |date={{Taken on|$date}}
 |source={{own}}<br/>Also published on iNaturalist: observation [https://www.inaturalist.org/observations/$($o.id) $($o.id)], photo [https://www.inaturalist.org/photos/$($photoIds[0]) $($photoIds[0])]
 |author=$Author ([[User:$User|$User]]; iNaturalist: [https://www.inaturalist.org/people/$INatUser $INatUser])
}}
$loc
=={{int:license-header}}==
{{self|$License|attribution=$Author}}

$(($cats | ForEach-Object { "[[Category:$_]]" }) -join "`n")
"@
    [void]$batch.Add([pscustomobject]@{ File = $m.File; Title = $title; Categories = ($cats -join ' | '); Wikitext = $wiki
        SeriesPage = $seriesPage; Series = $(if ($ser) { $ser.Series } else { '' }); Group = $(if ($ser) { $ser.Group } else { '' })
        Date = $date; Obs = $o.id; Photo = $photoIds[0]; Sci = $o.scientific_name.Trim(); Kind = $(if ($mi) { "spores, $($mi.Objective)" } else { '' }) })
    [void]$preview.AppendLine("################ File:$title"); [void]$preview.AppendLine("(from $($m.File))"); [void]$preview.AppendLine($wiki)

    # Wikipedia picker: strictly research grade, species level
    if (-not $mi -and $o.quality_grade -eq 'research' -and $o.scientific_name.Trim() -match '\s') {
        [void]$picks.Add([pscustomobject]@{ Sci = $o.scientific_name.Trim(); Common = $o.common_name; Title = $title; File = $m.File; Obs = $o.id; Date = $date; Place = $place.Long })
    }
}
@($batch) | Export-Csv -LiteralPath (Join-Path $Up 'upload-batch.csv') -NoTypeInformation -Encoding UTF8
$utf8 = New-Object Text.UTF8Encoding $true
[IO.File]::WriteAllText((Join-Path $Up 'upload-preview.txt'), $preview.ToString(), $utf8)
[IO.File]::WriteAllText((Join-Path $Up 'category-report.txt'), ("Category checks (" + $(if ($script:online) { 'checked live on Commons' } else { 'NOT checked - offline' }) + ")`r`n`r`n" + ($report -join "`r`n")), $utf8)
$cacheOut = New-Object PSObject
foreach ($k in $cache.Keys) { $cacheOut | Add-Member -NotePropertyName $k -NotePropertyValue $cache[$k] }
[IO.File]::WriteAllText($CacheFile, ($cacheOut | ConvertTo-Json -Depth 3), $utf8)

# ---------------------------------------------------------------- wikipedia-picks.html
function HtmlEnc([string]$s) { return [Net.WebUtility]::HtmlEncode($s) }
$h = New-Object System.Text.StringBuilder
[void]$h.Append(@'
<!doctype html><html><head><meta charset="utf-8"><title>Wikipedia picks</title><style>
body{font:15px system-ui,sans-serif;margin:24px;max-width:1200px;color:#222}
h1{font-size:22px} h2{font-size:19px;margin-top:36px;border-bottom:1px solid #ccc;padding-bottom:4px}
.meta{color:#555;margin:4px 0 12px} .grid{display:flex;flex-wrap:wrap;gap:14px}
.card{width:260px;border:1px solid #ddd;border-radius:8px;padding:8px}
.card img{width:100%;height:190px;object-fit:cover;border-radius:4px;image-orientation:from-image}
code{display:block;font-size:12px;background:#f4f4f4;padding:6px;margin:6px 0;word-break:break-all}
button{font-size:13px} .warn{color:#a40}
</style></head><body>
<h1>Photos you could add to Wikipedia (research grade only)</h1>
<p>Only works after the files are uploaded to Commons. Pick ONE strong photo per article: open the article's edit link,
paste the line where the image should go (or into the infobox <i>image</i> field, file name only, if the article has no lead photo).
Hand-placed, one per article, is what Wikipedia editors keep.</p>
'@)
foreach ($sp in ($picks | Group-Object Sci | Sort-Object Name)) {
    $first = $sp.Group[0]
    $wp = Get-WikipediaArticle $sp.Name
    [void]$h.Append("<h2><i>$(HtmlEnc $sp.Name)</i>$(if ($first.Common) { ' (' + (HtmlEnc $first.Common) + ')' })</h2><div class=meta>")
    if ($null -eq $wp) { [void]$h.Append("<span class=warn>Couldn't check Wikipedia (offline).</span>") }
    elseif (-not $wp.Title) { [void]$h.Append("<span class=warn>No English Wikipedia article found.</span>") }
    else {
        $t = [uri]::EscapeDataString(($wp.Title -replace ' ', '_'))
        [void]$h.Append("Article: <a href='https://en.wikipedia.org/wiki/$t' target=_blank>$(HtmlEnc $wp.Title)</a> &middot; <a href='https://en.wikipedia.org/w/index.php?title=$t&action=edit' target=_blank>edit</a> &middot; ")
        if ($wp.LeadImage) { [void]$h.Append("already has a lead photo (<a href='https://commons.wikimedia.org/wiki/File:$([uri]::EscapeDataString($wp.LeadImage))' target=_blank>$(HtmlEnc $wp.LeadImage)</a>) - add yours lower in the article, or only replace it if yours is clearly better") }
        else { [void]$h.Append("<b>no lead photo</b> - yours could be the main image") }
    }
    [void]$h.Append("</div><div class=grid>")
    foreach ($p in $sp.Group) {
        $line = "[[File:$($p.Title)|thumb|''$($p.Sci)'' at $($p.Place), $($p.Date)]]"
        [void]$h.Append("<div class=card><a href='$(HtmlEnc $p.File)' target=_blank><img src='$(HtmlEnc $p.File)' loading=lazy></a>")
        [void]$h.Append("<div>$($p.Date) &middot; <a href='https://www.inaturalist.org/observations/$($p.Obs)' target=_blank>iNat $($p.Obs)</a></div>")
        [void]$h.Append("<code>$(HtmlEnc $line)</code><button onclick=""navigator.clipboard.writeText(this.previousElementSibling.textContent)"">copy line</button>")
        [void]$h.Append(" <button onclick=""navigator.clipboard.writeText('$(HtmlEnc ($p.Title -replace "'", "\'"))')"">copy file name</button></div>")
    }
    [void]$h.Append("</div>")
}
[void]$h.Append('</body></html>')
[IO.File]::WriteAllText((Join-Path $Up 'wikipedia-picks.html'), $h.ToString(), $utf8)

# ---------------------------------------------------------------- summary
$dups = @($batch | Group-Object Title | Where-Object { $_.Count -gt 1 })
Write-Host "`nTagged $($batch.Count) files -> commons-upload\upload-batch.csv  (read them in upload-preview.txt)"
if (-not $script:online) { Write-Host 'Categories were NOT checked against Commons (offline). Run again when online.' -ForegroundColor Yellow }
$chainUp = @($obs.Values | Where-Object { (Get-Basis $_) -eq 'chain' }).Count
Write-Host "Time-series rule: $chainUp needs-ID observations upgraded to species via a research-grade observation of the same individual."
Write-Host "Wikipedia picker: $($picks.Count) photos across $(@($picks | Group-Object Sci).Count) research-grade species -> commons-upload\wikipedia-picks.html"
if ($problems) { Write-Host "$problems skipped (see messages above)." -ForegroundColor Yellow }
if ($dups.Count) { Write-Host "$($dups.Count) duplicate titles - tell Claude." -ForegroundColor Yellow }
Write-Host "`nCategory checks (full list in category-report.txt):"
$report | ForEach-Object { Write-Host "  $_" }
Write-Host "`nCategories used:"
$batch | ForEach-Object { $_.Categories -split ' \| ' } | Group-Object | Sort-Object Count -Descending | ForEach-Object { Write-Host ("  {0,4}  {1}" -f $_.Count, $_.Name) }
Read-Host 'Done. Press Enter to close'

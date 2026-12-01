# pull-timeseries.ps1
# Builds the fall 2026 arboretum time-series portfolio in the folder this script sits in.
#
#   1. inat-2048\       Every photo from the 46 iNat observations, downloaded at iNat's max size
#                       (2048 px), in your display order. 01_ is always the cover. inat-2048\_covers
#                       holds just the covers, one per observation.
#   2. phone-originals\ Optional. Pick a folder of phone photos and it COPIES the ones that match
#                       each observation (by the time each photo was taken) at full resolution.
#                       Your originals are never moved, renamed, or edited. Non-matching photos are
#                       ignored and nothing is copied for them.
#   3. report.csv       Per observation: expected vs. found photo counts and which folders to check.
#
# Run: right-click this file > "Run with PowerShell".

param([string]$Source = "")

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

# obs id | series folder | time observed on iNat (local) | label | iNat photo ids in display order
$Data = @'
403994561|2 Tooth trio\Northern tooth|2026-09-27 12:39:52|Northern tooth|741829895 741829969 741830020
403994840|2 Tooth trio\Northern tooth|2026-09-27 12:42:37|Artist's bracket|741830445 741830512 741830567 741830615
403997319|3 Funny trio\Genus Phallus|2026-09-27 12:55:24|Stinkhorn egg|741835465 741835547 741835608 741835662 741835701 741835747
404201726|1 Golden trio\Shaggy scalycap|2026-09-28 09:57:10|Dyer's polypore|742250743 742250807 742250852
404201388|1 Golden trio\Shaggy scalycap|2026-09-28 10:05:00|Shaggy scalycap|742250028 742250069 742250117 742250143 742250172 742250208 742250246 742250294 742250340
404568078|1 Golden trio\Golden pholiota|2026-09-29 14:54:35|Golden pholiota|742974142 742974188 742974224 742974251 742974287
406258913|1 Golden trio\Golden pholiota|2026-09-29 15:53:18|Amur maple|746373577 746373599 746373617
407920498|3 Funny trio\Ravenel's stinkhorn|2026-09-30 18:11:59|Ravenel's stinkhorn|749725616
404863558|3 Funny trio\Purple-veiled slippery jack|2026-09-30 18:30:57|Slippery jack|743563371 743563408 743563445 743563475 743563502
404863900|2 Tooth trio\Coral tooth|2026-09-30 18:45:30|Coral tooth|743564124 743564169 743564213 743564239 743564285 743564320 743564358 743564389 743564415
404864120|2 Tooth trio\Bear's head tooth|2026-09-30 18:47:50|Bear's head tooth|743564629 743564674 743564700
407920767|3 Funny trio\Ravenel's stinkhorn|2026-10-01 07:29:28|Ravenel's stinkhorn|749726089 749726136 749726186
407921838|3 Funny trio\Ravenel's stinkhorn|2026-10-02 09:19:55|Ravenel's stinkhorn|749728285 749728339 749728390 749728445 749728498 749728556 749728604 749728670
405318852|1 Golden trio\Golden pholiota|2026-10-02 14:25:57|Golden pholiota (other tree)|744466096 744466134 744466163 744466209 744466243 744466274 744466302 744466343 744466367 744466389
405319324|1 Golden trio\Golden pholiota|2026-10-02 15:28:56|Golden pholiota|744467209 744467172
405789023|4 Human|2026-10-04 09:52:44|American yellow fly agaric|745412741 745412828 745412885 745412942 745413008 745413103
410012355|4 Human|2026-10-04 09:53:34|Northern red oak|753994494 753994528 753994555
406190268|1 Golden trio\Golden pholiota|2026-10-05 13:08:00|Golden pholiota|746229814 746229845
406200623|4 Human|2026-10-05 18:12:44|Human|746251847
406441839|3 Funny trio\Purple-veiled slippery jack|2026-10-06 17:52:50|Slippery jack|746736216 746736253 746736294
406442095|3 Funny trio\Purple-veiled slippery jack|2026-10-06 17:53:24|Slippery jack|746736753 746736811 746736854 746736904 746736944
406442311|3 Funny trio\Purple-veiled slippery jack|2026-10-06 17:59:10|Slippery jack|746737382 746737434 746737492 746737554 746738127
406439107|2 Tooth trio\Coral tooth|2026-10-06 18:04:08|Coral tooth|746731010 746730919 746730963 746731047 746731083 746731134 746731159 746731193
406439825|2 Tooth trio\Bear's head tooth|2026-10-06 18:04:12|Bear's head tooth|746732236 746732263
406451182|3 Funny trio\Purple-veiled slippery jack|2026-10-06 18:19:24|Scots pine|746756872 746756912
406442454|3 Funny trio\Purple-veiled slippery jack|2026-10-06 18:20:15|Slippery jack|746737775 746737836 746737868 746737904 746737961
406652375|1 Golden trio\Golden pholiota|2026-10-07 13:37:23|Golden pholiota|747162567 747162617 747162648 747162680 747162710
407925409|3 Funny trio\Ravenel's stinkhorn|2026-10-11 10:50:19|Shiny blue bottle fly|749754364 749735288 749735330 749735370
407922832|3 Funny trio\Ravenel's stinkhorn|2026-10-11 10:52:25|Ravenel's stinkhorn|749730117 749730171 749730213 749730289 749730253 749730319 749730391 749730449 749730502 749730538
407929200|2 Tooth trio\Coral tooth|2026-10-11 11:13:44|Coral tooth|749742684 749742751 749742814 749742867 749743094 749743346
407930375|2 Tooth trio\Bear's head tooth|2026-10-11 11:14:52|Bear's head tooth|749745383 749745479 749745525 749745573 749745650 749745713 749745787
407931877|2 Tooth trio\Northern tooth|2026-10-11 12:16:13|Artist's bracket|749748585 749748652 749748727 749748798 749748855 749748945
407834792|2 Tooth trio\Northern tooth|2026-10-11 12:17:29|Northern tooth|749549445 749549493 749549557 749549591 749549629 749549676 749549717
407926539|1 Golden trio\Shaggy scalycap|2026-10-12 13:34:22|Shaggy scalycap|749737665 749737734 749737782 749737835
407919587|3 Funny trio\Ravenel's stinkhorn|2026-10-12 14:04:58|Ravenel's stinkhorn|749723916 749723964 749724038 749724086 749724139 749724197 749724247 749724291
408396413|3 Funny trio\Ravenel's stinkhorn|2026-10-14 14:07:32|Ravenel's stinkhorn|750705807 750705887 750705933 750705985 750706031 750706062 750706107 750706168
408967118|3 Funny trio\Pear-shaped puffball|2026-10-17 11:01:50|Pear-shaped puffball|751856380 751856434 751856482 751856535
411204946|3 Funny trio\Ravenel's stinkhorn|2026-10-25 13:43:27|Ravenel's stinkhorn|756420398 756420445 756420477 756420535 756420563 756420583 756420612 756420641
411205118|1 Golden trio\Golden pholiota|2026-10-27 09:30:52|Golden pholiota|756420801 756420836
411412958|1 Golden trio\Golden pholiota|2026-10-28 10:16:14|Golden pholiota|756842739 756842777 756842680
411772058|1 Golden trio\Golden pholiota|2026-10-30 10:28:39|Golden pholiota|757561179 757561205 757561226
412858244|1 Golden trio\Slender pholiota|2026-11-04 14:11:16|Slender pholiota|759755158 759755192 759755205 759755235 759755262 759755292 759755318 759755346 759755366 759755382 759755398 759755415
413245827|1 Golden trio\Slender pholiota|2026-11-06 14:53:54|Slender pholiota|760541127 760541139 760541158 760541173
413378217|1 Golden trio\Shaggy scalycap|2026-11-06 16:25:50|Shaggy scalycap|760805079 760805112 760805130 760805151 760805173 760805195 760805218 760805246 760805281
413400285|1 Golden trio\Shaggy scalycap|2026-11-07 12:49:13|Red squirrel midden|760849444 760849471 760849491 760849515 760849534 760849559 760849582
413400017|1 Golden trio\Shaggy scalycap|2026-11-07 12:49:45|Dyer's polypore|760848900 760848927
'@

$Obs = @($Data.Trim() -split "`r?`n" | ForEach-Object {
    $f = $_.Trim() -split '\|'
    [pscustomobject]@{
        Id     = $f[0]
        Series = $f[1]
        Time   = [datetime]::ParseExact($f[2], 'yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
        Name   = $f[3]
        Photos = @($f[4] -split ' ')
        Anchor = $null
        Exact  = $false
        Found  = New-Object System.Collections.ArrayList
    }
} | Sort-Object Time)

function Get-FolderName($o) { '{0} {1} (obs {2})' -f $o.Time.ToString('yyyy-MM-dd HHmm'), $o.Name, $o.Id }

# ---------------------------------------------------------------- reading the time a photo was taken
$script:WinRtReady = $null
function Initialize-WinRt {
    try {
        Add-Type -AssemblyName System.Runtime.WindowsRuntime
        $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
        $null = [Windows.Storage.FileProperties.ImageProperties, Windows.Storage, ContentType = WindowsRuntime]
        $script:AsTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
            $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
        $script:WinRtReady = $true
    } catch { $script:WinRtReady = $false }
}
function Wait-WinRt($op, [type]$type) {
    $task = $script:AsTask.MakeGenericMethod($type).Invoke($null, @($op))
    $null = $task.Wait(-1)
    $task.Result
}
function Get-WinRtDate([string]$path) {
    if ($null -eq $script:WinRtReady) { Initialize-WinRt }
    if (-not $script:WinRtReady) { return $null }
    $file = Wait-WinRt ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
    $props = Wait-WinRt ($file.Properties.GetImagePropertiesAsync()) ([Windows.Storage.FileProperties.ImageProperties])
    $d = $props.DateTaken
    if ($d.Year -lt 2000) { return $null }
    return $d.LocalDateTime
}
Add-Type -AssemblyName System.Drawing
function Get-TakenTime([string]$path) {
    # 1. Android-style names carry the time: IMG_20260930_184530.jpg, 20260930_184530.jpg, PXL_20260930_184530123.jpg
    $base = [IO.Path]::GetFileNameWithoutExtension($path)
    if ($base -match '(20\d{6})[_-]?(\d{6})') {
        try { return [datetime]::ParseExact($Matches[1] + $Matches[2], 'yyyyMMddHHmmss', [Globalization.CultureInfo]::InvariantCulture) } catch { }
    }
    # 2. JPEG EXIF DateTimeOriginal
    $ext = [IO.Path]::GetExtension($path).ToLower()
    if ($ext -eq '.jpg' -or $ext -eq '.jpeg') {
        try {
            $fs = [IO.File]::OpenRead($path)
            try {
                $img = [System.Drawing.Image]::FromStream($fs, $false, $false)
                try {
                    foreach ($tag in 0x9003, 0x9004, 0x0132) {
                        if ($img.PropertyIdList -contains $tag) {
                            $s = [Text.Encoding]::ASCII.GetString($img.GetPropertyItem($tag).Value).Trim([char]0).Trim()
                            return [datetime]::ParseExact($s, 'yyyy:MM:dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
                        }
                    }
                } finally { $img.Dispose() }
            } finally { $fs.Dispose() }
        } catch { }
    }
    # 3. Windows' own photo metadata (covers HEIC from iPhones)
    try { return Get-WinRtDate $path } catch { return $null }
}

# ---------------------------------------------------------------- 1. iNat copies
function Get-INatCopies {
    $dest = Join-Path $Root 'inat-2048'
    $covers = Join-Path $dest '_covers'
    New-Item -ItemType Directory -Force -Path $covers | Out-Null
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $wc = New-Object System.Net.WebClient
    $total = ($Obs | ForEach-Object { $_.Photos.Count } | Measure-Object -Sum).Sum
    $n = 0; $failed = 0
    foreach ($o in $Obs) {
        $dir = Join-Path (Join-Path $dest $o.Series) (Get-FolderName $o)
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        for ($i = 0; $i -lt $o.Photos.Count; $i++) {
            $p = $o.Photos[$i]; $n++
            $file = Join-Path $dir ('{0:D2}_{1}.jpg' -f ($i + 1), $p)
            Write-Progress -Activity 'Downloading iNat copies' -Status "$n of $total" -PercentComplete (100 * $n / $total)
            if (-not (Test-Path -LiteralPath $file)) {
                try { $wc.DownloadFile("https://inaturalist-open-data.s3.amazonaws.com/photos/$p/original.jpg", $file) }
                catch { $failed++; Write-Warning "Could not download photo $p ($($o.Name), obs $($o.Id))"; continue }
            }
            if ($i -eq 0) {
                Copy-Item -LiteralPath $file -Destination (Join-Path $covers ('{0} {1} (obs {2}).jpg' -f $o.Time.ToString('yyyy-MM-dd HHmm'), $o.Name, $o.Id)) -Force
            }
        }
    }
    Write-Progress -Activity 'Downloading iNat copies' -Completed
    Write-Host ("iNat copies: {0} of {1} photos in inat-2048\ ({2} failed)" -f ($n - $failed), $total, $failed)
}

# ---------------------------------------------------------------- 2. phone originals
function Copy-PhoneOriginals([string]$src) {
    $out = Join-Path $Root 'phone-originals'
    $skip = @((Join-Path $Root 'phone-originals'), (Join-Path $Root 'inat-2048'))
    $exts = '.jpg', '.jpeg', '.heic', '.heif', '.png', '.dng'
    $days = @($Obs | ForEach-Object { $_.Time.Date } | Sort-Object -Unique)

    $files = @(Get-ChildItem -LiteralPath $src -Recurse -File | Where-Object {
        $full = $_.FullName
        ($exts -contains $_.Extension.ToLower()) -and -not ($skip | Where-Object { $full.StartsWith($_, [StringComparison]::OrdinalIgnoreCase) })
    })
    Write-Host "Reading the time taken on $($files.Count) photos..."
    $photos = New-Object System.Collections.ArrayList
    $noDate = 0; $k = 0
    foreach ($f in $files) {
        $k++
        Write-Progress -Activity 'Reading photo times' -Status "$k of $($files.Count)" -PercentComplete (100 * $k / [math]::Max(1, $files.Count))
        $t = Get-TakenTime $f.FullName
        if (-not $t) { $noDate++; continue }
        if ($days -contains $t.Date) { [void]$photos.Add([pscustomobject]@{ File = $f; Time = $t }) }
    }
    Write-Progress -Activity 'Reading photo times' -Completed
    $photos = @($photos | Sort-Object Time)
    Write-Host "$($photos.Count) photos fall on the 21 field days ($noDate files had no readable time)."

    # Anchor each observation to the photo taken at its iNat time (within 2 s); if none, nearest within 20 min.
    foreach ($o in $Obs) {
        $exact = $photos | Where-Object { [math]::Abs(($_.Time - $o.Time).TotalSeconds) -le 2 } | Select-Object -First 1
        if ($exact) { $o.Anchor = $exact.Time; $o.Exact = $true; continue }
        $near = $photos | Where-Object { [math]::Abs(($_.Time - $o.Time).TotalMinutes) -le 20 } |
            Sort-Object { [math]::Abs(($_.Time - $o.Time).TotalSeconds) } | Select-Object -First 1
        if ($near) { $o.Anchor = $near.Time }
    }
    # Each photo goes to the latest observation that started at or before it, until a 15-minute gap.
    $anchored = @($Obs | Where-Object { $_.Anchor } | Sort-Object Anchor)
    for ($i = 0; $i -lt $anchored.Count; $i++) {
        $o = $anchored[$i]
        $end = if ($i + 1 -lt $anchored.Count) { $anchored[$i + 1].Anchor } else { [datetime]::MaxValue }
        $last = $o.Anchor
        foreach ($p in $photos) {
            if ($p.Time -lt $o.Anchor) { continue }
            if ($p.Time -ge $end -or ($p.Time - $last).TotalMinutes -gt 15) { break }
            [void]$o.Found.Add($p); $last = $p.Time
        }
    }
    # Copy (never move) into per-observation folders.
    $copied = 0
    foreach ($o in $Obs) {
        if ($o.Found.Count -eq 0) { continue }
        $flag = if ($o.Found.Count -ne $o.Photos.Count -or -not $o.Exact) { 'CHECK ' } else { '' }
        $dir = Join-Path (Join-Path $out $o.Series) ($flag + (Get-FolderName $o))
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $n = 0
        foreach ($p in $o.Found) {
            $n++
            $dst = Join-Path $dir ('{0:D2}_{1}' -f $n, $p.File.Name)
            if (-not (Test-Path -LiteralPath $dst)) { Copy-Item -LiteralPath $p.File.FullName -Destination $dst; $copied++ }
        }
    }
    Write-Host "Copied $copied phone originals into phone-originals\"
}

# ---------------------------------------------------------------- run
Write-Host "Portfolio folder: $Root`n"
$ans = Read-Host 'Download all iNat copies (about 235 photos, ~600 MB)? [Y/n]'
if ($ans -notmatch '^[nN]') { Get-INatCopies }

if (-not $Source) {
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'Pick the folder with your phone photos (Cancel to skip)'
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { $Source = $dlg.SelectedPath }
}
if ($Source) { Copy-PhoneOriginals $Source } else { Write-Host 'No phone folder picked; skipped phone originals.' }

$report = $Obs | ForEach-Object {
    [pscustomobject]@{
        Date           = $_.Time.ToString('yyyy-MM-dd')
        iNatTime       = $_.Time.ToString('HH:mm:ss')
        Observation    = $_.Name
        Series         = $_.Series
        ExpectedPhotos = $_.Photos.Count
        PhoneFound     = $_.Found.Count
        ExactTimeMatch = $_.Exact
        Status         = if (-not $Source) { 'phone not checked' } elseif ($_.Found.Count -eq 0) { 'NOT FOUND' } elseif ($_.Found.Count -ne $_.Photos.Count -or -not $_.Exact) { 'CHECK' } else { 'ok' }
        iNat           = "https://www.inaturalist.org/observations/$($_.Id)"
    }
}
$report | Export-Csv -LiteralPath (Join-Path $Root 'report.csv') -NoTypeInformation -Encoding UTF8
if ($Source) {
    $bad = @($report | Where-Object { $_.Status -ne 'ok' })
    Write-Host "`n$($Obs.Count - $bad.Count) of $($Obs.Count) observations matched cleanly."
    if ($bad.Count) { Write-Host 'Look at these (folders start with CHECK):'; $bad | Format-Table Date, iNatTime, Observation, ExpectedPhotos, PhoneFound, Status -AutoSize }
}
Write-Host "`nReport: report.csv"
Read-Host 'Done. Press Enter to close'

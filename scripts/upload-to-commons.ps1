# upload-to-commons.ps1
# Uploads the tagged files in commons-upload\ to Wikimedia Commons as your own work, then builds one gallery page
# per time series under your user page, plus an index page.
#
# Order of operations:
#   1. SANITY CHECK (always; -DryRun stops here): every file exists, every title is valid and unique, every page has
#      a license, author, date, location and categories. Writes commons-upload\series-pages-preview.txt.
#   2. Log in with a Commons BOT PASSWORD (Special:BotPasswords). Typed here, kept in memory only, never saved.
#   3. Create your user category page if it doesn't exist (never overwrites).
#   4. Upload ONE file and pause so you can look at the live page. Then the rest, slowly.
#      Never overwrites: if Commons already has the title or an identical file, it skips and logs it.
#      Rate-limited? It waits and retries. Progress is saved to commons-upload\upload-log.csv - re-run to resume.
#   5. Writes the series gallery pages and the index page (in your user space; re-running updates them).
#
# Run: powershell -ExecutionPolicy Bypass -File "<this folder>\upload-to-commons.ps1" -DryRun     (check only)
#      powershell -ExecutionPolicy Bypass -File "<this folder>\upload-to-commons.ps1"             (for real)
#      add -RefreshExisting to first rewrite the pages of files already uploaded (per upload-log.csv) with the
#      current upload-batch.csv text, then continue uploading the rest. Only edits pages that exist; never creates.

param(
    [string]$User = 'Manly unicorn 496',
    [string]$UserCategory = 'Photographs by Manly unicorn 496',
    [string]$SeriesRoot = '',
    [string]$Api = 'https://commons.wikimedia.org/w/api.php',
    [int]$DelaySec = 6,
    [switch]$DryRun,
    [switch]$NoPause,
    [switch]$RefreshExisting,
    [int]$RetryBaseSec = 60
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Up = Join-Path $Root 'commons-upload'
$BatchFile = Join-Path $Up 'upload-batch.csv'
$LogFile = Join-Path $Up 'upload-log.csv'
if (-not $SeriesRoot) { $SeriesRoot = "User:$User/Fall 2026 time series" }
function Stop-WithMessage([string]$msg) { Write-Host "`n$msg" -ForegroundColor Yellow; Read-Host 'Press Enter to close'; exit 1 }
if (-not (Test-Path -LiteralPath $BatchFile)) { Stop-WithMessage "Can't find $BatchFile - run tag-for-commons.ps1 first." }

# ---------------------------------------------------------------- 1. sanity check
$batch = @(Import-Csv -LiteralPath $BatchFile)
$errors = New-Object System.Collections.ArrayList
$seen = @{}
foreach ($b in $batch) {
    $p = Join-Path $Up $b.File
    if (-not (Test-Path -LiteralPath $p)) { [void]$errors.Add("missing file: $($b.File)"); continue }
    if ((Get-Item -LiteralPath $p).Length -lt 10000) { [void]$errors.Add("suspiciously small file: $($b.File)") }
    if ($b.Title -notmatch '\.jpg$') { [void]$errors.Add("title must end in .jpg: $($b.Title)") }
    if ($b.Title -match '[#<>\[\]\|\{\}:/\\]') { [void]$errors.Add("illegal character in title: $($b.Title)") }
    if ([Text.Encoding]::UTF8.GetByteCount($b.Title) -gt 240) { [void]$errors.Add("title too long: $($b.Title)") }
    if ($seen.ContainsKey($b.Title)) { [void]$errors.Add("duplicate title: $($b.Title)") } else { $seen[$b.Title] = $true }
    if (-not ([string]$b.Wikitext).Contains('{{Location|') -and -not ([string]$b.Wikitext).Contains('{{Object location|')) { [void]$errors.Add("page for $($b.File) has no location") }
    foreach ($need in '{{self|', '|author=', '{{Taken on|', '[[Category:', 'inaturalist.org/observations/') {
        if (-not ([string]$b.Wikitext).Contains($need)) { [void]$errors.Add("page for $($b.File) has no $need") }
    }
}
# series pages, built from the batch (uploaded titles only, once uploading has happened)
function Get-Done() {
    $d = @{}
    if (Test-Path -LiteralPath $LogFile) { foreach ($r in (Import-Csv -LiteralPath $LogFile)) { if ($r.Status -eq 'uploaded') { $d[$r.File] = $r } } }
    return $d
}
function Build-SeriesPages([hashtable]$done, [bool]$all) {
    $pages = [ordered]@{}
    $rows = @($batch | Where-Object { $_.SeriesPage -and ($all -or $done.ContainsKey($_.File)) })
    $groups = @($rows | Group-Object SeriesPage | Sort-Object Name)
    foreach ($g in $groups) {
        $f = $g.Group[0]
        $obsLinks = (@($g.Group | Sort-Object Date | ForEach-Object { $_.Obs } | Select-Object -Unique) | ForEach-Object { "[https://www.inaturalist.org/observations/$_ $_]" }) -join ' &middot; '
        $sb = New-Object System.Text.StringBuilder
        [void]$sb.AppendLine("A time series photographed by [[User:$User|$User]] in fall 2026 ($($f.Group)). Photos in the order they were taken; each links to its iNaturalist observation.")
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine("iNaturalist observations: $obsLinks")
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('<gallery mode="packed" heights="220">')
        foreach ($r in ($g.Group | Sort-Object Date, File)) {
            [void]$sb.AppendLine("File:$($r.Title)|$($r.Date) &middot; ''$($r.Sci)''$(if ($r.Kind) { ' ' + $r.Kind }) &middot; [https://www.inaturalist.org/observations/$($r.Obs) iNat $($r.Obs)]")
        }
        [void]$sb.AppendLine('</gallery>')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine("Back to [[$SeriesRoot|all fall 2026 time series]].")
        $pages[$g.Name] = $sb.ToString()
    }
    $ix = New-Object System.Text.StringBuilder
    [void]$ix.AppendLine("Time series of fungi (and company) photographed by [[User:$User|$User]] in fall 2026, mostly at Saint John's, Collegeville, Minnesota. Each series follows the same organisms over days or weeks.")
    foreach ($grp in ($rows | Group-Object Group | Sort-Object Name)) {
        [void]$ix.AppendLine(''); [void]$ix.AppendLine("== $($grp.Name) ==")
        foreach ($s in ($grp.Group | Group-Object SeriesPage | Sort-Object Name)) {
            [void]$ix.AppendLine("* [[$($s.Name)|$($s.Group[0].Series)]] - $($s.Count) photos")
        }
    }
    [void]$ix.AppendLine(''); [void]$ix.AppendLine("All uploads: [[:Category:$UserCategory]]")
    $pages[$SeriesRoot] = $ix.ToString()
    return $pages
}
$previewPages = Build-SeriesPages @{} $true
$pv = New-Object System.Text.StringBuilder
foreach ($k in $previewPages.Keys) { [void]$pv.AppendLine("################ $k"); [void]$pv.AppendLine($previewPages[$k]) }
[IO.File]::WriteAllText((Join-Path $Up 'series-pages-preview.txt'), $pv.ToString(), (New-Object Text.UTF8Encoding $true))

$done = Get-Done
$todo = @($batch | Where-Object { -not $done.ContainsKey($_.File) })
Write-Host "Sanity check: $($batch.Count) files, $($done.Count) already uploaded, $($todo.Count) to go, $($previewPages.Count - 1) series pages + index."
if ($errors.Count) {
    Write-Host "PROBLEMS ($($errors.Count)) - nothing will be uploaded until these are fixed:" -ForegroundColor Yellow
    $errors | Select-Object -First 30 | ForEach-Object { Write-Host "  $_" }
    Stop-WithMessage 'Fix these (or tell Claude), then run again.'
}
Write-Host 'All files and pages pass. Series pages previewed in commons-upload\series-pages-preview.txt.'
if ($DryRun) { Write-Host "`nDry run - nothing was sent."; Read-Host 'Press Enter to close'; exit 0 }

# ---------------------------------------------------------------- 2. log in
Add-Type -AssemblyName System.Net.Http
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
$handler = New-Object System.Net.Http.HttpClientHandler
$handler.CookieContainer = New-Object System.Net.CookieContainer
$client = New-Object System.Net.Http.HttpClient($handler)
$client.Timeout = [TimeSpan]::FromMinutes(10)
$client.DefaultRequestHeaders.Add('User-Agent', "CommonsUploader/1.0 (https://commons.wikimedia.org/wiki/User:$($User -replace ' ', '_'))")
function Read-Json($resp) { return ($resp.Content.ReadAsStringAsync().Result | ConvertFrom-Json) }
function Api-Get([string]$query) { return Read-Json ($client.GetAsync("$Api`?$query&format=json&formatversion=2").Result) }
function Api-Post([hashtable]$fields) {
    $pairs = New-Object 'System.Collections.Generic.List[System.Collections.Generic.KeyValuePair[string,string]]'
    $fields['format'] = 'json'; $fields['formatversion'] = '2'
    foreach ($k in $fields.Keys) { $pairs.Add((New-Object 'System.Collections.Generic.KeyValuePair[string,string]' $k, ([string]$fields[$k]))) }
    $content = [System.Net.Http.FormUrlEncodedContent]::new($pairs)
    return Read-Json ($client.PostAsync($Api, $content).Result)
}

Write-Host "`nLog in with a bot password (make one at https://commons.wikimedia.org/wiki/Special:BotPasswords"
Write-Host "with grants: 'Upload new files' and 'Edit existing pages' + 'Create, edit, and move pages')."
$botName = Read-Host "Bot login name (looks like '$User@something')"
if ([Console]::IsInputRedirected) { $pw = [Console]::In.ReadLine() }   # only when input is piped (automated test), never at a keyboard
else {
    $sec = Read-Host 'Bot password (not shown)' -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try { $pw = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
}
$lt = (Api-Get 'action=query&meta=tokens&type=login').query.tokens.logintoken
$login = Api-Post @{ action = 'login'; lgname = $botName; lgpassword = $pw; lgtoken = $lt }
$pw = $null
if ($login.login.result -ne 'Success') { Stop-WithMessage "Login failed: $($login.login.result) $($login.login.reason)" }
Write-Host "Logged in as $($login.login.lgusername)."
function Get-Csrf() { return (Api-Get 'action=query&meta=tokens').query.tokens.csrftoken }
$csrf = Get-Csrf

# ---------------------------------------------------------------- 3. user category (create only)
$r = Api-Post @{ action = 'edit'; title = "Category:$UserCategory"; text = "{{User category|$User}}`nPhotographs taken and uploaded by [[User:$User|$User]].`n`nTime series: [[$SeriesRoot]]"; summary = 'User category for my uploads'; createonly = '1'; token = $csrf }
if ($r.edit.result -eq 'Success') { Write-Host "Created Category:$UserCategory" }
elseif ($r.error.code -eq 'articleexists') { Write-Host "Category:$UserCategory already exists (left alone)." }
else { Write-Host "Couldn't create the category: $($r.error.code) $($r.error.info)" -ForegroundColor Yellow }

# ---------------------------------------------------------------- 3b. refresh pages already uploaded
if ($RefreshExisting) {
    $byFile = @{}; foreach ($b in $batch) { $byFile[$b.File] = $b }
    $already = @($done.Values)
    Write-Host "`nRefreshing $($already.Count) already-uploaded pages with the current text..."
    $rf = 0; $rfail = 0
    foreach ($lr in $already) {
        $b = $byFile[$lr.File]
        if (-not $b) { Write-Host "  not in current batch, left alone: $($lr.Title)" -ForegroundColor Yellow; continue }
        $tries = 0
        while ($true) {
            $tries++
            $r = $null
            try { $r = Api-Post @{ action = 'edit'; title = "File:$($lr.Title)"; text = $b.Wikitext; nocreate = '1'
                    summary = 'Update description: author credit (Jacob Hadjiyanis), time-series link, iNaturalist source'; token = $csrf } }
            catch { $r = [pscustomobject]@{ error = [pscustomobject]@{ code = 'network'; info = $_.Exception.Message } } }
            if ($r.edit.result -eq 'Success') { $rf++; Write-Host "  updated: $($lr.Title)"; break }
            $code = $r.error.code
            if ($code -eq 'badtoken' -and $tries -le 2) { $csrf = Get-Csrf; continue }
            if (($code -eq 'ratelimited' -or $code -eq 'maxlag' -or $code -eq 'network') -and $tries -le 6) { Start-Sleep -Seconds ($RetryBaseSec * $tries); continue }
            $rfail++; Write-Host "  COULDN'T update $($lr.Title): $code $($r.error.info)" -ForegroundColor Yellow; break
        }
        Start-Sleep -Seconds 2
    }
    Write-Host "Refreshed $rf pages$(if ($rfail) { ", $rfail failed (listed above)" })."
}

# ---------------------------------------------------------------- 4. upload
if (-not (Test-Path -LiteralPath $LogFile)) { 'File,Title,Status,Detail,When' | Out-File -LiteralPath $LogFile -Encoding UTF8 }
function Write-Log($b, [string]$status, [string]$detail) {
    $line = [pscustomobject]@{ File = $b.File; Title = $b.Title; Status = $status; Detail = $detail; When = (Get-Date).ToString('s') }
    ($line | ConvertTo-Csv -NoTypeInformation | Select-Object -Skip 1) | Add-Content -LiteralPath $LogFile -Encoding UTF8
}
function Send-Upload($b) {
    $mp = New-Object System.Net.Http.MultipartFormDataContent
    $fields = [ordered]@{ action = 'upload'; format = 'json'; formatversion = '2'; filename = $b.Title; text = $b.Wikitext
        comment = "Own work, from iNaturalist observation $($b.Obs) (fall 2026 time series)"; token = $csrf }
    foreach ($k in $fields.Keys) { $mp.Add((New-Object System.Net.Http.StringContent([string]$fields[$k], [Text.Encoding]::UTF8)), $k) }
    $bytes = [IO.File]::ReadAllBytes((Join-Path $Up $b.File))
    $fc = [System.Net.Http.ByteArrayContent]::new($bytes)
    $fc.Headers.ContentType = New-Object System.Net.Http.Headers.MediaTypeHeaderValue('image/jpeg')
    $mp.Add($fc, 'file', $b.File)
    return Read-Json ($client.PostAsync($Api, $mp).Result)
}
$n = 0; $ok = 0; $skip = 0; $fail = 0; $paused = $done.Count -gt 0 -or $NoPause
foreach ($b in $todo) {
    $n++
    Write-Progress -Activity 'Uploading to Commons' -Status "$n of $($todo.Count): $($b.Title)" -PercentComplete (100 * $n / $todo.Count)
    $tries = 0
    while ($true) {
        $tries++
        $res = $null
        try { $res = Send-Upload $b } catch { $res = [pscustomobject]@{ error = [pscustomobject]@{ code = 'network'; info = $_.Exception.Message } } }
        if ($res.upload.result -eq 'Success') { Write-Log $b 'uploaded' ''; $ok++; break }
        if ($res.upload.result -eq 'Warning') {
            $w = ($res.upload.warnings.PSObject.Properties | ForEach-Object { "$($_.Name)=$($_.Value)" }) -join '; '
            if ($tries -gt 1 -and ($w -replace '_', ' ').Contains($b.Title)) {   # our own earlier attempt landed before the connection dropped
                Write-Log $b 'uploaded' "confirmed after retry: $w"; $ok++; break
            }
            Write-Log $b 'skipped' "Commons warned: $w"; $skip++
            Write-Host "  skipped $($b.Title): $w" -ForegroundColor Yellow; break
        }
        $code = $res.error.code
        if ($code -eq 'badtoken' -and $tries -le 2) { $csrf = Get-Csrf; continue }
        if (($code -eq 'ratelimited' -or $code -eq 'maxlag' -or $code -eq 'network' -or $code -like '*backend*') -and $tries -le 6) {
            $wait = $RetryBaseSec * $tries; Write-Host "  $code - waiting $wait s and retrying" -ForegroundColor Yellow; Start-Sleep -Seconds $wait; continue
        }
        Write-Log $b 'failed' "$code $($res.error.info)"; $fail++
        Write-Host "  FAILED $($b.Title): $code $($res.error.info)" -ForegroundColor Yellow; break
    }
    if (-not $paused -and $ok -eq 1) {
        $paused = $true
        $url = 'https://commons.wikimedia.org/wiki/File:' + [uri]::EscapeDataString(($b.Title -replace ' ', '_'))
        Write-Host "`nFirst file is live: $url"
        $go = Read-Host 'Open it, check it. Type GO to upload the rest, anything else to stop'
        if ($go -ne 'GO') { Write-Host 'Stopped. Re-run any time to continue where you left off.'; break }
    }
    Start-Sleep -Seconds $DelaySec
}
Write-Progress -Activity 'Uploading to Commons' -Completed
Write-Host "`nThis run: $ok uploaded, $skip skipped (Commons warning), $fail failed. Full log: commons-upload\upload-log.csv"

# ---------------------------------------------------------------- 5. series pages
$done = Get-Done
if ($done.Count -gt 0) {
    $pages = Build-SeriesPages $done $false
    foreach ($t in $pages.Keys) {
        $r = Api-Post @{ action = 'edit'; title = $t; text = $pages[$t]; summary = 'Time series gallery (from my uploads)'; token = $csrf }
        if ($r.edit.result -eq 'Success') { Write-Host "  page: $t" } else { Write-Host "  couldn't write $t : $($r.error.code) $($r.error.info)" -ForegroundColor Yellow }
        Start-Sleep -Seconds 2
    }
    Write-Host "Series index: https://commons.wikimedia.org/wiki/$([uri]::EscapeDataString(($SeriesRoot -replace ' ', '_')))"
}
Read-Host 'Done. Press Enter to close'

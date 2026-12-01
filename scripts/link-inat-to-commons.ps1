# link-inat-to-commons.ps1
# Adds ONE observation field to each iNaturalist observation that has photos on Commons:
#     Wikimedia Commons = https://commons.wikimedia.org/wiki/User:Manly_unicorn_496/Fall_2026_time_series/<series>
# It sits in the "Observation Fields" box in the sidebar. Descriptions, photos and IDs are never touched.
#
# Source of truth: commons-upload\upload-log.csv (what actually uploaded) + commons-upload\upload-batch.csv (obs -> series page).
# Never overwrites: if an observation already has the field with a different value, it is skipped and reported.
# Re-runnable: progress goes to commons-upload\inat-link-log.csv; observations already linked are skipped.
#
# Run:  powershell -ExecutionPolicy Bypass -File "<this folder>\link-inat-to-commons.ps1" -DryRun   (list only, no login)
#       powershell -ExecutionPolicy Bypass -File "<this folder>\link-inat-to-commons.ps1"           (for real)
# For real, it asks for your iNaturalist API token: sign in at inaturalist.org, open
# https://www.inaturalist.org/users/api_token and copy the long string. It is kept in memory only, never saved,
# and expires on its own after 24 hours.

param(
    [string]$FieldName = 'Wikimedia Commons',
    [int]$FieldId = 0,            # set this to force a specific observation field id
    [double]$DelaySec = 1.5,
    [switch]$DryRun,
    [switch]$NoPause
)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Up   = Join-Path $Root 'commons-upload'
$Log  = Join-Path $Up 'inat-link-log.csv'
$Api  = 'https://api.inaturalist.org/v1'
function Stop-WithMessage([string]$m) { Write-Host "`n$m" -ForegroundColor Yellow; Read-Host 'Press Enter to close'; exit 1 }

# ------------------------------------------------------------ 1. what to link
$uploaded = @{}
foreach ($r in (Import-Csv -LiteralPath (Join-Path $Up 'upload-log.csv'))) { if ($r.Status -eq 'uploaded') { $uploaded[$r.File] = $true } }
$plan = [ordered]@{}
foreach ($b in (Import-Csv -LiteralPath (Join-Path $Up 'upload-batch.csv') | Sort-Object Date, Obs)) {
    if (-not $uploaded.ContainsKey($b.File) -or -not $b.SeriesPage) { continue }
    $url = 'https://commons.wikimedia.org/wiki/' + [Uri]::EscapeDataString(($b.SeriesPage -replace ' ', '_')).Replace('%2F','/').Replace('%3A',':')
    if (-not $plan.Contains($b.Obs)) { $plan[$b.Obs] = [pscustomobject]@{ Obs=$b.Obs; Date=$b.Date; Sci=$b.Sci; Url=$url; Photos=0 } }
    $plan[$b.Obs].Photos++
}
Write-Host "$($plan.Count) observations have photos on Commons." -ForegroundColor Cyan
$plan.Values | Format-Table Date, Obs, Sci, Photos, Url -AutoSize | Out-String -Width 300 | Write-Host

$done = @{}
if (Test-Path -LiteralPath $Log) { foreach ($r in (Import-Csv -LiteralPath $Log)) { if ($r.Status -in 'linked','already linked') { $done[$r.Obs] = $true } } }
$todo = @($plan.Values | Where-Object { -not $done.ContainsKey($_.Obs) })
Write-Host "$($done.Count) already linked in an earlier run; $($todo.Count) to do."

# ------------------------------------------------------------ 2. find the observation field
if ($FieldId -eq 0) {
    $q = [Uri]::EscapeDataString($FieldName)
    $res = (Invoke-RestMethod "$Api/observation_fields/autocomplete?q=$q&per_page=30").results
    $exact = @($res | Where-Object { $_.name -eq $FieldName -and $_.datatype -eq 'text' } | Sort-Object { -[int]$_.values_count })
    Write-Host "`nObservation fields matching '$FieldName':"
    $res | Select-Object id, name, datatype, values_count | Format-Table -AutoSize | Out-String | Write-Host
    if ($exact.Count -gt 0) { $FieldId = [int]$exact[0].id }
    else {
        $texts = @($res | Where-Object { $_.datatype -eq 'text' })
        if ($texts.Count -eq 0) { Stop-WithMessage "No text fields found for '$FieldName'. Create one at inaturalist.org/observation_fields/new (Name: Wikimedia Commons, Datatype: text), then re-run with -FieldId followed by its number." }
        Write-Host "No field named exactly '$FieldName'. Text fields that came up:" -ForegroundColor Yellow
        for ($k = 0; $k -lt $texts.Count; $k++) { Write-Host ("  [{0}] {1}  (id {2}, used {3} times)" -f ($k+1), $texts[$k].name, $texts[$k].id, $texts[$k].values_count) }
        $pick = Read-Host "Type a number to use that field, or press Enter to stop"
        if (-not $pick -or -not ($pick -as [int]) -or [int]$pick -lt 1 -or [int]$pick -gt $texts.Count) { Stop-WithMessage "Stopped. To make your own field: inaturalist.org/observation_fields/new, then re-run with -FieldId followed by its number (no brackets)." }
        $FieldId = [int]$texts[[int]$pick - 1].id
    }
}
Write-Host "Using observation field id $FieldId  (https://www.inaturalist.org/observation_fields/$FieldId)" -ForegroundColor Cyan
if ($DryRun) { Read-Host "`nDry run only, nothing changed. Press Enter to close"; exit 0 }

# ------------------------------------------------------------ 3. log in (token in memory only)
$sec = Read-Host 'Paste your iNaturalist API token (from inaturalist.org/users/api_token)' -AsSecureString
$tok = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)).Trim()
if ($tok.Length -lt 50) { Stop-WithMessage "That doesn't look like an API token." }
$H = @{ Authorization = $tok; Accept = 'application/json' }
try { $me = (Invoke-RestMethod "$Api/users/me" -Headers $H).results[0] } catch { Stop-WithMessage "Login failed: $($_.Exception.Message)" }
Write-Host "Signed in as $($me.login)." -ForegroundColor Green

if (-not (Test-Path -LiteralPath $Log)) { 'Obs,Status,Detail,When' | Set-Content -LiteralPath $Log -Encoding UTF8 }
function Write-Log($obs, $status, $detail) {
    [pscustomobject]@{ Obs=$obs; Status=$status; Detail=$detail; When=(Get-Date -Format s) } | Export-Csv -LiteralPath $Log -Append -NoTypeInformation -Encoding UTF8
}

# ------------------------------------------------------------ 4. link, one first, then the rest
$i = 0
foreach ($p in $todo) {
    $i++
    try {
        $o = (Invoke-RestMethod "$Api/observations/$($p.Obs)" -Headers $H).results[0]
        if ($o.user.login -ne $me.login) { Write-Log $p.Obs 'skipped' 'not your observation'; Write-Host "[$i/$($todo.Count)] $($p.Obs) skipped: not yours"; continue }
        $have = @($o.ofvs | Where-Object { [int]$_.field_id -eq $FieldId })
        if ($have.Count -and $have[0].value -eq $p.Url) { Write-Log $p.Obs 'already linked' ''; Write-Host "[$i/$($todo.Count)] $($p.Obs) already linked"; continue }
        if ($have.Count) { Write-Log $p.Obs 'skipped' "field already holds: $($have[0].value)"; Write-Host "[$i/$($todo.Count)] $($p.Obs) skipped: field already holds another value" -ForegroundColor Yellow; continue }
        $body = @{ observation_field_value = @{ observation_id = [int64]$p.Obs; observation_field_id = $FieldId; value = $p.Url } } | ConvertTo-Json -Depth 4
        $null = Invoke-RestMethod "$Api/observation_field_values" -Method Post -Headers $H -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
        Write-Log $p.Obs 'linked' $p.Url
        Write-Host "[$i/$($todo.Count)] $($p.Obs) $($p.Sci) linked" -ForegroundColor Green
    } catch {
        $msg = $_.Exception.Message
        Write-Log $p.Obs 'failed' $msg
        Write-Host "[$i/$($todo.Count)] $($p.Obs) FAILED: $msg" -ForegroundColor Red
        if ($msg -match '401|403') { Stop-WithMessage 'Token rejected or expired. Get a fresh one and re-run; finished observations are skipped.' }
        if ($msg -match '429') { Write-Host 'Rate limited; waiting 60 s.'; Start-Sleep 60 }
    }
    if ($i -eq 1 -and -not $NoPause) {
        Write-Host "`nFirst one done. Look at it: https://www.inaturalist.org/observations/$($p.Obs)" -ForegroundColor Cyan
        if ((Read-Host 'Continue with the rest? (y/n)') -ne 'y') { Write-Host 'Stopped. Re-run to continue.'; exit 0 }
    }
    Start-Sleep -Milliseconds ([int]($DelaySec * 1000))
}
$tok = $null
Write-Host "`nDone. Log: $Log"
Read-Host 'Press Enter to close'

# scrub-for-commons.ps1
# Makes upload-ready copies of your matched full-res originals in commons-upload\.
#
# Runs entirely on this computer. Your originals are only READ, never changed.
#
# Each copy keeps:    the photo itself, byte for byte (no re-compression), camera make/model
#                     (samsung Galaxy S24 Ultra), date/time, exposure settings, exact GPS, rotation, color profile.
# Each copy loses:    the per-image unique ID, any serial/owner fields, Samsung's private metadata block,
#                     XMP, and the hidden extras Samsung appends after the photo (HDR gain-map image, trailer).
#
# Uses: originals-matched.csv (rows with Status = match) and, if present, slender fullres\slender-matches.csv
#       and microscopy-matches.csv (micrographs: camera originals in microscopy\, once they are on iNaturalist).
# A phone photo you reused on several iNat observations is copied once; manifest.csv lists every iNat photo it covers.
# Re-running skips copies that already exist.
#
# Run: powershell -ExecutionPolicy Bypass -File "<this folder>\scrub-for-commons.ps1" -PhoneDir "<folder with your phone photos>"

param([Parameter(Mandatory = $true)][string]$PhoneDir)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Out = Join-Path $Root 'commons-upload'
$Matched = Join-Path $Root 'originals-matched.csv'
$Slender = Join-Path $Root 'slender fullres\slender-matches.csv'
$Micro = Join-Path $Root 'microscopy-matches.csv'

function Stop-WithMessage([string]$msg) { Write-Host "`n$msg" -ForegroundColor Yellow; Read-Host 'Press Enter to close'; exit 1 }
if (-not (Test-Path -LiteralPath $Matched)) { Stop-WithMessage "Can't find $Matched - run verify-originals.ps1 first." }
if (-not (Test-Path -LiteralPath $PhoneDir)) { Stop-WithMessage "Can't find $PhoneDir - is the drive plugged in?" }
New-Item -ItemType Directory -Force -Path $Out | Out-Null

if (-not ('CommonsScrub' -as [type])) {
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Collections.Generic;

public static class CommonsScrub {
    public static string Last = "";
    static readonly int[] Kill = { 0xA420, 0xA430, 0xA431, 0xA435, 0x927C, 0xC62F }; // ImageUniqueID, owner, body serial, lens serial, MakerNote, camera serial

    static int U16(byte[] b, int o, bool le) { return le ? (b[o] | b[o + 1] << 8) : (b[o] << 8 | b[o + 1]); }
    static int U32(byte[] b, int o, bool le) { return le ? (b[o] | b[o + 1] << 8 | b[o + 2] << 16 | b[o + 3] << 24) : (b[o] << 24 | b[o + 1] << 16 | b[o + 2] << 8 | b[o + 3]); }
    static int TypeSize(int t) {
        switch (t) { case 3: case 8: return 2; case 4: case 9: case 11: return 4; case 5: case 10: case 12: return 8; default: return 1; }
    }
    // Zero the VALUES of the tags in Kill (entries stay, so no offsets move). Follows IFD0 -> Exif IFD.
    static int BlankIfd(byte[] s, int t, int ifd, bool le, bool follow) {
        if (ifd < t || ifd + 2 > s.Length) return 0;
        int n = U16(s, ifd, le), done = 0;
        for (int k = 0; k < n; k++) {
            int e = ifd + 2 + 12 * k; if (e + 12 > s.Length) break;
            int tag = U16(s, e, le), type = U16(s, e + 2, le), cnt = U32(s, e + 4, le);
            if (tag == 0x8769 && follow) done += BlankIfd(s, t, t + U32(s, e + 8, le), le, false);
            if (Array.IndexOf(Kill, tag) >= 0) {
                long size = (long)cnt * TypeSize(type);
                if (size <= 4) { for (int z = 0; z < 4; z++) s[e + 8 + z] = 0; }
                else { int off = t + U32(s, e + 8, le); for (long z = 0; z < size && off + z < s.Length; z++) s[off + z] = 0; }
                done++;
            }
        }
        return done;
    }
    static string Printable(byte[] b, int o, int n) {
        char[] c = new char[n]; for (int i = 0; i < n; i++) { byte x = b[o + i]; c[i] = (x >= 32 && x < 127) ? (char)x : '.'; }
        return new string(c).TrimEnd('.');
    }

    public static byte[] Clean(byte[] b) {
        if (b.Length < 4 || b[0] != 0xFF || b[1] != 0xD8) throw new Exception("not a JPEG");
        MemoryStream o = new MemoryStream(); o.WriteByte(0xFF); o.WriteByte(0xD8);
        List<string> dropped = new List<string>(); int blanked = 0; bool sawExif = false, sawImage = false;
        int i = 2;
        while (true) {
            if (i + 1 >= b.Length) throw new Exception("file ends before the photo does");
            if (b[i] != 0xFF) throw new Exception("unexpected data at byte " + i);
            int m = b[i + 1];
            if (m == 0xFF) { i++; continue; }
            if (m == 0xD9) { o.WriteByte(0xFF); o.WriteByte(0xD9); break; }
            if (i + 4 > b.Length) throw new Exception("truncated");
            int len = (b[i + 2] << 8) | b[i + 3], end = i + 2 + len;
            if (end > b.Length) throw new Exception("truncated segment");
            if (m >= 0xE0 && m <= 0xEF) {
                int idn = Math.Min(12, len - 2);
                string id = Printable(b, i + 4, idn);
                if (m == 0xE1 && id.StartsWith("Exif") && !sawExif) {
                    byte[] seg = new byte[end - i]; Buffer.BlockCopy(b, i, seg, 0, seg.Length);
                    int t = 10; bool le = seg[t] == 0x49;
                    blanked += BlankIfd(seg, t, t + U32(seg, t + 4, le), le, true);
                    o.Write(seg, 0, seg.Length); sawExif = true;
                } else if ((m == 0xE2 && id.StartsWith("ICC_PROFILE")) || (m == 0xE0 && id.StartsWith("JFIF"))) {
                    o.Write(b, i, end - i);
                } else {
                    dropped.Add("APP" + (m - 0xE0) + (id.Length > 0 ? " " + id : ""));
                }
                i = end; continue;
            }
            if (m == 0xFE) { dropped.Add("comment"); i = end; continue; }
            o.Write(b, i, end - i); i = end;
            if (m == 0xDA) {   // compressed image data, copied as-is up to the next real marker
                sawImage = true;
                int j = i;
                while (true) {
                    if (j + 1 >= b.Length) throw new Exception("no end-of-image marker");
                    if (b[j] == 0xFF) {
                        int n = b[j + 1];
                        if (n == 0x00 || (n >= 0xD0 && n <= 0xD7)) { j += 2; continue; }
                        if (n == 0xFF) { j++; continue; }
                        break;
                    }
                    j++;
                }
                o.Write(b, i, j - i); i = j;
            }
        }
        if (!sawImage) throw new Exception("no image data found");
        int tail = b.Length - (i + 2);
        Last = string.Format("blanked {0} ID field(s); removed {1}; removed {2:N0} bytes appended after the photo",
            blanked, dropped.Count == 0 ? "no extra blocks" : string.Join(", ", dropped.ToArray()), tail);
        return o.ToArray();
    }
}
'@
}

# ---------------------------------------------------------------- what to copy
$items = New-Object System.Collections.ArrayList
foreach ($r in (Import-Csv -LiteralPath $Matched)) {
    if ($r.Status -ne 'match') { continue }
    [void]$items.Add([pscustomobject]@{ Src = (Join-Path $PhoneDir $r.PhoneOriginal); PhotoId = ($r.iNatPhoto -split '/')[-1]; Obs = $r.iNatObs; Observation = $r.Observation; Day = $r.Day })
}
if (Test-Path -LiteralPath $Slender) {
    foreach ($r in (Import-Csv -LiteralPath $Slender)) {
        if ($r.Status -ne 'match') { continue }
        [void]$items.Add([pscustomobject]@{ Src = (Join-Path $Root $r.PhoneOriginal); PhotoId = ($r.iNatPhoto -split '/')[-1]; Obs = $r.iNatObs; Observation = 'Slender pholiota'; Day = '2026-11-04' })
    }
}
if (Test-Path -LiteralPath $Micro) {
    foreach ($r in (Import-Csv -LiteralPath $Micro)) {
        if ($r.Status -ne 'match' -or $r.iNatPhoto -notlike "http*") { continue }
        [void]$items.Add([pscustomobject]@{ Src = (Join-Path $Root $r.PhoneOriginal); PhotoId = ($r.iNatPhoto -split '/')[-1]; Obs = $r.iNatObs; Observation = $r.Observation; Day = $r.Day })
    }
}
# one copy per phone photo, even if it was used on several iNat photos/observations
$groups = @($items | Group-Object Src)
Write-Host "$($items.Count) matched iNat photos -> $($groups.Count) distinct phone originals."

$rows = New-Object System.Collections.ArrayList
$made = 0; $skipped = 0; $missing = 0; $failed = 0; $n = 0
foreach ($g in $groups) {
    $n++
    Write-Progress -Activity 'Scrubbing copies' -Status "$n of $($groups.Count)" -PercentComplete (100 * $n / $groups.Count)
    $first = $g.Group[0]
    $leaf = [IO.Path]::GetFileName($first.Src)
    $name = '{0}_{1}' -f $first.PhotoId, $leaf
    $dest = Join-Path $Out $name
    $note = ''
    if (Test-Path -LiteralPath $dest) { $skipped++; $note = 'already there (skipped)' }
    elseif (-not (Test-Path -LiteralPath $first.Src)) { $missing++; $note = 'ORIGINAL NOT FOUND'; $name = '' }
    else {
        try {
            $bytes = [IO.File]::ReadAllBytes($first.Src)
            $clean = [CommonsScrub]::Clean($bytes)
            [IO.File]::WriteAllBytes($dest, $clean)
            $made++; $note = [CommonsScrub]::Last
        } catch { $failed++; $note = 'FAILED: ' + $_.Exception.Message; $name = '' }
    }
    [void]$rows.Add([pscustomobject]@{
        File        = $name
        iNatPhotos  = (($g.Group | ForEach-Object { "https://www.inaturalist.org/photos/$($_.PhotoId)" }) -join ' ')
        iNatObs     = (($g.Group | ForEach-Object { $_.Obs } | Select-Object -Unique) -join ' ')
        Observation = (($g.Group | ForEach-Object { $_.Observation } | Select-Object -Unique) -join ' / ')
        Day         = $first.Day
        Original    = $first.Src
        Scrub       = $note
    })
}
Write-Progress -Activity 'Scrubbing copies' -Completed
@($rows) | Export-Csv -LiteralPath (Join-Path $Out 'manifest.csv') -NoTypeInformation -Encoding UTF8

Write-Host "`nMade $made cleaned copies in $Out"
if ($skipped) { Write-Host "$skipped already existed (left alone)." }
if ($missing) { Write-Host "$missing originals not found - is the drive connected? See manifest.csv." -ForegroundColor Yellow }
if ($failed)  { Write-Host "$failed couldn't be processed - see manifest.csv." -ForegroundColor Yellow }
Write-Host "Details per file: commons-upload\manifest.csv"
Read-Host 'Done. Press Enter to close'

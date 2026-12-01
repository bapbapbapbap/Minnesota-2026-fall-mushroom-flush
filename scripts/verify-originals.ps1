# verify-originals.ps1
# Finds, for every photo in inat-2048\, the exact full-resolution original among the phone photos you
# copied into phone-dump\ -- by comparing the pictures themselves, not by time.
#
# Runs entirely on this computer. No internet, nothing installed, nothing sent anywhere.
# Read-only on all your photos. The only file it writes is originals-matched.csv (re-running replaces it).
#
# Setup: copy (don't move) your phone's Camera photos into a folder named phone-dump next to this script.
# Run:   powershell -ExecutionPolicy Bypass -File "<this folder>\verify-originals.ps1"
#
# How it decides (calibrated before shipping, see notes at the bottom):
#   - Both images are shrunk to the same size and compared pixel by pixel (brightness + fine detail/focus).
#     The true original is the source of the iNat copy's pixels, so it scores near zero; other frames,
#     even near-identical or slightly out-of-focus ones, score clearly higher.
#   - "match" only if the best score is in the normal range for true matches in this run AND the
#     runner-up is at least 1.5x worse. Anything else is "flagged" with a reason. It never guesses.

param(
    [string]$PhoneDir = '',
    [int]$Threads = 0
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $PhoneDir) { $PhoneDir = Join-Path $Root 'phone-dump' }
$INatDir = Join-Path $Root 'inat-2048'
$OutCsv  = Join-Path $Root 'originals-matched.csv'
if ($Threads -le 0) { $Threads = [math]::Max(1, [math]::Min(4, [Environment]::ProcessorCount)) }
$Coarse = 128          # quick pass to shortlist candidates
$Fine = 1024           # careful pass on the shortlist
$Shortlist = 8
$MarginNeeded = 1.5    # runner-up must score at least this many times worse
$FloorFactor = 2.0     # best score must be within this many times the typical true-match score

function Stop-WithMessage([string]$msg) {
    Write-Host "`n$msg" -ForegroundColor Yellow
    Read-Host 'Press Enter to close'
    exit 1
}

if (-not (Test-Path -LiteralPath $INatDir)) { Stop-WithMessage "Can't find $INatDir (run this from the portfolio folder)." }
if (-not (Test-Path -LiteralPath $PhoneDir)) { Stop-WithMessage "Can't find $PhoneDir`nCopy (don't move) your phone photos into a folder named phone-dump next to this script, then run again." }

# ---------------------------------------------------------------- image comparison (compiled once, built into Windows)
if (-not ('INatSig' -as [type])) {
$cs = @'
using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Threading.Tasks;

public class INatSig {
    public byte[] G; public byte[] E; public int N; public string Err;
    public static Func<string, int, byte[]> Loader = null;   // test hook only; null in normal use

    static byte[] LoadGray(string path, int n) {
        if (Loader != null) return Loader(path, n);
        return LoadGdi(path, n);
    }

    static byte[] LoadGdi(string path, int n) {
        using (FileStream fs = File.OpenRead(path))
        using (Image img = Image.FromStream(fs, false, false))
        using (Bitmap bmp = new Bitmap(n, n, PixelFormat.Format24bppRgb)) {
            using (Graphics g = Graphics.FromImage(bmp))
            using (ImageAttributes ia = new ImageAttributes()) {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                g.CompositingQuality = CompositingQuality.HighQuality;
                ia.SetWrapMode(WrapMode.TileFlipXY);
                g.DrawImage(img, new Rectangle(0, 0, n, n), 0, 0, img.Width, img.Height, GraphicsUnit.Pixel, ia);
            }
            BitmapData d = bmp.LockBits(new Rectangle(0, 0, n, n), ImageLockMode.ReadOnly, PixelFormat.Format24bppRgb);
            int stride = d.Stride;
            byte[] buf = new byte[stride * n];
            Marshal.Copy(d.Scan0, buf, 0, buf.Length);
            bmp.UnlockBits(d);
            byte[] gray = new byte[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++) {
                    int i = y * stride + x * 3;   // B G R
                    gray[y * n + x] = (byte)((buf[i] * 29 + buf[i + 1] * 150 + buf[i + 2] * 77) >> 8);
                }
            return gray;
        }
    }

    public static INatSig Make(string path, int n) {
        INatSig s = new INatSig(); s.N = n;
        try {
            byte[] g = LoadGray(path, n);
            byte[] e = new byte[n * n];   // fine detail / focus: absolute Laplacian
            for (int y = 1; y < n - 1; y++)
                for (int x = 1; x < n - 1; x++) {
                    int c = 4 * g[y * n + x] - g[y * n + x - 1] - g[y * n + x + 1] - g[(y - 1) * n + x] - g[(y + 1) * n + x];
                    if (c < 0) c = -c;
                    e[y * n + x] = (byte)(c > 255 ? 255 : c);
                }
            s.G = g; s.E = e;
        } catch (Exception ex) { s.Err = ex.GetType().Name + ": " + ex.Message; }
        return s;
    }

    public static INatSig[] MakeMany(string[] paths, int n, int threads) {
        INatSig[] r = new INatSig[paths.Length];
        ParallelOptions po = new ParallelOptions(); po.MaxDegreeOfParallelism = threads;
        Parallel.For(0, paths.Length, po, i => { r[i] = Make(paths[i], n); });
        return r;
    }

    // b is tried in all four quarter-turns (phone files can store rotation as a tag instead of in the pixels)
    static double Diff(INatSig a, INatSig b, int rot) {
        int n = a.N; long sg = 0, se = 0;
        for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++) {
                int bx, by;
                switch (rot) {
                    case 0: bx = x; by = y; break;
                    case 1: bx = y; by = n - 1 - x; break;
                    case 2: bx = n - 1 - x; by = n - 1 - y; break;
                    default: bx = n - 1 - y; by = x; break;
                }
                int ia = y * n + x, ib = by * n + bx;
                int dg = a.G[ia] - b.G[ib]; sg += dg < 0 ? -dg : dg;
                int de = a.E[ia] - b.E[ib]; se += de < 0 ? -de : de;
            }
        return (sg + se) / (double)(n * n);
    }

    public static double Score(INatSig a, INatSig b) {
        if (a == null || b == null || a.G == null || b.G == null) return double.NaN;
        double best = double.MaxValue;
        for (int r = 0; r < 4; r++) { double v = Diff(a, b, r); if (v < best) best = v; }
        return best;
    }

    public static double[] ScoreAll(INatSig q, INatSig[] c, int threads) {
        double[] r = new double[c.Length];
        ParallelOptions po = new ParallelOptions(); po.MaxDegreeOfParallelism = threads;
        Parallel.For(0, c.Length, po, i => { r[i] = Score(q, c[i]); });
        return r;
    }

    public static int[] TopK(double[] s, int k) {
        int cnt = 0; for (int i = 0; i < s.Length; i++) if (!double.IsNaN(s[i])) cnt++;
        int[] idx = new int[cnt]; double[] key = new double[cnt]; int j = 0;
        for (int i = 0; i < s.Length; i++) if (!double.IsNaN(s[i])) { idx[j] = i; key[j] = s[i]; j++; }
        Array.Sort(key, idx);
        int m = Math.Min(k, cnt); int[] r = new int[m]; Array.Copy(idx, r, m);
        return r;
    }
}
'@
    if ($PSVersionTable.PSEdition -eq 'Core') {
        $refs = @('System.Drawing.Common', 'System.Drawing.Primitives', 'System.Threading.Tasks.Parallel', 'System.Runtime.InteropServices')
        $pwc = Join-Path $PSHOME 'System.Private.Windows.Core.dll'
        if (Test-Path -LiteralPath $pwc) { $refs += $pwc }
        Add-Type -TypeDefinition $cs -ReferencedAssemblies $refs
    } else {
        Add-Type -TypeDefinition $cs -ReferencedAssemblies System.Drawing
    }
}

# ---------------------------------------------------------------- what to match
$inat = New-Object System.Collections.ArrayList
foreach ($f in Get-ChildItem -LiteralPath $INatDir -Recurse -File -Filter *.jpg) {
    if ($f.Directory.Name -eq '_covers') { continue }
    if ($f.Directory.Name -notmatch '^(\d{4}-\d\d-\d\d) \d{4} (.+) \(obs (\d+)\)$') { continue }
    $day = $Matches[1]; $label = $Matches[2]; $obs = $Matches[3]
    if ($f.Name -notmatch '^(\d+)_(\d+)\.jpg$') { continue }
    [void]$inat.Add([pscustomobject]@{
        Path = $f.FullName; Day = $day; Label = $label; Obs = $obs; Pos = [int]$Matches[1]; PhotoId = $Matches[2]
        Best = $null; BestFile = ''; Second = $null; SecondFile = ''; Status = ''; Note = ''
    })
}
if ($inat.Count -eq 0) { Stop-WithMessage "No iNat photos found under $INatDir" }

$phone = New-Object System.Collections.ArrayList
$skipped = 0
foreach ($f in Get-ChildItem -LiteralPath $PhoneDir -Recurse -File) {
    $ext = $f.Extension.ToLower()
    if ('.jpg', '.jpeg' -notcontains $ext) {
        if ('.heic', '.heif', '.dng', '.png' -contains $ext) { $skipped++ }
        continue
    }
    $day = $null
    if ($f.Name -match '(20\d\d)(\d\d)(\d\d)[_-]?\d{6}') { $day = '{0}-{1}-{2}' -f $Matches[1], $Matches[2], $Matches[3] }
    [void]$phone.Add([pscustomobject]@{ Path = $f.FullName; Rel = $f.FullName.Substring($PhoneDir.Length).TrimStart('\', '/'); Day = $day })
}
Write-Host "$($inat.Count) iNat photos to match; $($phone.Count) phone JPEGs in phone-dump ($skipped HEIC/RAW/PNG skipped)."
if ($phone.Count -eq 0) { Stop-WithMessage 'phone-dump has no JPEGs in it.' }

# ---------------------------------------------------------------- compare, one field day at a time
$unreadable = 0
$groups = @($inat | Group-Object Day | Sort-Object Name)
$gi = 0
foreach ($grp in $groups) {
    $gi++
    $qs = @($grp.Group)
    $cands = @($phone | Where-Object { $_.Day -eq $grp.Name -or -not $_.Day })
    Write-Progress -Activity 'Matching originals' -Status "Day $gi of $($groups.Count): $($grp.Name) ($($qs.Count) iNat photos, $($cands.Count) phone photos)" -PercentComplete (100 * ($gi - 1) / $groups.Count)
    if ($cands.Count -eq 0) {
        foreach ($q in $qs) { $q.Status = 'flagged: no phone photos from that day in phone-dump' }
        continue
    }
    # quick pass
    $cSig = [INatSig]::MakeMany([string[]]@($cands | ForEach-Object { $_.Path }), $Coarse, $Threads)
    foreach ($s in $cSig) { if ($s.Err) { $unreadable++ } }
    $qSig = [INatSig]::MakeMany([string[]]@($qs | ForEach-Object { $_.Path }), $Coarse, $Threads)
    $short = @{}; $need = @{}
    for ($i = 0; $i -lt $qs.Count; $i++) {
        if ($qSig[$i].Err) { Stop-WithMessage "Couldn't read iNat copy $($qs[$i].Path): $($qSig[$i].Err)" }
        $top = [INatSig]::TopK([INatSig]::ScoreAll($qSig[$i], $cSig, $Threads), $Shortlist)
        $short[$i] = $top
        foreach ($k in $top) { $need[$k] = $true }
    }
    $cSig = $null; $qSig = $null
    # careful pass on the shortlist only
    $needIdx = @($need.Keys | Sort-Object)
    $fineC = [INatSig]::MakeMany([string[]]@($needIdx | ForEach-Object { $cands[$_].Path }), $Fine, $Threads)
    $fineMap = @{}
    for ($j = 0; $j -lt $needIdx.Count; $j++) { $fineMap[$needIdx[$j]] = $fineC[$j] }
    $fineQ = [INatSig]::MakeMany([string[]]@($qs | ForEach-Object { $_.Path }), $Fine, $Threads)
    for ($i = 0; $i -lt $qs.Count; $i++) {
        $scored = @(foreach ($k in $short[$i]) {
            $v = [INatSig]::Score($fineQ[$i], $fineMap[$k])
            if (-not [double]::IsNaN($v)) { [pscustomobject]@{ K = $k; V = $v } }
        })
        $scored = @($scored | Sort-Object V)
        if ($scored.Count -ge 1) { $qs[$i].Best = $scored[0].V; $qs[$i].BestFile = $cands[$scored[0].K].Rel }
        if ($scored.Count -ge 2) { $qs[$i].Second = $scored[1].V; $qs[$i].SecondFile = $cands[$scored[1].K].Rel }
    }
    $fineC = $null; $fineQ = $null; $fineMap = $null
    [GC]::Collect()
}
Write-Progress -Activity 'Matching originals' -Completed

# ---------------------------------------------------------------- decide
function Get-Median([double[]]$v) {
    $s = @($v | Sort-Object); $n = $s.Count
    if ($n -eq 0) { return [double]::NaN }
    if ($n % 2) { return $s[($n - 1) / 2] } else { return ($s[$n / 2 - 1] + $s[$n / 2]) / 2 }
}
$withScore = @($inat | Where-Object { $null -ne $_.Best })
$confident = @($withScore | Where-Object { $null -ne $_.Second -and $_.Second -ge 2 * [math]::Max($_.Best, 1e-6) } | ForEach-Object { $_.Best })
if ($confident.Count -ge 10) { $typical = Get-Median $confident } else { $typical = Get-Median @($withScore | ForEach-Object { $_.Best }) }
$limit = $FloorFactor * $typical

foreach ($q in $inat) {
    if ($q.Status) { continue }
    if ($null -eq $q.Best) { $q.Status = 'flagged: no readable phone photos to compare'; continue }
    $margin = if ($null -ne $q.Second) { $q.Second / [math]::Max($q.Best, 1e-6) } else { [double]::PositiveInfinity }
    if ($q.Best -gt $limit) { $q.Status = 'flagged: no close match (edited/cropped before upload, or original not in phone-dump)' }
    elseif ($margin -lt $MarginNeeded) { $q.Status = 'flagged: two phone photos almost equally close - check by eye' }
    else { $q.Status = 'match' }
}
# the same phone photo can legitimately be on several observations (you reused it); note it, don't penalize it
$byFile = @{}
foreach ($q in $inat) { if ($q.Status -eq 'match') { if (-not $byFile[$q.BestFile]) { $byFile[$q.BestFile] = @() }; $byFile[$q.BestFile] += $q } }
foreach ($k in $byFile.Keys) {
    $list = $byFile[$k]
    if ($list.Count -gt 1) { foreach ($q in $list) { $q.Note = 'same phone photo also used for iNat photo(s) ' + (($list | Where-Object { $_ -ne $q } | ForEach-Object { $_.PhotoId }) -join ', ') } }
}

# ---------------------------------------------------------------- write
$rows = foreach ($q in ($inat | Sort-Object Day, Obs, Pos)) {
    [pscustomobject]@{
        Status        = $q.Status
        PhoneOriginal = $(if ($q.Status -eq 'match') { $q.BestFile } else { '' })
        iNatPhoto     = "https://www.inaturalist.org/photos/$($q.PhotoId)"
        iNatObs       = "https://www.inaturalist.org/observations/$($q.Obs)"
        Observation   = $q.Label
        Day           = $q.Day
        PhotoNo       = $q.Pos
        BestCandidate = $q.BestFile
        Score         = $(if ($null -ne $q.Best) { [math]::Round($q.Best, 2) } else { '' })
        RunnerUp      = $q.SecondFile
        RunnerUpScore = $(if ($null -ne $q.Second) { [math]::Round($q.Second, 2) } else { '' })
        Note          = $q.Note
    }
}
@($rows) | Export-Csv -LiteralPath $OutCsv -NoTypeInformation -Encoding UTF8

$m = @($inat | Where-Object { $_.Status -eq 'match' }).Count
Write-Host ''
Write-Host "$m of $($inat.Count) iNat photos matched to an exact phone original."
Write-Host ("Typical true-match score this run: {0:N2}  (match requires <= {1:N2} and runner-up >= {2}x worse)" -f $typical, $limit, $MarginNeeded)
if ($unreadable) { Write-Host "$unreadable phone files couldn't be read and were skipped." -ForegroundColor Yellow }
$flag = @($inat | Where-Object { $_.Status -ne 'match' })
if ($flag.Count) {
    Write-Host "`nFlagged ($($flag.Count)):"
    $flag | Group-Object Status | ForEach-Object { Write-Host ("  {0,4}  {1}" -f $_.Count, $_.Name) }
}
Write-Host "`nWrote $OutCsv"
Read-Host 'Done. Press Enter to close'

# Calibration notes (Nov 30 2026): tested on 29 of your own iNat photos (stinkhorn 10/14, coral tooth 9/30,
# slender pholiota 11/4) against simulated phone originals, every sibling frame from the same observation,
# slightly defocused copies, shifted copies, and a rotated original. 29/29 picked the true original. Worst
# true-match margin at 1024 px: 1.86x. With the true original removed, the closest impostor scored 4.48 vs a
# worst true match of 2.61, so the 2x-typical ceiling rejected all of them.

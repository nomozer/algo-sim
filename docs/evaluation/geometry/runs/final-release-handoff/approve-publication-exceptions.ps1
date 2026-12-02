<#
.SYNOPSIS
  Owner-only: approve exactly the 12 scoped publication exceptions of run final-release-handoff (AGENTS.md §4).

.DESCRIPTION
  Default is a READ-ONLY dry run. With -Apply it flips owner_decision PENDING_OWNER_DECISION -> APPROVED_BY_USER for
  exactly the 12 (path, blob, sha256, PY_TRACEBACK) entries listed below, and nothing else.

  Preflight, all before any write (any failure => stop, file untouched):
    - the exceptions file parses; each of the 12 keys appears exactly once; no duplicate (path, blob) keys at all;
    - each entry's rules == [PY_TRACEBACK], sha256 == the pinned value, owner_decision == PENDING_OWNER_DECISION;
    - each blob is the blob at that path in the release HEAD (git rev-parse HEAD:<path>);
    - SHA-256 is recomputed from the RAW git object bytes (git cat-file blob, read as a byte stream) and must equal the pin.
  Write: only the 12 owner_decision values are replaced in the original text (formatting and every other entry kept),
  the result is parsed again and compared field by field with the original (only those 12 values may differ), written
  to a temp file next to the original and then moved over it.

  Agents never run this with -Apply on the real file. Run it from the repository (or WT3) root:
    pwsh -File docs/evaluation/geometry/runs/final-release-handoff/approve-publication-exceptions.ps1           # dry run
    pwsh -File docs/evaluation/geometry/runs/final-release-handoff/approve-publication-exceptions.ps1 -Apply    # owner
#>
param(
  [switch]$Apply,
  [string]$ExceptionsFile = 'docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json',
  [string]$Rev = 'HEAD'
)
$ErrorActionPreference = 'Stop'

$Pins = [ordered]@{
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-2/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-3/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-4/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-5/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-1/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-2/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-3/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-4/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-5/stderr.log|6d0f7e1eb6a9cd68f0ead443434b9d2ec292ad41' = 'c23dcfdc469e9fe8dbdd8ff71097dba7361d3456d5f0acf17286e938e6840fd2'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/receipts/full_t3_7f2291fc7.log|7695d497e9c32db3615ac1c300ab91ee09b240b6' = '3e38fd402129cba003b4a0b1b0d253c9f9c35ee4ab8b36fbb2fc75c4331c5e61'
  'docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/receipts/full_t3_7f2291fc7_INVALID_isolated_venv_deleted_mid_run.log|adc1a36e1f0d716027723cd58957ba2a6f64bf5a' = '2c95dbfd10e97268f1b63bf159d7879030e47bc8dc6dea0ab6ea7218765cdb27'
  'docs/evaluation/geometry/runs/optimized-engine-production-hardening/receipts/full_t3_176c70cda.log|4f7e019096048a945e13400f9037a932eeb94b31' = '0b316bd67b6cc796373716ced2f9eb82cc9fe302214a806254fa306d41920614'
}
$PENDING = 'PENDING_OWNER_DECISION'; $APPROVED = 'APPROVED_BY_USER'

function Get-RawBlobSha256([string]$blob) {
  $psi = [System.Diagnostics.ProcessStartInfo]::new('git', "cat-file blob $blob")
  $psi.RedirectStandardOutput = $true; $psi.UseShellExecute = $false
  $p = [System.Diagnostics.Process]::Start($psi)
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $hash = $sha.ComputeHash($p.StandardOutput.BaseStream)   # raw bytes, no decoding
  $p.WaitForExit()
  if ($p.ExitCode -ne 0) { throw "git cat-file failed for $blob" }
  -join ($hash | ForEach-Object { $_.ToString('x2') })
}

$fail = [System.Collections.Generic.List[string]]::new()
$text = [System.IO.File]::ReadAllText((Resolve-Path $ExceptionsFile))
$doc = $text | ConvertFrom-Json
$keys = $doc.entries | ForEach-Object { "$($_.path)|$($_.blob)" }
$dups = $keys | Group-Object | Where-Object Count -gt 1
if ($dups) { $fail.Add("duplicate keys: $($dups.Name -join ', ')") }

foreach ($k in $Pins.Keys) {
  $path, $blob = $k -split '\|'
  $pin = $Pins[$k]
  $e = @($doc.entries | Where-Object { $_.path -eq $path -and $_.blob -eq $blob })
  if ($e.Count -ne 1) { $fail.Add("$path : $($e.Count) entries (expected 1)"); continue }
  $e = $e[0]
  if ($e.sha256 -ne $pin) { $fail.Add("$path : sha256 in file != pin") }
  if (@($e.rules).Count -ne 1 -or $e.rules[0] -ne 'PY_TRACEBACK') { $fail.Add("$path : rules != [PY_TRACEBACK]") }
  if ($e.owner_decision -ne $PENDING) { $fail.Add("$path : owner_decision is '$($e.owner_decision)', expected $PENDING") }
  $headBlob = (git rev-parse "${Rev}:$path" 2>$null)
  if ($headBlob -ne $blob) { $fail.Add("$path : blob at $Rev is '$headBlob', expected $blob") }
  $raw = Get-RawBlobSha256 $blob
  if ($raw -ne $pin) { $fail.Add("$path : raw git blob sha256 $raw != pin") }
}

if ($fail.Count) { "PREFLIGHT FAILED ($($fail.Count)) - file not changed:"; $fail | ForEach-Object { "  $_" }; exit 1 }
"preflight OK: 12/12 entries (path, blob in $Rev, raw-blob sha256, rule, PENDING)"
if (-not $Apply) { 'dry run only (no -Apply): nothing written'; exit 0 }

# targeted text replacement: inside each entry's own JSON object only
$new = $text; $changed = 0
foreach ($k in $Pins.Keys) {
  $path = ($k -split '\|')[0]
  $start = $new.IndexOf('"path": "' + $path + '"')
  if ($start -lt 0) { "cannot locate $path in the text - file not changed"; exit 1 }
  $end = $new.IndexOf('"path": "', $start + 10); if ($end -lt 0) { $end = $new.Length }
  $seg = $new.Substring($start, $end - $start)
  $needle = '"owner_decision": "' + $PENDING + '"'
  if (([regex]::Matches($seg, [regex]::Escape($needle))).Count -ne 1) { "unexpected owner_decision layout for $path - file not changed"; exit 1 }
  $new = $new.Substring(0, $start) + $seg.Replace($needle, '"owner_decision": "' + $APPROVED + '"') + $new.Substring($end)
  $changed++
}
# verify: parse again, only the 12 owner_decision values differ
$after = $new | ConvertFrom-Json
if ($after.entries.Count -ne $doc.entries.Count) { 'entry count changed - file not changed'; exit 1 }
for ($i = 0; $i -lt $doc.entries.Count; $i++) {
  $a = $doc.entries[$i]; $b = $after.entries[$i]; $k = "$($a.path)|$($a.blob)"
  $ja = ($a | Select-Object * -ExcludeProperty owner_decision | ConvertTo-Json -Compress -Depth 10)
  $jb = ($b | Select-Object * -ExcludeProperty owner_decision | ConvertTo-Json -Compress -Depth 10)
  if ($ja -ne $jb) { "entry $i changed beyond owner_decision - file not changed"; exit 1 }
  $want = if ($Pins.Contains($k)) { $APPROVED } else { $a.owner_decision }
  if ($b.owner_decision -ne $want) { "entry $i owner_decision unexpected - file not changed"; exit 1 }
}
$full = (Resolve-Path $ExceptionsFile).Path
$tmp = "$full.tmp-approve"
[System.IO.File]::WriteAllText($tmp, $new, [System.Text.UTF8Encoding]::new($false))
Move-Item -Force $tmp $full
"approved $changed of 12; other entries unchanged"
"next: python backend/scripts/check_publication_safety.py --range origin/main..HEAD  (run from backend/: scripts/check_publication_safety.py)"

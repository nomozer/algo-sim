# Scoped publication exception proposal — 12 historical Session 2 logs

**Written for:** the owner, who alone can approve publication exceptions (`APPROVED_BY_USER` is never written by an agent
or a script; AGENTS.md §4).

## What is blocked

`check_publication_safety.py --range origin/main..HEAD` (the range a push of this branch would publish): 240
`PY_TRACEBACK` hits in 12 files, all historical evidence committed by Session 2 (`176c70cda`, `00fd025e8`) and brought in by
the merge `1a7d0d408`. No other rule fires. Files written by the last two runs have 0 hits (their logs were committed with
traceback frames redacted).

## Audit result (`HISTORICAL_LOG_PUBLICATION_SECURITY_AUDIT.json`)

No secret, API key, token, credential, e-mail, account name, database URL, session cookie, deployment host or learner
data. The content is raw tracebacks plus developer paths whose account name was already redacted to `<user>`. Risk LOW.
No credential needs rotating.

## Scope of the exception

Exactly these 12 (path, blob SHA-1, SHA-256, rule `PY_TRACEBACK`) entries, already written to
`docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json` with
`owner_decision = PENDING_OWNER_DECISION`. Changing one byte of a file (a new blob) or copying it elsewhere is not covered.
No directory is whitelisted; the scanner keeps running on everything else.

## Owner command (PowerShell; approves only these 12 entries and only if the content hash still matches)

```powershell
$f = 'D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery\docs\evaluation\geometry\runs\publication-safety-remediation\publication_exceptions.json'
uns\publication-safety-remediation\publication_exceptions.json'
$ok = @{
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
$d = Get-Content $f -Raw -Encoding utf8 | ConvertFrom-Json
$n = 0
foreach ($e in $d.entries) {
  $k = "$($e.path)|$($e.blob)"
  if ($ok.ContainsKey($k) -and $ok[$k] -eq $e.sha256 -and $e.owner_decision -eq 'PENDING_OWNER_DECISION') { $e.owner_decision = 'APPROVED_BY_USER'; $n++ }
}
$d | ConvertTo-Json -Depth 10 | Set-Content $f -Encoding utf8
"approved $n of 12"
```

Then, from `backend/`: `python scripts/check_publication_safety.py --range origin/main..HEAD` should end with
`verdict=PASS` (or report what is still blocked), and the owner commits the exceptions file.

If the owner prefers not to publish these logs: keep the branch local (no push) — deleting them in a new commit would not
remove them from the published history.

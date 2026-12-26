# Offline demo for the portfolio: unit tests, offline reference pages, and their checks. No model calls.
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Force -Path out, logs | Out-Null

Write-Host '== 1. unit tests (static checks, set definitions, browser checks in Microsoft Edge) =='
py -3 -m unittest discover -s tests -t . -v *> logs\test-output.txt
$testExit = $LASTEXITCODE
Select-String -LiteralPath logs\test-output.txt -Pattern '^Ran |^OK|^FAILED' | ForEach-Object { $_.Line }
if ($testExit -ne 0) { Write-Host 'Tests failed. Stopping.'; exit 1 }

Write-Host '== 2. offline reference pages (code-built, not model output) and checks =='
$checkExit = 0
foreach ($s in 'set_01', 'set_02', 'set_03', 'set_04') {
  py -3 -m portfolio_gen build --set $s --out "out\reference\$s.html"
  py -3 -m portfolio_gen check --set $s --html "out\reference\$s.html" --shots out\reference\shots --report "out\reference\$s.report.json"
  if ($LASTEXITCODE -ne 0) { $checkExit = 1 }
}
exit $checkExit

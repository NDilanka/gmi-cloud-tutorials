# Offline demo: unit tests, the golden cases, the saved replies replayed through the same checks, and the same replies re-scored with the ASCII rule.
# No network and no credentials. It writes only under out\.
Set-Location -LiteralPath $PSScriptRoot
py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m plant_check golden --out out\golden
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m plant_check replay --out out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Output "--- ascii rule: the same saved replies, re-scored"
py -3 -m plant_check rescore --rule ascii --out out\rescore-ascii
exit $LASTEXITCODE

# Offline demo: unit tests, the blinding check, the replay of saved answers and judgments, and the counts.
# No network and no credentials. It writes only under out\.
Set-Location -LiteralPath $PSScriptRoot
py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m self_judges blinding --out out\blinding.json
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m self_judges replay --out out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m self_judges analyze --judgments out\judgments.json --out out\counts.json
exit $LASTEXITCODE

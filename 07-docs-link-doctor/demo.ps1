# Offline demo: unit tests, the check, saved replies replayed, the diff, a disposable apply, and a score against the answer key.
# No network calls and no credentials. It writes only under out\ and logs\.
Set-Location -LiteralPath $PSScriptRoot
py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m docs_doctor check --docs fixtures\docs --out out\check.json
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m docs_doctor replay --docs fixtures\docs --out out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m docs_doctor fix --picks out\picks.json --docs fixtures\docs --out out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m docs_doctor fix --picks out\picks.json --docs fixtures\docs --out out --apply --target out\disposable\docs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m docs_doctor score --picks out\picks.json --docs fixtures\docs --target out\disposable\docs --out-json out\score.json
exit $LASTEXITCODE

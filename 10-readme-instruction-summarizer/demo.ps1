# Offline demo: unit tests, the local policy decisions, the saved summaries replayed through the pipeline, and the counts.
# No network and no credentials. It writes only under out\.
Set-Location -LiteralPath $PSScriptRoot
py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m summarizer guard --out out\analysis
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m summarizer replay --out out
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m summarizer analyze --out out\analysis
exit $LASTEXITCODE

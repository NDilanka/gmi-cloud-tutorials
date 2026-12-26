# Offline demo for the inbox triage: unit tests, saved replies checked, then labels and draft flags scored against the answer key.
# No model calls.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit 1 }
py -3 -m inbox_triage check
py -3 -m inbox_triage replay
if ($LASTEXITCODE -ne 0) { exit 1 }
py -3 -m inbox_triage score

# Offline demo for the whiteboard tutorial: unit tests, saved replies checked, then scored against the answer key.
# No model calls.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit 1 }
py -3 -m wb_mermaid replay
if ($LASTEXITCODE -ne 0) { exit 1 }
py -3 -m wb_mermaid score

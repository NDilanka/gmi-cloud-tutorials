# Offline demo for the thumbnail revision check: unit tests, synthetic pairs, pixel diff, saved replies and scoring.
# No model calls.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit 1 }
py -3 -m thumb_check pairs
py -3 -m thumb_check diff
py -3 -m thumb_check replay
py -3 -m thumb_check score

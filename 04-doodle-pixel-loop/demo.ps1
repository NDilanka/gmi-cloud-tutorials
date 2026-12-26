# Offline demo for the pixel loop: unit tests, local preview, render from the saved synthetic reply, and local leg correction.
# No model calls.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

py -3 -m unittest discover -s tests -t . -v
if ($LASTEXITCODE -ne 0) { exit 1 }
py -3 -m doodle_loop offline
py -3 -m doodle_loop render
py -3 -m doodle_loop correct

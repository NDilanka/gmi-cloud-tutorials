# Offline demo: unit tests, saved-reply replay, answer-key check and the reject demo.
# No network calls and no model calls.
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Force -Path out, logs | Out-Null

Write-Host '== 1. tests =='
py -3 -m unittest discover -s tests -t . -v 2>&1 | Tee-Object -FilePath logs\test-output.txt
if ($LASTEXITCODE -ne 0) { Write-Host 'Tests failed. Stopping.'; exit 1 }

Write-Host '== 2. replay six receipts into CSV rows (saved replies, no model call) =='
py -3 -m receipt_csv run --input fixtures\receipts --replies fixtures\replies --out out\receipts.csv --log logs\run-replay.log
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host '== 3. check the CSV against the answer key =='
py -3 -m receipt_csv check --truth fixtures\truth.json --csv out\receipts.csv --log logs\check.log
$checkExit = $LASTEXITCODE

Write-Host '== 4. run the bad replies through the same checks =='
py -3 -m receipt_csv reject-demo --dir fixtures\bad_replies --out out\bad_pass.csv --log logs\reject-demo.log

Write-Host '== out\receipts.csv =='
Get-Content -LiteralPath out\receipts.csv
exit $checkExit

Set-Location $PSScriptRoot
if ($args.Count -eq 0) { $args = @('serve') }
& .\.venv\Scripts\python.exe -m aethermathstudio @args
exit $LASTEXITCODE

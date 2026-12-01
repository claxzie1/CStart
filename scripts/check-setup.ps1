$cmake = Get-Command cmake -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $cmake) {
    [Console]::Error.WriteLine('CMake was not found on PATH. Install CMake 3.24 or newer and reopen your terminal.')
    exit 1
}

& $cmake.Source -P (Join-Path $PSScriptRoot 'check-setup.cmake')
exit $LASTEXITCODE

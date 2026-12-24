@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "VERSION=0.14.0"
set "UV=.thu-days\uv-%VERSION%.exe"
set "PY=.thu-days\venv\Scripts\python.exe"
if exist "%UV%" goto ready
where uv.exe >nul 2>&1
if not errorlevel 1 (
    set "UV=uv.exe"
    goto ready
)

echo Downloading uv for first use...
set "ARCH=x86_64"
set "SHA=4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f"
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" (
    set "ARCH=aarch64"
    set "SHA=8499027486706f43a068b484e8ff22cc2eafe84d9207da46de848832544ff404"
)
set "URL=https://github.com/astral-sh/uv/releases/download/%VERSION%/uv-%ARCH%-pc-windows-msvc.zip"
powershell.exe -NoProfile -Command ^
    "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
    "$tmp=New-Item -ItemType Directory -Path (Join-Path '.thu-days' ([guid]::NewGuid().ToString())) -Force;" ^
    "try {" ^
    "  $zip=Join-Path $tmp.FullName 'uv.zip';" ^
    "  Invoke-WebRequest -UseBasicParsing -Uri $env:URL -OutFile $zip;" ^
    "  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -ne $env:SHA) { throw 'uv checksum mismatch' };" ^
    "  Expand-Archive -LiteralPath $zip -DestinationPath $tmp.FullName -Force;" ^
    "  Move-Item -LiteralPath (Join-Path $tmp.FullName 'uv.exe') -Destination $env:UV;" ^
    "} finally { Remove-Item -LiteralPath $tmp.FullName -Recurse -Force }"
if errorlevel 1 exit /b 1

:ready
if not exist "%PY%" (
    echo Preparing Python 3.12...
    "%UV%" venv --python 3.12 .thu-days\venv || exit /b 1
)
"%UV%" pip install --python "%PY%" -r requirements.txt || exit /b 1
"%PY%" run.py --open
exit /b %errorlevel%

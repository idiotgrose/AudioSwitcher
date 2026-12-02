param(
  [string]$Python = (Join-Path $PSScriptRoot ".venv\Scripts\python.exe")
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$numberFile = Join-Path $root "build_number.txt"

if (-not (Test-Path -LiteralPath $Python)) {
  throw "Python executable not found: $Python"
}

$previousText = (Get-Content -LiteralPath $numberFile -Raw).Trim()
$previousNumber = 0
if (-not [int]::TryParse($previousText, [ref]$previousNumber)) {
  throw "build_number.txt must contain a whole number."
}

$nextNumber = $previousNumber + 1
Set-Content -LiteralPath $numberFile -Value $nextNumber -NoNewline -Encoding ascii

Push-Location $root
try {
  try {
    & $Python -m PyInstaller `
      --noconfirm `
      --clean `
      --onefile `
      --windowed `
      --name AudioSwitcher `
      --icon headphones.ico `
      --add-data "headphones.ico;." `
      --add-data "build_number.txt;." `
      --collect-all pycaw `
      --collect-all comtypes `
      app.py

    if ($LASTEXITCODE -ne 0) {
      throw "PyInstaller failed with exit code $LASTEXITCODE."
    }
  } catch {
    Set-Content -LiteralPath $numberFile -Value $previousNumber -NoNewline -Encoding ascii
    throw
  }
} finally {
  Pop-Location
}

Write-Host "Built dist\AudioSwitcher.exe with build number $nextNumber."

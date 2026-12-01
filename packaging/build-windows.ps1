param([Parameter(Mandatory=$true)][string]$InnoCompiler)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -m PyInstaller --noconfirm --clean packaging/MyHR.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
& $InnoCompiler packaging/MyHR.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed' }

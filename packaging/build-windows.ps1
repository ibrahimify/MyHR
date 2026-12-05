param([Parameter(Mandatory=$true)][string]$InnoCompiler, [string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
& $Python -m PyInstaller --noconfirm --clean --distpath dist/thesis-1.0.1 --workpath build/thesis-1.0.1 packaging/MyHR.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
& $InnoCompiler packaging/MyHR.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed' }

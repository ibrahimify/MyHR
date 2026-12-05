param([Parameter(Mandatory=$true)][string]$InnoCompiler, [string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
& $Python packaging/generate_brand_assets.py
if ($LASTEXITCODE -ne 0) { throw 'Brand asset generation failed' }
& $Python -m PyInstaller --noconfirm --clean --distpath dist/thesis-1.0.2 --workpath build/thesis-1.0.2 packaging/MyHR.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
& $InnoCompiler packaging/MyHR.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed' }

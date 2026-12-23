param([string]$Python = "python", [string]$Work = "$env:TEMP\Claytype-build")
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
& $Python -m PyInstaller --clean --noconfirm --onefile --windowed --name Claytype --icon "$PSScriptRoot\claytype.ico" --workpath "$Work\work" --specpath $Work --distpath "$PSScriptRoot\release" "$PSScriptRoot\claytype.py"
exit $LASTEXITCODE

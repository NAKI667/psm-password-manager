param([switch]$Demo)
$ErrorActionPreference = 'Stop'
python -m pip install pyinstaller
if ($LASTEXITCODE) { throw 'PyInstaller installation failed' }
$options = if ($Demo) { @('--demo') } else { @('--folder') }
python "$PSScriptRoot/build_windows.py" @options
if ($LASTEXITCODE) { throw 'PSM build failed' }
if (!$Demo) {
    python "$PSScriptRoot/build_windows.py"
    if ($LASTEXITCODE) { throw 'Portable build failed' }
}

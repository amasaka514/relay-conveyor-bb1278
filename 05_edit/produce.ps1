param(
    [string]$Blender='E:/tools/blender-5.0.0-windows-x64/blender.exe',
    [string]$FFmpeg='D:/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe'
)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
foreach ($folder in '03_cache','04_render','07_output','08_preview') {
    New-Item -ItemType Directory -Force $folder | Out-Null
}
& $Blender -b --factory-startup --python-exit-code 1 --python 01_project/build.py -- --render
if ($LASTEXITCODE -ne 0) {throw 'Production render failed'}
& $Blender -b --factory-startup --python-exit-code 1 --python 01_project/build.py -- --reuse --proof
if ($LASTEXITCODE -ne 0) {throw 'Proof render failed'}
& ./05_edit/assemble.ps1 -FFmpeg $FFmpeg

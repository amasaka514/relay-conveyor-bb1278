param(
    [string]$FFmpeg = 'D:/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe'
)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$probe=Join-Path (Split-Path $FFmpeg) 'ffprobe.exe'
function Invoke-Encoder {
    & $FFmpeg -nostdin -hide_banner -loglevel error -y @args
    if ($LASTEXITCODE -ne 0) {throw "FFmpeg exit $LASTEXITCODE"}
}
$source=@()
$frames=0
foreach ($shot in 'S01','S02','S03') {
    $first,$middle,$last=switch($shot) {
        'S01' {1,36,72}
        'S02' {1,168,336}
        'S03' {320,355,391}
    }
    $n=$last-$first+1
    $dir="04_render/$shot"
    if ((Get-ChildItem "$dir/*.png").Count -ne $n) {throw "Incorrect count in $dir"}
    foreach ($num in $first..$last) {
        $file=Get-Item ('{0}/{1:D4}.png' -f $dir,$num)
        $stream=$file.OpenRead()
        try {
            $buf=New-Object byte[] 26
            if ($stream.Read($buf,0,26) -ne 26 -or [BitConverter]::ToString($buf,16,10) -ne '00-00-07-80-00-00-04-38-10-02') {throw "Invalid PNG $file"}
        } finally {$stream.Dispose()}
        $frames++
    }
    $argsIn=@('-framerate','24','-start_number',$first,'-i',"$dir/%04d.png")
    $source+=$argsIn
    Invoke-Encoder @argsIn -vf 'scale=960:540:out_color_matrix=bt709,format=yuv420p' '-c:v' libx264 '-b:v' 850k -preset fast -movflags +faststart -colorspace bt709 "08_preview/$shot.mp4"
    $pics=@()
    foreach ($num in $first,$middle,$last) {$pics+=@('-i',('{0}/{1:D4}.png' -f $dir,$num))}
    Invoke-Encoder @pics -filter_complex '[0]scale=640:360[a];[1]scale=640:360[b];[2]scale=640:360[c];[a][b][c]hstack=inputs=3,format=rgb24' '-frames:v' 1 -update 1 "08_preview/${shot}_sheet.png"
    Invoke-Encoder -i ('{0}/{1:D4}.png' -f $dir,$middle) -i "08_preview/${shot}_$middle.png" -filter_complex '[0]scale=960:540[a];[1]scale=960:540[b];[a][b]hstack,format=rgb24' '-frames:v' 1 -update 1 "08_preview/${shot}_compare.png"
}
Invoke-Encoder -i 08_preview/S01_sheet.png -i 08_preview/S02_sheet.png -i 08_preview/S03_sheet.png -filter_complex 'vstack=inputs=3' '-frames:v' 1 -update 1 07_output/Contact.png
Invoke-Encoder @source -filter_complex '[0:v][1:v][2:v]concat=n=3:v=1:a=0,scale=1920:1080:out_color_matrix=bt709,format=yuv420p' -r 24 '-c:v' libx264 -preset medium -crf 16 -colorspace bt709 -movflags +faststart 07_output/Relay.mp4
$report=& $probe -v error -count_frames -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,avg_frame_rate,duration,nb_frames,nb_read_frames -of json 07_output/Relay.mp4
$report | Set-Content 07_output/ffprobe.json -Encoding utf8
$v=($report | ConvertFrom-Json).streams[0]
if ($v.nb_read_frames -ne $frames -or $v.avg_frame_rate -ne '24/1' -or $v.width -ne 1920 -or $v.height -ne 1080 -or $v.codec_name -ne 'h264') {throw 'Master validation failed'}
$report


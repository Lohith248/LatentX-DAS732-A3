# Open the built deck in PowerPoint, save it with the fonts embedded, render 1920x1080 PNGs and export the PDF.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$raw = Join-Path $here 'LatentX_A3_video_final_raw.pptx'
$final = Join-Path $here 'LatentX_A3_video_final.pptx'
$pdf = Join-Path $here 'LatentX_A3_video_final.pdf'
$out = New-Item -ItemType Directory -Path (Join-Path $here 'rendered') -Force
$app = New-Object -ComObject PowerPoint.Application
$p = $null
try {
    $p = $app.Presentations.Open($raw, -1, 0, 0)
    $p.SaveAs($final, 24, -1)          # ppSaveAsOpenXMLPresentation, EmbedTrueTypeFonts = msoTrue
    foreach ($s in $p.Slides) { $s.Export((Join-Path $out.FullName ('slide-{0:D2}.png' -f $s.SlideIndex)), 'PNG', 1920, 1080) }
    $p.SaveCopyAs($pdf, 32)            # ppSaveAsPDF
    $names = @(); foreach ($f in $p.Fonts) { $names += "$($f.Name) embedded=$($f.Embedded)" }
    "fonts: " + ($names -join '; ')
    "slides: $($p.Slides.Count)"
}
finally {
    if ($p) { $p.Close() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}

if (Get-Process POWERPNT -ErrorAction SilentlyContinue) { "PowerPoint already running - skip"; exit }
$src = "C:\Users\seoye\AppData\Local\Temp\claude\s\708465111075\scratchpad\deck2\talk.pptx"
$out = "C:\Users\seoye\AppData\Local\Temp\claude\s\708465111075\scratchpad\deck2\render"
New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem $out -Filter *.png | Remove-Item -Confirm:$false
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open($src, $true, $false, $false)
$i = 1
foreach ($s in $p.Slides) { $s.Export((Join-Path $out ("slide-{0:D2}.png" -f $i)), "PNG", 1600, 900); $i++ }
$p.Close(); $app.Quit()
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($app) | Out-Null
"exported $($i-1)"

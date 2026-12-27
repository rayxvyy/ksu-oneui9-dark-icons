Add-Type -AssemblyName System.Drawing

$root = "C:\Users\Nafay\.gemini\antigravity\scratch\ksu-oneui9-dark-icons"
$metaXml = "C:\Users\Nafay\.gemini\antigravity\brain\4ef7b019-f797-47bd-95de-0c1860a8cd73\.system_generated\steps\324\output.txt"
$sysPath = Join-Path $root "figma_raw\system_icons_4x.png"
$tplPath = Join-Path $root "figma_raw\custom_templates_4x.png"

$outLight = Join-Path $root "figma_icons\ios27_light"
$outDark  = Join-Path $root "figma_icons\ios27_dark"
$outTpl   = Join-Path $root "figma_icons\templates"

New-Item -ItemType Directory -Force -Path $outLight, $outDark, $outTpl | Out-Null

function Save-CroppedPng($srcBitmap, [int]$x, [int]$y, [int]$w, [int]$h, [int]$dstSize, [string]$outFile) {
    $dst = New-Object System.Drawing.Bitmap($dstSize, $dstSize, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($dst)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $srcRect = New-Object System.Drawing.Rectangle($x, $y, $w, $h)
    $dstRect = New-Object System.Drawing.Rectangle(0, 0, $dstSize, $dstSize)
    $g.DrawImage($srcBitmap, $dstRect, $srcRect, [System.Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $dst.Save($outFile, [System.Drawing.Imaging.ImageFormat]::Png)
    $dst.Dispose()
}

$sysBmp = [System.Drawing.Bitmap]::FromFile($sysPath)
$tplBmp = [System.Drawing.Bitmap]::FromFile($tplPath)

$scaleX = $sysBmp.Width / 3868.0
$scaleY = $sysBmp.Height / 190.0
Write-Host ("System sheet: {0}x{1} (scale {2:N2}x{3:N2})" -f $sysBmp.Width, $sysBmp.Height, $scaleX, $scaleY)
Write-Host ("Template sheet: {0}x{1}" -f $tplBmp.Width, $tplBmp.Height)

$xmlText = Get-Content -Raw -Encoding UTF8 $metaXml
$regex = [regex]'<symbol id="[^"]+" name="Icon=([^",]+), Mode=(Default|Dark)" x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"'
$matches = $regex.Matches($xmlText)

$lightCount = 0
$darkCount = 0

foreach ($m in $matches) {
    $iconName = $m.Groups[1].Value
    $mode = $m.Groups[2].Value
    $x = [int][Math]::Round([int]$m.Groups[3].Value * $scaleX)
    $y = [int][Math]::Round([int]$m.Groups[4].Value * $scaleY)
    $w = [int][Math]::Round([int]$m.Groups[5].Value * $scaleX)
    $h = [int][Math]::Round([int]$m.Groups[6].Value * $scaleY)
    $slug = ($iconName.ToLower() -replace '[^a-z0-9]+', '_').Trim('_')

    if ($mode -eq "Default") {
        Save-CroppedPng $sysBmp $x $y $w $h 256 (Join-Path $outLight "$slug.png")
        $lightCount++
    } else {
        Save-CroppedPng $sysBmp $x $y $w $h 256 (Join-Path $outDark "$slug.png")
        $darkCount++
    }
}

# Slice Light & Dark Liquid Glass blank templates
$tx = $tplBmp.Width / 100.0
$ty = $tplBmp.Height / 190.0
Save-CroppedPng $tplBmp ([int][Math]::Round(20*$tx)) ([int][Math]::Round(20*$ty)) ([int][Math]::Round(66*$tx)) ([int][Math]::Round(66*$ty)) 256 (Join-Path $outTpl "ios27_light_template.png")
Save-CroppedPng $tplBmp ([int][Math]::Round(20*$tx)) ([int][Math]::Round(100*$ty)) ([int][Math]::Round(66*$tx)) ([int][Math]::Round(66*$ty)) 256 (Join-Path $outTpl "ios27_dark_template.png")

$sysBmp.Dispose()
$tplBmp.Dispose()

# Create preview comparison sheet (Light row vs Dark row)
$samples = @("phone","messages","camera","photos","settings","safari","calendar","clock","calculator","files","notes","weather","app_store","music","health","maps","mail","contacts")
$cell = 96; $pad = 16; $cols = 9
$pw = $cols * ($cell + $pad) + $pad
$ph = 4 * ($cell + $pad) + 70
$sheet = New-Object System.Drawing.Bitmap($pw, $ph, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$g = [System.Drawing.Graphics]::FromImage($sheet)
$g.Clear([System.Drawing.Color]::FromArgb(255, 18, 20, 26))
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic

for ($i = 0; $i -lt $samples.Length; $i++) {
    $slug = $samples[$i]
    $col = $i % $cols
    $block = [int][Math]::Floor($i / $cols)
    $dx = $pad + $col * ($cell + $pad)
    $dyL = 20 + $block * (2 * ($cell + $pad) + 24)
    $dyD = $dyL + $cell + $pad

    $pL = Join-Path $outLight "$slug.png"
    $pD = Join-Path $outDark "$slug.png"
    if (Test-Path $pL) {
        $im = [System.Drawing.Bitmap]::FromFile($pL)
        $g.DrawImage($im, $dx, $dyL, $cell, $cell)
        $im.Dispose()
    }
    if (Test-Path $pD) {
        $im = [System.Drawing.Bitmap]::FromFile($pD)
        $g.DrawImage($im, $dx, $dyD, $cell, $cell)
        $im.Dispose()
    }
}
$g.Dispose()
$previewPath = Join-Path $root "figma_icons\preview_light_vs_dark.png"
$sheet.Save($previewPath, [System.Drawing.Imaging.ImageFormat]::Png)
$sheet.Dispose()

Write-Host "Sliced $lightCount Light icons, $darkCount Dark icons, and 2 Liquid Glass templates!"
Write-Host "Preview saved: $previewPath"

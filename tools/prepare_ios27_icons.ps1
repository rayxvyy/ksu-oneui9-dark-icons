Add-Type -AssemblyName System.Drawing

$root = "C:\Users\Nafay\.gemini\antigravity\scratch\ksu-oneui9-dark-icons"
$inLight = Join-Path $root "figma_icons\ios27_light"
$inDark  = Join-Path $root "figma_icons\ios27_dark"
$inTpl   = Join-Path $root "figma_icons\templates"

$dstLight = Join-Path $root "custom_icons\ios27_light"
$dstDark  = Join-Path $root "custom_icons\ios27_dark"
$dstTpl   = Join-Path $root "custom_icons\templates"

New-Item -ItemType Directory -Force -Path $dstLight, $dstDark, $dstTpl | Out-Null

# Apply a clean iOS superellipse/rounded-rect alpha mask so outer Figma canvas corners are 100% transparent
function Save-MaskedIcon([string]$srcFile, [string]$dstFile) {
    $src = [System.Drawing.Bitmap]::FromFile($srcFile)
    $w = $src.Width; $h = $src.Height
    $dst = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($dst)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.Clear([System.Drawing.Color]::Transparent)

    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $r = [float]($w * 0.225) # Authentic iOS icon corner radius (~22.5%)
    $d = $r * 2.0
    $m = 2.0
    $path.AddArc($m, $m, $d, $d, 180, 90)
    $path.AddArc($w - $m - $d, $m, $d, $d, 270, 90)
    $path.AddArc($w - $m - $d, $h - $m - $d, $d, $d, 0, 90)
    $path.AddArc($m, $h - $m - $d, $d, $d, 90, 90)
    $path.CloseFigure()

    $g.SetClip($path)
    $g.DrawImage($src, 0, 0, $w, $h)
    $g.Dispose()
    $path.Dispose()
    $src.Dispose()

    $dst.Save($dstFile, [System.Drawing.Imaging.ImageFormat]::Png)
    $dst.Dispose()
}

# Map Figma iOS 27 slugs -> Android / Samsung One UI 9 package names
$pkgMap = @{
    "phone"        = @("com.samsung.android.dialer", "com.google.android.dialer")
    "messages"     = @("com.samsung.android.messaging", "com.google.android.apps.messaging")
    "contacts"     = @("com.samsung.android.app.contacts", "com.google.android.contacts")
    "camera"       = @("com.sec.android.app.camera")
    "photos"       = @("com.sec.android.gallery3d", "com.google.android.apps.photos")
    "settings"     = @("com.android.settings")
    "clock"        = @("com.sec.android.app.clockpackage", "com.google.android.deskclock")
    "calendar"     = @("com.samsung.android.calendar", "com.google.android.calendar")
    "calculator"   = @("com.sec.android.app.popupcalculator", "com.google.android.calculator")
    "files"        = @("com.sec.android.app.myfiles", "com.google.android.apps.nbu.files")
    "safari"       = @("com.sec.android.app.sbrowser")
    "notes"        = @("com.samsung.android.app.notes", "com.google.android.keep")
    "weather"      = @("com.sec.android.daemonapp")
    "app_store"    = @("com.sec.android.app.samsungapps")
    "music"        = @("com.sec.android.app.music")
    "health"       = @("com.sec.android.app.shealth")
    "maps"         = @("com.google.android.apps.maps")
    "mail"         = @("com.samsung.android.email.provider", "com.google.android.gm")
    "wallet"       = @("com.samsung.android.spay", "com.google.android.apps.walletnfcrel")
    "voice_memos"  = @("com.sec.android.app.voicenote")
    "reminders"    = @("com.samsung.android.app.reminder")
    "watch"        = @("com.samsung.android.app.watchmanager")
    "tips"         = @("com.samsung.android.app.tips")
    "translate"    = @("com.google.android.apps.translate")
    "home"         = @("com.samsung.android.oneconnect")
    "games"        = @("com.samsung.android.game.gamehome")
    "find_my"      = @("com.samsung.android.fmm")
    "passwords"    = @("com.samsung.android.samsungpass")
    "tv"           = @("com.samsung.android.tvplus")
    "books"        = @("com.google.android.apps.books")
    "podcasts"     = @("com.google.android.apps.podcasts")
    "news"         = @("com.google.android.apps.magazines")
}

$mappedLight = 0
$mappedDark = 0

foreach ($slug in $pkgMap.Keys) {
    $srcL = Join-Path $inLight "$slug.png"
    $srcD = Join-Path $inDark "$slug.png"
    foreach ($pkg in $pkgMap[$slug]) {
        if (Test-Path $srcL) {
            Save-MaskedIcon $srcL (Join-Path $dstLight "$pkg.png")
            $mappedLight++
        }
        if (Test-Path $srcD) {
            Save-MaskedIcon $srcD (Join-Path $dstDark "$pkg.png")
            $mappedDark++
        }
    }
}

# Mask both blank Liquid Glass templates too
Save-MaskedIcon (Join-Path $inTpl "ios27_light_template.png") (Join-Path $dstTpl "ios27_light_template.png")
Save-MaskedIcon (Join-Path $inTpl "ios27_dark_template.png")  (Join-Path $dstTpl "ios27_dark_template.png")

Write-Host "Masked & mapped $mappedLight iOS 27 Light PNGs, $mappedDark iOS 27 Dark PNGs, and 2 Liquid Glass templates!"

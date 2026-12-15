# Render original vector geometry through WPF; native ribbon consumes BMP.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationCore,PresentationFramework,WindowsBase
$out=Join-Path $PSScriptRoot 'build\research\icons'
New-Item -ItemType Directory -Force $out | Out-Null
$icons=@{
    30002=@(
        @('M 5,3 L 19,3 L 25,9 L 25,28 L 5,28 Z','#EAF2FC','#3473B4'),
        @('M 19,3 L 19,9 L 25,9','#FFFFFF','#3473B4'),
        @('M 9,13 L 19,13 M 9,17 L 16,17','Transparent','#3473B4'),
        @('M 13,24 L 14,20 L 26,8 L 30,12 L 18,24 Z','#F7BA49','#95641A')
    )
    30003=@(
        @('M 3,5 L 24,5 L 24,23 L 3,23 Z','#EAF2FC','#3473B4'),
        @('M 5,20 L 11,12 L 16,17 L 20,13 L 23,20 Z','#69A785','#397C57'),
        @('M 17,25 L 28,25 L 25,22 M 28,25 L 25,28','Transparent','#226DB5'),
        @('M 28,7 L 28,17 L 25,14 M 28,17 L 31,14','Transparent','#226DB5')
    )
    30004=@(
        @('M 5,3 L 20,3 L 26,9 L 26,29 L 5,29 Z','#FFF2D5','#C58B26'),
        @('M 20,3 L 20,9 L 26,9','#FFFFFF','#C58B26'),
        @('M 17,9 L 10,19 L 16,19 L 13,27 L 23,15 L 17,15 Z','#EBA82C','#9B691D')
    )
}
$converter=New-Object Windows.Media.BrushConverter
foreach($id in $icons.Keys){
    foreach($size in @(16,32)){
        $visual=New-Object Windows.Media.DrawingVisual
        $dc=$visual.RenderOpen()
        $dc.DrawRectangle([Windows.Media.Brushes]::White,$null,[Windows.Rect]::new(0,0,$size,$size))
        $dc.PushTransform([Windows.Media.ScaleTransform]::new($size/32.0,$size/32.0))
        foreach($part in $icons[$id]){
            $geometry=[Windows.Media.Geometry]::Parse($part[0])
            $fill=$converter.ConvertFromString($part[1])
            $stroke=$converter.ConvertFromString($part[2])
            $pen=[Windows.Media.Pen]::new($stroke,1.5)
            $pen.LineJoin=[Windows.Media.PenLineJoin]::Round
            $pen.StartLineCap=[Windows.Media.PenLineCap]::Round
            $pen.EndLineCap=[Windows.Media.PenLineCap]::Round
            $dc.DrawGeometry($fill,$pen,$geometry)
        }
        $dc.Pop();$dc.Close()
        $render=[Windows.Media.Imaging.RenderTargetBitmap]::new($size,$size,96,96,[Windows.Media.PixelFormats]::Pbgra32)
        $render.Render($visual)
        $converted=[Windows.Media.Imaging.FormatConvertedBitmap]::new($render,[Windows.Media.PixelFormats]::Bgr24,$null,0)
        $encoder=New-Object Windows.Media.Imaging.BmpBitmapEncoder
        $encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($converted))
        $stream=[IO.File]::Create((Join-Path $out "$id-$size.bmp"))
        try{$encoder.Save($stream)}finally{$stream.Dispose()}
    }
}
Write-Host "Generated six WPF vector-derived native ribbon icons: $out"

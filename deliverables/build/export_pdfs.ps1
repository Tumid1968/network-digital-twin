# Exports the editable deliverables to PDF with Microsoft Word / PowerPoint (COM).
# Word also refreshes the table of contents and page fields, then saves the .docx.
# Usage (PowerShell, from the project folder):
#   powershell -ExecutionPolicy Bypass -File deliverables\build\export_pdfs.ps1 [-Report] [-Slides]
param([switch]$Report, [switch]$Slides)
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
if (-not $Report -and -not $Slides) { $Report = $true; $Slides = $true }

if ($Report) {
    $docx = Join-Path $root "report\Predicting_Mean_Packet_Delay_with_a_Network_Digital_Twin.docx"
    $pdf = [IO.Path]::ChangeExtension($docx, ".pdf")
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    try {
        $doc = $word.Documents.Open($docx, $false, $false)
        foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
        $doc.Fields.Update() | Out-Null
        $doc.Save()
        $doc.ExportAsFixedFormat($pdf, 17)          # 17 = wdExportFormatPDF
        try { $doc.Close($false) } catch { "note: Word disconnected while closing (export already completed)" }
        "PDF written: $pdf"
    } finally { $word.Quit() }
}

if ($Slides) {
    $pptx = Join-Path $root "slides\Predicting_Mean_Packet_Delay_slides.pptx"
    $pdf = [IO.Path]::ChangeExtension($pptx, ".pdf")
    $ppt = New-Object -ComObject PowerPoint.Application
    try {
        $pres = $ppt.Presentations.Open($pptx, $true, $false, $false)   # read-only, no window
        $pres.SaveAs($pdf, 32)                                           # 32 = ppSaveAsPDF
        "slides: " + $pres.Slides.Count
        $pres.Close()
        "PDF written: $pdf"
    } finally { $ppt.Quit() }
}

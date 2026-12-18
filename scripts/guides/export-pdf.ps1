param(
    [Parameter(Mandatory, Position = 0)]
    [string[]] $Document
)

$ErrorActionPreference = 'Stop'
$inputs = foreach ($path in $Document) {
    $item = Get-Item -LiteralPath $path
    if ($item.PSIsContainer -or $item.Extension -ne '.docx') {
        throw "Expected a Word document: $path"
    }
    $item.FullName
}

$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    foreach ($path in $inputs) {
        $pdf = [System.IO.Path]::ChangeExtension($path, '.pdf')
        $doc = $word.Documents.Open($path, $false, $true)
        try {
            # Export all pages as PDF with heading bookmarks and structure tags.
            $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $false, $false)
            Write-Output $pdf
        } finally {
            $doc.Close(0)
        }
    }
} finally {
    $word.Quit()
}

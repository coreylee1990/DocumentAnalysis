# Script to display all operators with missing documents

# Check if the missing documents CSV exists
if (-Not (Test-Path -Path ".\document_check_missing_docs.csv")) {
    Write-Host "Missing documents report not found. Please run check_required_documents.ps1 first." -ForegroundColor Red
    exit
}

# Import the CSV
$missingDocs = Import-Csv ".\document_check_missing_docs.csv"

# Display summary
Write-Host "Summary of Missing Documents:" -ForegroundColor Cyan
Write-Host "----------------------------" -ForegroundColor Cyan
Write-Host "Total Operators with Missing Documents: $($missingDocs.Count)" -ForegroundColor Cyan
Write-Host ""

# Display detailed list
Write-Host "Detailed List of Operators Missing Documents:" -ForegroundColor Yellow
Write-Host "-------------------------------------------" -ForegroundColor Yellow
Write-Host ""

foreach ($operator in $missingDocs) {
    Write-Host "$($operator.OperatorName)" -ForegroundColor Green
    Write-Host "  File: $($operator.ZipFile)"
    Write-Host "  Missing: $($operator.MissingDocuments)" -ForegroundColor Red
    Write-Host ""
} 
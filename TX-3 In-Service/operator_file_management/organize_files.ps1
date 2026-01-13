# Script to organize files into separate folders
# Creates two folders:
# - zip_files: for all .zip files
# - other_files: for all non-.zip files

# Create the destination folders if they don't exist
$zipFolder = "zip_files"
$otherFolder = "other_files"

if (-Not (Test-Path -Path $zipFolder)) {
    Write-Host "Creating folder for ZIP files: $zipFolder" -ForegroundColor Cyan
    New-Item -Path $zipFolder -ItemType Directory | Out-Null
} else {
    Write-Host "ZIP folder already exists: $zipFolder" -ForegroundColor Yellow
}

if (-Not (Test-Path -Path $otherFolder)) {
    Write-Host "Creating folder for other files: $otherFolder" -ForegroundColor Cyan
    New-Item -Path $otherFolder -ItemType Directory | Out-Null
} else {
    Write-Host "Other files folder already exists: $otherFolder" -ForegroundColor Yellow
}

# Get all files in the current directory
$allFiles = Get-ChildItem -Path "." -File

# Initialize counters
$zipCount = 0
$otherCount = 0

# Process each file
foreach ($file in $allFiles) {
    # Skip the script itself
    if ($file.Name -eq "organize_files.ps1") {
        Write-Host "Skipping the script file: $($file.Name)" -ForegroundColor Gray
        continue
    }
    
    if ($file.Extension -eq ".zip") {
        # Move ZIP file
        Write-Host "Moving ZIP file: $($file.Name) -> $zipFolder" -ForegroundColor Green
        Move-Item -Path $file.FullName -Destination "$zipFolder\" -Force
        $zipCount++
    } else {
        # Move non-ZIP file
        Write-Host "Moving other file: $($file.Name) -> $otherFolder" -ForegroundColor Magenta
        Move-Item -Path $file.FullName -Destination "$otherFolder\" -Force
        $otherCount++
    }
}

# Summary
Write-Host "`nOrganization complete!" -ForegroundColor Cyan
Write-Host "Moved $zipCount ZIP files to $zipFolder" -ForegroundColor Green
Write-Host "Moved $otherCount other files to $otherFolder" -ForegroundColor Magenta 
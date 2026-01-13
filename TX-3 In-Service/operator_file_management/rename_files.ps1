# Script to rename operator ZIP files to format: {LastName}_{FirstName}-6.17.2025

# Parameter declaration needs to be at the beginning of the script
param(
    [switch]$Execute,
    [switch]$IncludeManual
)

# Import CSV data
$csvFile = "In-service Div 3 operators(Operators).csv"
$operators = Import-Csv $csvFile

# Create a lookup dictionary for easier reference
$operatorLookup = @{}
foreach ($op in $operators) {
    # Clean up the last name and first name by trimming spaces
    $lastName = $op.LastName.Trim()
    $firstName = $op.FirstName.Trim()
    
    # Add to lookup dictionary with key as LastName (convert to lowercase for case-insensitive comparison)
    $lastNameKey = $lastName.ToLower()
    
    $operatorInfo = @{
        FirstName = $firstName
        OperatorId = $op.Operator
        OriginalLastName = $lastName
    }
    
    if ($operatorLookup.ContainsKey($lastNameKey)) {
        # If the last name already exists, add to the array
        $operatorLookup[$lastNameKey] += $operatorInfo
    } else {
        # Otherwise create a new array
        $operatorLookup[$lastNameKey] = @($operatorInfo)
    }
}

# Create temp directory for ZIP extraction if it doesn't exist
$tempDir = ".\temp_extract"
if (-not (Test-Path -Path $tempDir)) {
    New-Item -ItemType Directory -Path $tempDir | Out-Null
}

# Get all ZIP files in the current directory
$zipFiles = Get-ChildItem -Filter "*.zip"

# Create a CSV to track the changes
$renamedFiles = @()

# Process each ZIP file
foreach ($zipFile in $zipFiles) {
    Write-Host "Processing: $($zipFile.Name)" -ForegroundColor Cyan
    
    # Extract the last name from the filename
    $fileNameParts = $zipFile.BaseName -split "-"
    $currentLastName = $fileNameParts[0].Trim()
    $lastNameKey = $currentLastName.ToLower()
    
    # Check if we have operators with this last name
    if ($operatorLookup.ContainsKey($lastNameKey)) {
        $matchedOperators = $operatorLookup[$lastNameKey]
        
        # If there's only one operator with this last name, it's simple
        if ($matchedOperators.Count -eq 1) {
            $firstName = $matchedOperators[0].FirstName
            $originalLastName = $matchedOperators[0].OriginalLastName
            $newFileName = "${originalLastName}_${firstName}-6.17.2025.zip"
            
            Write-Host "Will rename to: $newFileName" -ForegroundColor Green
            
            # Add to our tracking
            $renamedFiles += [PSCustomObject]@{
                OriginalName = $zipFile.Name
                NewName = $newFileName
                Status = "Single Match"
                Notes = ""
                OperatorId = $matchedOperators[0].OperatorId
            }
        }
        # If there are multiple operators with the same last name
        else {
            Write-Host "Multiple operators found with last name: $currentLastName" -ForegroundColor Yellow
            
            # For operators with the same last name, list them
            foreach ($op in $matchedOperators) {
                Write-Host "  - Option: $($op.OperatorId), $($op.FirstName) $($op.OriginalLastName)"
            }
            
            # Try to determine the correct operator by looking inside the ZIP
            $matchFound = $false
            
            # First, clean up any existing files in the temp directory
            if (Test-Path -Path $tempDir) {
                Get-ChildItem -Path $tempDir -Recurse | Remove-Item -Force -Recurse
            }
            
            # Extract the ZIP file
            try {
                Expand-Archive -Path $zipFile.FullName -DestinationPath $tempDir -Force
                
                # Look for files with names that might contain both last name and first name
                $files = Get-ChildItem -Path $tempDir -Recurse
                
                foreach ($op in $matchedOperators) {
                    $opFirstName = $op.FirstName.ToLower()
                    $opLastName = $op.OriginalLastName.ToLower()
                    
                    # Check if any file contains both first name and last name
                    $matchingFiles = $files | Where-Object { 
                        $_.Name.ToLower().Contains($opFirstName) -and 
                        $_.Name.ToLower().Contains($opLastName) 
                    }
                    
                    if ($matchingFiles.Count -gt 0) {
                        $matchFound = $true
                        $firstName = $op.FirstName
                        $originalLastName = $op.OriginalLastName
                        $operatorId = $op.OperatorId
                        
                        $newFileName = "${originalLastName}_${firstName}-6.17.2025.zip"
                        Write-Host "  Found match in ZIP contents: $($op.FirstName) $($op.OriginalLastName)" -ForegroundColor Green
                        Write-Host "  Will rename to: $newFileName" -ForegroundColor Green
                        
                        # Add to our tracking
                        $renamedFiles += [PSCustomObject]@{
                            OriginalName = $zipFile.Name
                            NewName = $newFileName
                            Status = "Content Match"
                            Notes = "Matched by finding name in ZIP contents"
                            OperatorId = $operatorId
                        }
                        
                        break
                    }
                }
            }
            catch {
                Write-Host "  Error extracting ZIP file: $_" -ForegroundColor Red
            }
            finally {
                # Clean up the temp directory
                if (Test-Path -Path $tempDir) {
                    Get-ChildItem -Path $tempDir -Recurse | Remove-Item -Force -Recurse
                }
            }
            
            # If no match was found in the ZIP contents
            if (-not $matchFound) {
                # Add to our tracking with a note to check manually
                $renamedFiles += [PSCustomObject]@{
                    OriginalName = $zipFile.Name
                    NewName = "NEEDS_MANUAL_CHECK"
                    Status = "Multiple Matches"
                    Notes = "Multiple operators with last name: $currentLastName"
                    OperatorId = ""
                }
            }
        }
    }
    else {
        Write-Host "No matching operator found for last name: $currentLastName" -ForegroundColor Red
        
        # Add to our tracking as an error
        $renamedFiles += [PSCustomObject]@{
            OriginalName = $zipFile.Name
            NewName = "NO_MATCH_FOUND"
            Status = "Error"
            Notes = "No matching operator found for last name: $currentLastName"
            OperatorId = ""
        }
    }
}

# Export the results to a CSV for review
$renamedFiles | Export-Csv -Path "rename_plan.csv" -NoTypeInformation

# Count the different types of files
$singleMatches = ($renamedFiles | Where-Object { $_.Status -eq "Single Match" }).Count
$contentMatches = ($renamedFiles | Where-Object { $_.Status -eq "Content Match" }).Count
$multipleMatches = ($renamedFiles | Where-Object { $_.Status -eq "Multiple Matches" }).Count
$errors = ($renamedFiles | Where-Object { $_.Status -eq "Error" }).Count

Write-Host "`nSummary:" -ForegroundColor Cyan
Write-Host "Files with a single match: $singleMatches" -ForegroundColor Green
Write-Host "Files matched by content inspection: $contentMatches" -ForegroundColor Green
Write-Host "Files with multiple matches (need manual check): $multipleMatches" -ForegroundColor Yellow
Write-Host "Files with no matches found: $errors" -ForegroundColor Red
Write-Host "`nA CSV file 'rename_plan.csv' has been created with the rename plan."
Write-Host "Review this file. To perform the actual renaming, run the script with the -Execute flag."
Write-Host "To include files that need manual checking, add the -IncludeManual flag."

# If the -Execute parameter is provided, perform the actual renaming
if ($Execute) {
    Write-Host "`nExecuting file rename operations..." -ForegroundColor Cyan
    
    $filesToRename = $renamedFiles
    if (-not $IncludeManual) {
        $filesToRename = $renamedFiles | Where-Object { $_.Status -ne "Multiple Matches" -and $_.Status -ne "Error" }
    }
    
    foreach ($item in $filesToRename) {
        if ($item.Status -eq "Single Match" -or $item.Status -eq "Content Match") {
            Write-Host "Renaming: $($item.OriginalName) to $($item.NewName)" -ForegroundColor Green
            Rename-Item -Path $item.OriginalName -NewName $item.NewName -Force
        }
        elseif ($IncludeManual -and $item.Status -eq "Multiple Matches") {
            # This is where you would prompt for manual selection if needed
            Write-Host "Skipping manual check file: $($item.OriginalName)" -ForegroundColor Yellow
        }
    }
    
    Write-Host "`nRenaming complete for automatically matched files." -ForegroundColor Green
    if ($multipleMatches -gt 0 -and -not $IncludeManual) {
        Write-Host "Files with multiple matches still need manual review and renaming." -ForegroundColor Yellow
    }
} 
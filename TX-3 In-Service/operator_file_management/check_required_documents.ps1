# Script to check all ZIP files for required documents

# Add the required assembly for ZIP file handling
Add-Type -AssemblyName System.IO.Compression.FileSystem

# Define the required document types to look for
$requiredDocuments = @(
    "BackgroundCheck",
    "I-9",
    "MotorVehicleReport",
    "MVR",  # Alternative name for Motor Vehicle Report
    "EVerify",
    "DOTPre-ContractDrug",
    "DOTDrug",
    "DART5STARSRVCPOLICY", 
    "DART5STAR",           # Alternative name
    "DefensiveDriving",
    "DOTPhysicalCard",
    "DOTPhysical",         # Alternative name
    "DriversLicense",
    "CTAAPassengerAssistance",
    "CTAAPassenger"        # Alternative name
)

# Map alternative names to standard names
$documentNameMapping = @{
    "MVR" = "MotorVehicleReport"
    "DOTDrug" = "DOTPre-ContractDrug"
    "DART5STAR" = "DART5STARSRVCPOLICY"
    "DOTPhysical" = "DOTPhysicalCard"
    "CTAAPassenger" = "CTAAPassengerAssistance"
}

# Standard document names (for consistent reporting)
$standardDocNames = @(
    "BackgroundCheck",
    "I-9",
    "MotorVehicleReport",
    "EVerify",
    "DOTPre-ContractDrug",
    "DART5STARSRVCPOLICY",
    "DefensiveDriving",
    "DOTPhysicalCard",
    "DriversLicense",
    "CTAAPassengerAssistance"
)

# Get all ZIP files
$zipFiles = Get-ChildItem -Filter "*.zip"
Write-Host "Found $($zipFiles.Count) ZIP files to analyze" -ForegroundColor Cyan

# Create an array to store results
$results = @()

# Process each ZIP file
foreach ($zipFile in $zipFiles) {
    Write-Host "Processing: $($zipFile.Name)" -ForegroundColor Cyan
    
    # Extract the name from the filename (LastName_FirstName format)
    if ($zipFile.BaseName -match "^(.+)_(.+)-") {
        $lastName = $matches[1]
        $firstName = $matches[2]
        $operatorName = "$lastName, $firstName"
    } else {
        $operatorName = $zipFile.BaseName
    }

    # Create a hashtable to track document presence
    $documentsFound = @{}
    foreach ($doc in $standardDocNames) {
        $documentsFound[$doc] = $false
    }

    # Open the ZIP file and check its contents
    try {
        $zip = [System.IO.Compression.ZipFile]::OpenRead($zipFile.FullName)
        $entries = $zip.Entries

        # Check each entry against required documents
        foreach ($entry in $entries) {
            $fileName = $entry.Name
            
            # Check for each required document
            foreach ($docType in $requiredDocuments) {
                if ($fileName -match $docType) {
                    # Map to standard name if it's an alternative
                    $stdDocName = $docType
                    if ($documentNameMapping.ContainsKey($docType)) {
                        $stdDocName = $documentNameMapping[$docType]
                    }
                    
                    # Mark as found
                    $documentsFound[$stdDocName] = $true
                    break
                }
            }
        }

        # Close the ZIP file
        $zip.Dispose()
    }
    catch {
        Write-Host "Error processing $($zipFile.Name): $_" -ForegroundColor Red
    }

    # Find missing documents
    $missingDocs = $documentsFound.Keys | Where-Object { $documentsFound[$_] -eq $false }
    $missingDocsStr = if ($missingDocs) { ($missingDocs -join ", ") } else { "None" }
    
    # Add to results
    $results += [PSCustomObject]@{
        OperatorName = $operatorName
        ZipFile = $zipFile.Name
        MissingDocuments = $missingDocsStr
        MissingCount = $missingDocs.Count
        BackgroundCheck = $documentsFound["BackgroundCheck"]
        'I-9Form' = $documentsFound["I-9"]
        'MotorVehicleReport' = $documentsFound["MotorVehicleReport"]
        'EVerify' = $documentsFound["EVerify"]
        'DOTDrugTest' = $documentsFound["DOTPre-ContractDrug"]
        'DART5StarPolicy' = $documentsFound["DART5STARSRVCPOLICY"]
        'DefensiveDriving' = $documentsFound["DefensiveDriving"]
        'DOTPhysicalCard' = $documentsFound["DOTPhysicalCard"]
        'DriversLicense' = $documentsFound["DriversLicense"]
        'CTAAPassenger' = $documentsFound["CTAAPassengerAssistance"]
    }
}

# Create reports
$missingDocsReport = $results | Where-Object { $_.MissingCount -gt 0 } | Sort-Object MissingCount -Descending
$completeReport = $results | Sort-Object OperatorName

# Export results to CSV
$completeReport | Export-Csv -Path "document_check_complete_report.csv" -NoTypeInformation
$missingDocsReport | Export-Csv -Path "document_check_missing_docs.csv" -NoTypeInformation

# Display summary
$totalOperators = $results.Count
$operatorsWithMissingDocs = $missingDocsReport.Count
$operatorsWithAllDocs = $totalOperators - $operatorsWithMissingDocs

Write-Host "`nSummary:" -ForegroundColor Cyan
Write-Host "Total Operators: $totalOperators" -ForegroundColor Cyan
Write-Host "Operators with all required documents: $operatorsWithAllDocs" -ForegroundColor Green
Write-Host "Operators missing one or more documents: $operatorsWithMissingDocs" -ForegroundColor Yellow

if ($operatorsWithMissingDocs -gt 0) {
    Write-Host "`nTop 5 operators with the most missing documents:" -ForegroundColor Yellow
    $missingDocsReport | Select-Object -First 5 | Format-Table OperatorName, MissingCount, MissingDocuments -AutoSize
}

Write-Host "`nReports have been saved to:"
Write-Host "  - document_check_complete_report.csv (Full report for all operators)"
Write-Host "  - document_check_missing_docs.csv (Only operators with missing documents)" 
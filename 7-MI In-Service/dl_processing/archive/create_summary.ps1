$content = @"
SUMMARY OF OPERATORS WHERE ORION DATA IS INCORRECT
==================================================

Total Orion errors found: 5

1. Operator: Behre Henok
   Error Type: Expiration Date
   AI Value: 12/02/2032
   Orion Value: 12/02/2031

2. Operator: Johnson Tranisha
   Error Type: Expiration Date
   AI Value: 09/23/2030
   Orion Value: 09/29/2030

3. Operator: Ubawike Raphels
   Error Type: Expiration Date
   AI Value: 10/01/2032
   Orion Value: 10/02/2032

4. Operator: Haney Natalie Nicole
   Error Type: License Number
   AI Value: 33514454
   Orion Value: 35514454
   Similarity: 87.5%

5. Operator: Paskalev Miroslav
   Error Type: License Number
   AI Value: 43497106
   Orion Value: 04497106
   Similarity: 75.0%
"@

$content | Out-File -FilePath orion_errors_summary.txt -Encoding utf8
Write-Host "Summary file created successfully." 
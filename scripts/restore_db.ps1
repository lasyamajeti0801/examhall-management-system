# PowerShell PostgreSQL Restore Script for ExamSphere
param(
    [Parameter(Mandatory=$true)]
    [string]$BackupFile,
    [string]$DbName = "examsphere",
    [string]$DbUser = "postgres"
)

if (-not (Test-Path $BackupFile)) {
    Write-Error "Backup file not found: $BackupFile"
    exit 1
}

$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
if (-not (Test-Path $Psql)) { $Psql = "psql" }

& $Psql -U $DbUser -d $DbName -f $BackupFile
if ($LASTEXITCODE -eq 0) {
    Write-Host "Database restored from $BackupFile" -ForegroundColor Green
} else {
    Write-Error "Restore failed with exit code $LASTEXITCODE"
}

# PowerShell PostgreSQL Backup Script for ExamSphere
param(
    [string]$DbName = "examsphere",
    [string]$DbUser = "postgres",
    [string]$OutputDir = ".\backups"
)

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = Join-Path $OutputDir "examsphere_$Timestamp.sql"

$PgDump = "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"
if (-not (Test-Path $PgDump)) { $PgDump = "pg_dump" }

& $PgDump -U $DbUser -d $DbName -F p -f $BackupFile
if ($LASTEXITCODE -eq 0) {
    Write-Host "Backup completed: $BackupFile" -ForegroundColor Green
} else {
    Write-Error "Backup failed with exit code $LASTEXITCODE"
}

[CmdletBinding()]
param(
    [string]$RepositoryRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$SourceDatabase = '',
    [string]$ImageTag = 'main',
    [switch]$SyncCompleted
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'BrickManager.Docker.ps1')
$RepositoryRoot = (Resolve-Path -LiteralPath $RepositoryRoot).Path
Set-Location -LiteralPath $RepositoryRoot
if (-not $SyncCompleted) {
    throw 'Keep the server stopped and wait for OneDrive to finish. Then pass -SyncCompleted.'
}
if (-not $SourceDatabase) {
    $SourceDatabase = Join-Path $RepositoryRoot 'data/instance/brick_manager.db'
}
$SourceDatabase = (Resolve-Path -LiteralPath $SourceDatabase).Path
if ((Get-Item -LiteralPath $SourceDatabase).Length -eq 0) { throw 'Source database is empty.' }
$sourceDirectory = Split-Path $SourceDatabase -Parent
$sourceName = Split-Path $SourceDatabase -Leaf

$productionWriters = @(Invoke-BrickDocker -DockerArguments @('ps', '--filter', 'name=^/bricks-manager-app$', '--format', '{{.ID}}'))
if ($productionWriters.Count -gt 0) { throw 'Stop bricks-manager-app before initializing the database volume.' }

# Check all running containers for a writer on this host directory, including
# containers started under another Compose project name. Never stop one silently.
$running = @(Invoke-BrickDocker -DockerArguments @('ps', '-q'))
foreach ($containerId in $running) {
    if (-not $containerId) { continue }
    $mounts = Invoke-BrickDocker -DockerArguments @('inspect', '--format', '{{json .Mounts}}', $containerId) | ConvertFrom-Json
    foreach ($mount in $mounts) {
        if ((Convert-BrickHostPath $mount.Source) -eq (Convert-BrickHostPath $sourceDirectory) -and $mount.RW -eq $true) {
            throw 'A running container can write to the source directory. Stop it before initialization.'
        }
    }
}
$env:BRICK_MANAGER_IMAGE_TAG = $ImageTag
$compose = Get-BrickComposeArguments -RepositoryRoot $RepositoryRoot
Invoke-BrickDocker -DockerArguments ($compose + @('pull', 'bricks-manager'))
Invoke-BrickDocker -DockerArguments @('volume', 'create', 'bricks-manager-database')
Invoke-BrickDocker -DockerArguments ($compose + @('run', '--rm', '--no-deps', '-T',
    '--volume', "${sourceDirectory}:/app/legacy-instance:ro", 'bricks-manager',
    'collection-admin', 'seed', "/app/legacy-instance/$sourceName",
    '/app/data/instance/brick_manager.db', '/app/data/backups'))
Write-Host 'Database volume initialized and checked. Source files are unchanged.'
Write-Host 'Run scripts/Start-BrickManager.ps1 to start production.'

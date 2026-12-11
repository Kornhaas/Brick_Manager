[CmdletBinding()]
param(
    [string]$RepositoryRoot = (Split-Path $PSScriptRoot -Parent),
    [string]$ImageTag = 'main',
    [int]$HealthTimeoutSeconds = 120
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'BrickManager.Docker.ps1')
$RepositoryRoot = (Resolve-Path -LiteralPath $RepositoryRoot).Path
Set-Location -LiteralPath $RepositoryRoot
$env:BRICK_MANAGER_IMAGE_TAG = $ImageTag
$compose = Get-BrickComposeArguments -RepositoryRoot $RepositoryRoot
Invoke-BrickDocker -DockerArguments ($compose + @('pull', 'bricks-manager'))
# The external volume must exist and contain a verified collection. This command
# opens SQLite read-only and never creates an empty replacement collection.
Invoke-BrickDocker -DockerArguments ($compose + @('run', '--rm', '--no-deps', '-T',
    'bricks-manager', 'collection-admin', 'check',
    '/app/data/instance/brick_manager.db', '--require-marker'))
Invoke-BrickDocker -DockerArguments ($compose + @('up', '-d', '--no-build', 'bricks-manager'))
Invoke-BrickDocker -DockerArguments ($compose + @('ps'))
Wait-BrickHealth -Port 5000 -ComposeArguments $compose -Service 'bricks-manager' -TimeoutSeconds $HealthTimeoutSeconds
Write-Host 'Brick Manager updated successfully. Database uses the local Docker volume.'

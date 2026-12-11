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
Invoke-BrickDocker -DockerArguments ($compose + @('--profile', 'development', 'pull', 'bricks-manager-dev'))
Invoke-BrickDocker -DockerArguments ($compose + @('run', '--rm', '--no-deps', '-T',
    'bricks-manager', 'collection-admin', 'check',
    '/app/data/instance/brick_manager.db', '--require-marker'))
Invoke-BrickDocker -DockerArguments ($compose + @('--profile', 'development', 'up',
    '-d', '--no-build', '--no-deps', '--force-recreate', 'bricks-manager-dev'))
Wait-BrickHealth -Port 5001 -ComposeArguments $compose -Service 'bricks-manager-dev' -TimeoutSeconds $HealthTimeoutSeconds
Write-Host 'Read-only development preview: http://localhost:5001 (shared files, no data copy).'

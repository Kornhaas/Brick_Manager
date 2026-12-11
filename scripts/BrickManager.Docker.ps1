# Shared helpers; dot-source from the server entry scripts.
function Invoke-BrickDocker {
    param([string[]]$DockerArguments)
    & docker @DockerArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Docker command failed (exit $LASTEXITCODE). No further steps were run."
    }
}

function Get-BrickComposeArguments {
    param([string]$RepositoryRoot)
    return @('compose', '-f', (Join-Path $RepositoryRoot 'docker-compose.yml'),
        '-f', (Join-Path $RepositoryRoot 'docker-compose.database-volume.yml'),
        '-f', (Join-Path $RepositoryRoot 'docker-compose.development.yml'))
}

function Wait-BrickHealth {
    param([int]$Port, [string[]]$ComposeArguments, [string]$Service,
          [int]$TimeoutSeconds = 120)
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        try {
            $health = Invoke-WebRequest -Uri "http://localhost:$Port/health" `
                -UseBasicParsing -TimeoutSec 5
            if ($health.StatusCode -eq 200) { return }
        }
        catch { }
        Start-Sleep -Seconds 3
    }
    Invoke-BrickDocker -DockerArguments ($ComposeArguments + @('logs', '--tail', '100', $Service))
    throw "Brick Manager on port $Port did not become ready within $TimeoutSeconds seconds."
}

function Convert-BrickHostPath {
    param([string]$HostPath)
    $normalized = $HostPath.Replace('\', '/').TrimEnd('/').ToLowerInvariant()
    if ($normalized -match '^/(?:run/desktop/mnt/host|host_mnt|mnt)/([a-z])/(.*)$') {
        return $Matches[1] + ':/' + $Matches[2]
    }
    return $normalized
}

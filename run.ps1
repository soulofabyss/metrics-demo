param(
    [string]$Command = "help",
    [string]$Value
)
Push-Location $PSScriptRoot

function Compose {
    docker info 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {throw "Docker isnt running. Start Docker and try again." }

    docker compose @args
    if ($LASTEXITCODE -ne 0) {throw "Docker compose failed (exit code $LASTEXITCODE)" }
}
try {


    switch ($Command){
        
        "up" {
            Compose up -d --build
            Write-Host ""
            Write-Host "API:         http://localhost:8000/hello"
            Write-Host "Prometheus:  http://localhost:9090/targets"
            Write-Host "Grafana:     http://localhost:3000 (admin / admin)"
        }
        "down" { Compose down }

        "reset" { Compose down -v }

        "status" { Compose ps}

        "logs" { Compose logs -f --tail 20 }

        "fail" {
            $env:FAIL_RATE = if ($VALUE) { $value } else { "0.4" }
            Compose up -d
            Write-Host "API now fails $([double]$env:FAIL_RATE * 100)% of /hello requests"
        }

        "slow" {
            $env:EXTRA_LATENCY = if ($VALUE) { $value } else { "3" }
            Compose up -d
            Write-Host "API now delays every /hello by $($env:EXTRA_LATENCY)s"
        }

        "heal" {
            Remove-Item Env:FAIL_RATE -ErrorAction SilentlyContinue
            Remove-Item Env:EXTRA_LATENCY -ErrorAction SilentlyContinue
            Compose up -d
            Write-Host "API is healthy again"
        }

        "agent" {
            Set-Location (Join-Path $PSScriptRoot "agent")
            $py = ".\.venv\Scripts\python.exe"
            if (-not (Test-Path $py)) {
                Write-Host "Creating venv and installing requirements ...."
                pyhton -m venv .venv
                & $py -m pip install -r requirements.txt
            }
            & $py windows_agent.py
        }

        default {
        Write-Host @"
Usage: .\run.ps1 <command> [value]
    up           build and start the stack
    down         stop the stack
    reset        stop and delete Grafana's stored data
    status       show container status
    logs         follow all logs
    fail [rate]  make the API return 500s (default 0.4)
    slow [secs]  make the API slow (default 3)
    heal         remove fault injection
    agent        run the windows metic agent
"@
        }
    }
}
finally {
    Pop-Location
}
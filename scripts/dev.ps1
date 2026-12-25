$ErrorActionPreference = 'Stop'
$envf = Join-Path $PSScriptRoot '..\..\tools\env.ps1'; if (Test-Path $envf) { . $envf }
$root = Resolve-Path (Join-Path $PSScriptRoot '..')

$apiProc = Start-Process -FilePath 'python' -ArgumentList @('-m', 'uvicorn', 'aiops.api.app:app', '--host', '127.0.0.1', '--port', '8080', '--reload') -WorkingDirectory $root -PassThru -NoNewWindow
try {
    Push-Location (Join-Path $root 'web')
    try {
        npm run dev -- --port 5173
    } finally {
        Pop-Location
    }
} finally {
    if ($apiProc -and -not $apiProc.HasExited) {
        Stop-Process -Id $apiProc.Id -Force -ErrorAction SilentlyContinue
    }
}

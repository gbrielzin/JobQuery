# Rodada agendada do n8n (2x por dia): liga o Docker só se precisar, roda o n8n por
# 10 minutos para ler os e-mails de Vagas/Processos, desliga tudo de novo.
# Motivo: o Docker parado o tempo todo comia memória e derrubava outras tarefas (22/11/2026).
$ErrorActionPreference = "Continue"
$log = Join-Path $PSScriptRoot "dados\rodadas.log"
function Log($m) { Add-Content -Path $log -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $m" -Encoding utf8 }

$liguei = $false
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Start-Process "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe"
    $liguei = $true
    for ($i = 0; $i -lt 36; $i++) { Start-Sleep 5; docker info *> $null; if ($LASTEXITCODE -eq 0) { break } }
    if ($LASTEXITCODE -ne 0) { Log "ERRO: Docker não subiu em 3 min"; exit 1 }
}
docker start n8n-vagas *> $null
Log "n8n ligado"
Start-Sleep 600
docker stop n8n-vagas *> $null
Log "n8n desligado"
if ($liguei) {
    docker desktop stop *> $null
    if ($LASTEXITCODE -ne 0) { Stop-Process -Name "Docker Desktop" -ErrorAction SilentlyContinue }
    Log "Docker desligado"
}

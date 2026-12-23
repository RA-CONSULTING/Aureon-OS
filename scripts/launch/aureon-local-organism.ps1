# Start the measured non-model local organism from this checkout.
# No exchange mutation is armed. Model-dependent loops remain blocked until
# the pinned Aureon model and its HNC evidence are available.
param(
    [switch]$Status,
    [switch]$Stop,
    [switch]$EnvStatus,
    [switch]$Monitor,
    [switch]$Watch,
    [switch]$RefreshRegistry,
    [switch]$NoMonitor,
    [switch]$CoreOnly,
    [switch]$ArmedPaper,
    [switch]$ArmedLive,
    [switch]$Guarded
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location -LiteralPath $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Missing $Python. Run install.cmd --smoke first."
}

$ServiceDir = Join-Path $Root "state\launcher"
$ArmedLiveFlag = Join-Path $ServiceDir "armed-live"
$GuardedFlagEarly = Join-Path $ServiceDir "guarded"
$UseArmedLive = (($ArmedLive -or (Test-Path -LiteralPath $ArmedLiveFlag)) -and -not $Guarded -and -not (Test-Path -LiteralPath $GuardedFlagEarly))

$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
if ($UseArmedLive) {
    $env:AUREON_AUTONOMY_MODE = "full"
    $env:AUREON_LIVE_TRADING = "1"
    $env:AUREON_FUSION_ARM_LIVE = "1"
    $env:AUREON_DISABLE_REAL_ORDERS = "0"
    $env:AUREON_DISABLE_EXCHANGE_MUTATIONS = "0"
    $env:AUREON_ORDER_INTENT_PUBLISH = "1"
    $env:AUREON_UNIFIED_ORDER_EXECUTOR = "1"
    $env:AUREON_DRY_RUN = "0"
    $env:DRY_RUN = "0"
} else {
    $env:AUREON_LIVE_TRADING = "0"
    $env:AUREON_DISABLE_REAL_ORDERS = "1"
    $env:AUREON_DISABLE_EXCHANGE_MUTATIONS = "1"
    # Armed-paper: with $ArmedPaper, order-intent publishing and the unified order
    # executor flag are switched ON while DRY_RUN stays 1. The house gate
    # (unified_market_trader: _unified_executor_enabled / _runtime_real_orders_allowed)
    # structurally refuses to execute whenever DRY_RUN=1, so a draft order can be
    # published as an intent but a real send stays impossible until DRY_RUN=0 AND a
    # complete exchange key group is present AND the go-live HOLD is lifted by the
    # operator. Without $ArmedPaper, keep the observe-only defaults.
    $env:AUREON_ORDER_INTENT_PUBLISH = if ($ArmedPaper) { "1" } else { "0" }
    $env:AUREON_UNIFIED_ORDER_EXECUTOR = if ($ArmedPaper) { "1" } else { "0" }
    $env:AUREON_DRY_RUN = "1"
}
$env:AUREON_PLUG_AND_PLAY = "0"
# Self-repair consumes the autonomy audit (journaled, approval-gated); the
# repository .env already carries AUREON_SELF_REPAIR_ENABLE=1 — export it so the
# loop gate in the child table is armed instead of skipped.
$env:AUREON_SELF_REPAIR_ENABLE = "1"
# The local runtime may use its configured own-model service. The guarded
# install.cmd smoke remains deliberately offline and strips credentials.
$env:AUREON_LLM_OFFLINE = "0"

# Bounded logs. The ThoughtBus rotates its active log on write; the unified
# bus keeps timestamped archives and never deletes one by itself.
$env:AUREON_THOUGHT_BUS_MAX_BYTES = "8388608"
$env:AUREON_THOUGHT_BUS_BACKUPS = "2"
$env:AUREON_UNIFIED_BUS_MAX_BYTES = "8388608"
$env:AUREON_WAVE_BOOTSTRAP = "0"

$MonitorDir = Join-Path $Root "state\monitor"
$MonitorPid = Join-Path $MonitorDir "monitor.pid"
$MonitorOut = Join-Path $MonitorDir "monitor.out.log"
$MonitorErr = Join-Path $MonitorDir "monitor.err.log"
$MonitorScript = Join-Path $Root "scripts\monitor\aureon_health_monitor.py"
$ServicePid = Join-Path $ServiceDir "service.pid"
$ServiceStop = Join-Path $ServiceDir "service.stop"

function Invoke-RotateLogs {
    $rotate = Join-Path $Root "scripts\ops\rotate_logs.py"
    if (Test-Path -LiteralPath $rotate) {
        & $Python -B $rotate
    }
}

function Invoke-EnsureRegistry {
    param([switch]$Force)
    $ensure = Join-Path $Root "scripts\ops\ensure_system_registry.py"
    if (-not (Test-Path -LiteralPath $ensure)) {
        return
    }
    $arguments = @("-B", $ensure)
    if ($Force) {
        $arguments += "--force"
    }
    & $Python @arguments
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "system registry refresh failed with exit code $LASTEXITCODE"
    }
}

function Invoke-RepoLegacyBoot {
    $legacyState = Join-Path $Root "state\aureon_repo_legacy_unification.json"
    if (Test-Path -LiteralPath $legacyState) {
        $ageSec = ((Get-Date) - (Get-Item -LiteralPath $legacyState).LastWriteTime).TotalSeconds
        if ($ageSec -ge 0 -and $ageSec -lt 86400) {
            return
        }
    }
    $prevShared = $env:AUREON_SHARED_SUBSTRATE_ONLY
    $prevEap = $ErrorActionPreference
    $env:AUREON_SHARED_SUBSTRATE_ONLY = "1"
    $ErrorActionPreference = "Continue"
    try {
        & $Python -B -m aureon.autonomous.quantum_quackers_revival_engine --boot 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "quantum quackers 12-layer revival boot pass exited with code $LASTEXITCODE"
        }
        & $Python -B -m aureon.autonomous.nexus_earth_codex_revival_engine --boot 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "nexus-earth-codex 10-layer revival boot pass exited with code $LASTEXITCODE"
        }
        & $Python -B -m aureon.autonomous.fluid_wave_cycle_forensics_engine --boot 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "fluid-wave cycle forensics boot pass exited with code $LASTEXITCODE"
        }
        & $Python -B -m aureon.autonomous.global_energy_prediction_engine --boot 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "global energy prediction & self-reward boot pass exited with code $LASTEXITCODE"
        }
        & $Python -B -m aureon.autonomous.repo_legacy_unification_engine --boot --quiet 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "whole-repo legacy unification boot pass exited with code $LASTEXITCODE"
        }
    } finally {
        $ErrorActionPreference = $prevEap
        if ($null -eq $prevShared) {
            Remove-Item Env:\AUREON_SHARED_SUBSTRATE_ONLY -ErrorAction SilentlyContinue
        } else {
            $env:AUREON_SHARED_SUBSTRATE_ONLY = $prevShared
        }
    }
}

function Get-MonitorProcess {
    if (-not (Test-Path -LiteralPath $MonitorPid)) {
        return $null
    }
    $raw = (Get-Content -LiteralPath $MonitorPid -ErrorAction SilentlyContinue | Select-Object -First 1)
    if (-not $raw) {
        return $null
    }
    $monitorProcessId = 0
    if (-not [int]::TryParse($raw.Trim(), [ref]$monitorProcessId)) {
        return $null
    }
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$monitorProcessId" -ErrorAction SilentlyContinue
    if (-not $process) {
        return $null
    }
    if ($process.CommandLine -notmatch "aureon_health_monitor\.py") {
        return $null
    }
    return $process
}

function Start-MonitorWatch {
    if (Test-Path -LiteralPath $MonitorPid) {
        $existing = Get-MonitorProcess
        if ($existing) {
            Write-Output "health monitor already running as pid $($existing.ProcessId)"
            return
        }
        Remove-Item -LiteralPath $MonitorPid -Force -ErrorAction SilentlyContinue
    }
    if (-not (Test-Path -LiteralPath $MonitorScript)) {
        Write-Warning "health monitor script is missing: $MonitorScript"
        return
    }
    New-Item -ItemType Directory -Force -Path $MonitorDir | Out-Null
    $process = Start-Process -FilePath $Python `
        -ArgumentList @("-B", $MonitorScript, "--watch", "--interval", "60", "--quiet") `
        -WorkingDirectory $Root `
        -WindowStyle Hidden `
        -RedirectStandardOutput $MonitorOut `
        -RedirectStandardError $MonitorErr `
        -PassThru
    Start-Sleep -Milliseconds 600
    $running = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
    if ($running) {
        Write-Output "health monitor started as pid $($process.Id)"
    } else {
        Write-Warning "health monitor exited during startup; see $MonitorErr"
    }
}

function Stop-MonitorWatch {
    $existing = Get-MonitorProcess
    if ($existing) {
        Stop-Process -Id $existing.ProcessId -Force -ErrorAction SilentlyContinue
        Write-Output "health monitor stopped (pid $($existing.ProcessId))"
    }
    Remove-Item -LiteralPath $MonitorPid -Force -ErrorAction SilentlyContinue
}

function Get-StackServiceProcess {
    if (-not (Test-Path -LiteralPath $ServicePid)) {
        return $null
    }
    $raw = (Get-Content -LiteralPath $ServicePid -ErrorAction SilentlyContinue | Select-Object -First 1)
    if (-not $raw) {
        return $null
    }
    $serviceProcessId = 0
    if (-not [int]::TryParse($raw.Trim(), [ref]$serviceProcessId)) {
        return $null
    }
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$serviceProcessId" -ErrorAction SilentlyContinue
    if (-not $process) {
        return $null
    }
    if ($process.CommandLine -notmatch "aureon-stack-service\.ps1") {
        return $null
    }
    return $process
}

function Stop-StackService {
    New-Item -ItemType Directory -Force -Path $ServiceDir | Out-Null
    New-Item -ItemType File -Force -Path $ServiceStop | Out-Null
    $existing = Get-StackServiceProcess
    if ($existing) {
        Stop-Process -Id $existing.ProcessId -Force -ErrorAction SilentlyContinue
        Write-Output "stack service stopped (pid $($existing.ProcessId))"
    }
    Remove-Item -LiteralPath $ServicePid -Force -ErrorAction SilentlyContinue
}

function Invoke-MonitorOnce {
    if (-not (Test-Path -LiteralPath $MonitorScript)) {
        Write-Warning "health monitor script is missing: $MonitorScript"
        return
    }
    & $Python -B $MonitorScript
}

if ($Monitor -or $Watch) {
    if ($Watch) {
        Start-MonitorWatch
    } else {
        Invoke-MonitorOnce
    }
    exit $LASTEXITCODE
}

if ($Stop) {
    Stop-StackService
    Stop-MonitorWatch
    $Arguments = @("-B", "-m", "aureon.launch.master", "--stop")
    & $Python @Arguments
    $code = $LASTEXITCODE
    Invoke-RotateLogs
    exit $code
}

if ($Status) {
    $service = Get-StackServiceProcess
    if ($service) {
        Write-Output "stack service: running as pid $($service.ProcessId)"
    } else {
        Write-Output "stack service: not running"
    }
    $Arguments = @("-B", "-m", "aureon.launch.master", "--status")
    if ($RefreshRegistry) {
        Invoke-EnsureRegistry -Force
    }
    & $Python @Arguments
    $code = $LASTEXITCODE
    Invoke-MonitorOnce
    exit $code
}

if ($EnvStatus) {
    $Arguments = @("-B", "-m", "aureon.launch.master", "--env-status")
    & $Python @Arguments
    exit $LASTEXITCODE
}

# Normal start: bound the logs, refresh generated inventory when needed, start
# the selected organs once, then leave a health monitor watching them.
Remove-Item -LiteralPath $ServiceStop -Force -ErrorAction SilentlyContinue
Invoke-RotateLogs
Invoke-EnsureRegistry -Force:$RefreshRegistry
Invoke-RepoLegacyBoot
$CoreOnlyFlag = Join-Path $ServiceDir "core-only"
$GuardedFlag = Join-Path $ServiceDir "guarded"
$UseCoreOnly = ($CoreOnly -or (Test-Path -LiteralPath $CoreOnlyFlag))
if ($Guarded -or (Test-Path -LiteralPath $GuardedFlag)) {
    $env:AUREON_AUTONOMY_MODE = "guarded"
} elseif (-not $env:AUREON_AUTONOMY_MODE) {
    $env:AUREON_AUTONOMY_MODE = "full"
}
$CoreOnlyList = "organ/hnc_core,organ/hnc_live_daemon,organ/organism_daemon,organ/world_view_analytics_daemon,organ/real_time_data_feeder,organ/schumann_real_daemon,organ/organism_circulation,organ/operator_gateway,organ/unified_market_status,organ/bus_bridge"
$ArmedLiveList = "organ/hnc_core,organ/hnc_live_daemon,organ/organism_daemon,organ/world_view_analytics_daemon,organ/real_time_data_feeder,organ/schumann_real_daemon,organ/solar_system_collector,organ/sero_space_weather,organ/market_stream_feeder,organ/organism_circulation,organ/operator_gateway,organ/frontend_vite,organ/unified_market_status,organ/orca_command_center,organ/bus_bridge,organ/unified_market_trader"
$FullOnlyList = "organ/hnc_core,organ/hnc_live_daemon,organ/organism_daemon,organ/world_view_analytics_daemon,organ/quantum_quackers_mesh,organ/nexus_earth_codex_mesh,organ/fluid_wave_cycle_forensics,organ/global_energy_prediction_engine,organ/repo_legacy_unification,organ/dwc_worker,organ/real_time_data_feeder,organ/schumann_real_daemon,organ/organism_circulation,organ/operator_gateway,organ/frontend_vite,organ/unified_market_status,organ/mind_thought_action_hub,organ/bus_bridge,organ/wave_dashboard"
$Only = if ($UseCoreOnly) { $CoreOnlyList } elseif ($UseArmedLive) { $ArmedLiveList } else { $FullOnlyList }
$Arguments = @(
    "-B", "-m", "aureon.launch.master",
    "--only",
    $Only
)
$prevMasterEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    & $Python @Arguments 2>&1
    $code = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevMasterEap
}
if ($code -eq 0 -and -not $NoMonitor) {
    Start-MonitorWatch
    $prevMonEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        Invoke-MonitorOnce
    } finally {
        $ErrorActionPreference = $prevMonEap
    }
}
exit $code

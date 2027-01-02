#Requires -Version 5.1
<#
.SYNOPSIS
    Runs the full Project HEME local verification suite on Windows.
.DESCRIPTION
    Executes workspace/security policy checks, Blood typecheck, linter, unit/property tests,
    and a dev build + smoke execution of examples/hello_heme into a temporary directory so
    the repository working tree stays completely clean.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\check_all.ps1
#>
[CmdletBinding()]
param(
    [switch]$Release
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

function Resolve-BloodExe {
    $cmd = Get-Command blood -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = Join-Path $env:LOCALAPPDATA 'Programs\Blood\bin\blood.exe'
    if (Test-Path -LiteralPath $fallback) { return $fallback }
    throw "Blood compiler not found on PATH or at '$fallback'. Install Blood v0.0.28 first."
}

function Resolve-PythonExe {
    foreach ($name in @('python', 'python3', 'py')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    throw "Python 3 not found on PATH."
}

$Blood = Resolve-BloodExe
$Python = Resolve-PythonExe

Push-Location $RepoRoot
$TempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("heme-check-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $TempDir | Out-Null

try {
    Write-Host "==> [1/9] Workspace & Security Verification (verify_workspace.py --strict-security)"
    & $Python (Join-Path $RepoRoot 'tools\verify_workspace.py') --strict-security
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [2/9] Blood Version"
    & $Blood --version
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [3/9] Blood Check (workspace)"
    & $Blood check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [4/9] Blood Lint (workspace)"
    & $Blood lint
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [5/9] Blood Test (auto-routed workspace)"
    & $Blood test
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [6/9] Blood Test (--engine native)"
    & $Blood test --engine native
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [7/9] Blood Test (--guard)"
    & $Blood test --guard
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "==> [8/9] Build and run every example, and the crash-recovery program"
    $BuildMode = if ($Release) { '--release' } else { '--dev' }
    foreach ($App in 'hello_heme', 'resilient_worker', 'event_pipeline', 'http_service', 'ai_chat', 'sandboxed_agent', 'workflow_crash') {
        Write-Host "--> heme.$App.main ($BuildMode)"
        $Bin = Join-Path $TempDir "$App.exe"
        & $Blood build $BuildMode "heme.$App.main" -o $Bin
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $Bin
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }

    Write-Host "==> [9/9] Documentation site matches its sources"
    & $Python tools/build_docs_site.py --check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "ALL CHECKS PASSED."
} finally {
    if (Test-Path -LiteralPath $TempDir) {
        Remove-Item -Recurse -Force -LiteralPath $TempDir -ErrorAction SilentlyContinue
    }
    Pop-Location
}

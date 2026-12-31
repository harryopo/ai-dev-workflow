# release-clean.ps1 - ASCII-only thin wrapper for release_clean.py
# Compatible with Windows PowerShell 5.1 and PowerShell 7+ (pure ASCII source: no encoding ambiguity).
# Primary cross-platform usage: python <skill_dir>/scripts/release_clean.py ...
[CmdletBinding()]
param(
  [Parameter(Position = 0)][string]$Path,
  [switch]$Apply,
  [switch]$KeepMemory,
  [string]$Export,
  [string]$Archive,
  [string]$Subskill,
  [switch]$Force,
  [switch]$NoChangelog,
  [switch]$ExcludeEvals,
  [ValidateSet('spec', 'claude-code')][string]$Profile = 'spec',
  [switch]$Json
)

$ErrorActionPreference = 'Stop'
$scriptPath = Join-Path $PSScriptRoot 'release_clean.py'
if (-not (Test-Path -LiteralPath $scriptPath)) {
  Write-Error "[ERROR] Missing Python core script: $scriptPath"
  exit 1
}

$pythonCmd = $env:PYTHON
if ([string]::IsNullOrWhiteSpace($pythonCmd)) { $pythonCmd = 'python' }

$forward = @($scriptPath)
if ($Path) { $forward += @('--source', $Path) }
# Historical note: old -Apply modified source in place. The new core never modifies source in place.
# -Apply is accepted for call compatibility and maps to non-destructive check/export output.
if ($Export) { $forward += @('--export', $Export) }
if ($Archive) { $forward += @('--archive', $Archive) }
if ($Subskill) { $forward += @('--subskill', $Subskill) }
if ($Force -or $Apply) {
  if (-not $Export -and -not $Archive) {
    Write-Host "[WARN] -Apply is ignored without -Export/-Archive: source directories are never modified in place."
  }
  $forward += '--force'
}
if ($NoChangelog) { $forward += '--no-changelog' }
if ($ExcludeEvals) { $forward += '--exclude-evals' }
if ($KeepMemory) {
  Write-Host "[INFO] Source is never modified in place; .dev-memory.md is kept in source and simply excluded from release exports."
}
if ($Profile) { $forward += @('--profile', $Profile) }
if ($Json) { $forward += '--json' }

& $pythonCmd -B @forward
exit $LASTEXITCODE

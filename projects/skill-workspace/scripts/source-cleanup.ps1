# source-cleanup.ps1 - ASCII-only thin wrapper for source_cleanup.py
# Compatible with Windows PowerShell 5.1 and PowerShell 7+ (pure ASCII, no BOM, LF).
[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet('list', 'clone', 'register', 'release', 'stage', 'auto', 'restore', 'purge')]
  [string]$Command = 'list',

  [Parameter(Position = 1)]
  [string]$Target,

  [string]$Root = '.cache/sources',
  [string]$Skill,
  [string]$Url,
  [string]$Name,
  [string]$Purpose = 'dev',
  [int]$OlderThan = 7,
  [switch]$Yes,
  [switch]$DryRun,
  [switch]$Json
)

$ErrorActionPreference = 'Stop'
$scriptPath = Join-Path $PSScriptRoot 'source_cleanup.py'
if (-not (Test-Path -LiteralPath $scriptPath)) {
  Write-Error "[ERROR] Missing Python core script: $scriptPath"
  exit 1
}

$pythonCmd = $env:PYTHON
if ([string]::IsNullOrWhiteSpace($pythonCmd)) { $pythonCmd = 'python' }

$forward = @($scriptPath, $Command, '--root', $Root)
if ($Command -eq 'clone') {
  if (-not $Url) {
    Write-Error "[ERROR] -Url is required for clone"
    exit 2
  }
  $forward += @('--url', $Url)
  if ($Name) { $forward += @('--name', $Name) }
  if ($Purpose) { $forward += @('--purpose', $Purpose) }
} elseif ($Command -eq 'register') {
  $regName = $Name
  if (-not $regName) { $regName = $Target }
  if (-not $regName -or -not $Url) {
    Write-Error "[ERROR] register requires -Target/-Name and -Url"
    exit 2
  }
  $forward += @('--name', $regName, '--url', $Url)
  if ($Purpose) { $forward += @('--purpose', $Purpose) }
} else {
  if ($Target) { $forward += $Target }
}

if ($Skill -and $Command -notin @('clone', 'register')) { $forward += @('--skill', $Skill) }
elseif ($Skill) { $forward += @('--skill', $Skill) }
if ($Yes) { $forward += '--yes' }
if ($DryRun) { $forward += '--dry-run' }
if ($Command -eq 'purge') { $forward += @('--older-than', "$OlderThan") }
if ($Json -and ($Command -eq 'list' -or $Command -eq 'purge')) { $forward += '--json' }

& $pythonCmd -B @forward
exit $LASTEXITCODE

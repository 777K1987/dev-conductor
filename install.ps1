param(
    [Parameter(Mandatory=$true)][string]$Target,
    [string]$Baseline,
    [switch]$Rollback,
    [switch]$DryRun,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyScript = Join-Path $ScriptDir "scripts\install.py"

$PyCmd = if (Get-Command python -ErrorAction SilentlyContinue) { "python" }
         elseif (Get-Command python3 -ErrorAction SilentlyContinue) { "python3" }
         else { throw "未找到 python 或 python3，请先安装 Python 3.10+" }

$CliArgs = @("-X", "utf8", $PyScript, "--target", $Target)
if ($Baseline) { $CliArgs += @("--baseline", $Baseline) }
if ($Rollback) { $CliArgs += "--rollback" }
if ($DryRun) { $CliArgs += "--dry-run" }
if ($Uninstall) { $CliArgs += "--uninstall" }

& $PyCmd @CliArgs
exit $LASTEXITCODE

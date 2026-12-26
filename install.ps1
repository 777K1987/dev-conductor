param(
    [string]$Target = "antigravity",
    [switch]$DryRun,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyScript = Join-Path $ScriptDir "scripts\install.py"

$LocalPy = Join-Path $env:USERPROFILE ".local\bin\python.exe"
$PyCmd = if (Get-Command python -ErrorAction SilentlyContinue) { "python" }
         elseif (Get-Command python3 -ErrorAction SilentlyContinue) { "python3" }
         elseif (Test-Path $LocalPy) { $LocalPy }
         else { throw "未找到 python 或 python3，请先安装 Python 3.10+" }

$CliArgs = @("-X", "utf8", $PyScript, "--target", $Target)
if ($DryRun) { $CliArgs += "--dry-run" }
if ($Uninstall) { $CliArgs += "--uninstall" }

& $PyCmd @CliArgs
exit $LASTEXITCODE

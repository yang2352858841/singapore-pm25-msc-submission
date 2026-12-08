param(
    [switch]$NoBrowser,
    [switch]$Detach,
    [switch]$CheckOnly,
    [string]$EnvironmentPath = '',
    [ValidateRange(1024, 65525)][int]$Port = 8501
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
# Prevent the Python install manager from installing a runtime during discovery.
$env:PYLAUNCHER_ALLOW_INSTALL = '0'
$env:PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
Write-Host '[1/5] 检查 Python（优先 3.12，兼容 3.11，64 位）'

function Test-CompatiblePython([string]$Candidate, [int]$Minor) {
    if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) { return $false }
    if ($Candidate -match '\\Microsoft\\WindowsApps\\') { return $false }
    try {
        & $Candidate -I -c "import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,$Minor) and struct.calcsize(chr(80))==8 else 1)" 2>$null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

$candidates = New-Object 'System.Collections.Generic.List[string]'
if ($EnvironmentPath) { $candidates.Add((Join-Path $EnvironmentPath 'Scripts\python.exe')) }
$candidates.Add((Join-Path $projectRoot '.venv-pm25\Scripts\python.exe'))
$candidates.Add((Join-Path $projectRoot '.venv\Scripts\python.exe'))
# PEP 514 current-user / machine registrations; prefer 3.12 over 3.11.
foreach ($version in @('3.12', '3.11')) {
    foreach ($hive in @('HKCU:', 'HKLM:')) {
        $key = "$hive\Software\Python\PythonCore\$version\InstallPath"
        if (Test-Path -LiteralPath $key) {
            $install = Get-ItemProperty -LiteralPath $key
            if ($install.ExecutablePath) { $candidates.Add([string]$install.ExecutablePath) }
            elseif ($install.'(default)') { $candidates.Add((Join-Path $install.'(default)' 'python.exe')) }
        }
    }
    # Query only installed runtimes. Never call `py -3.x` before confirming it exists.
    $pyCommand = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($pyCommand) {
        $listed = & $pyCommand.Source -0p 2>$null
        foreach ($line in $listed) {
            if ($line -match ('-V:' + [regex]::Escape($version) + '\s+\*?\s*(.+python.exe)\s*$')) {
                $candidates.Add($Matches[1].Trim())
            }
        }
    }
}
foreach ($name in @('python.exe', 'python3.exe')) {
    foreach ($found in @(Get-Command $name -All -ErrorAction SilentlyContinue)) {
        $candidates.Add($found.Source)
    }
}
$selected = $null
foreach ($minor in @(12,11)) {
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-CompatiblePython $candidate $minor) { $selected = $candidate; break }
    }
    if ($selected) { break }
}
if (-not $selected) {
    Write-Host '[失败] 未找到兼容的 64 位 Python 3.12 / 3.11。未安装任何系统软件。'
    Write-Host '请先阅读 scripts\windows_launcher\README_ZH.md 中的 Python 安装说明。'
    Write-Host '官方 Windows 发行渠道：https://www.python.org/downloads/windows/'
    Write-Host '兼容版本的官方安装包：https://www.python.org/downloads/release/python-31210/'
    Write-Host '由您决定并手动确认安装；建议仅为当前用户安装，然后重新双击。'
    exit 2
}
$launcherArgs = @((Join-Path $PSScriptRoot 'launcher.py'), '--port', [string]$Port)
if ($NoBrowser) { $launcherArgs += '--no-browser' }
if ($Detach) { $launcherArgs += '--detach' }
if ($CheckOnly) { $launcherArgs += '--check-only' }
if ($EnvironmentPath) { $launcherArgs += @('--env-dir', $EnvironmentPath) }
& $selected @launcherArgs
exit $LASTEXITCODE

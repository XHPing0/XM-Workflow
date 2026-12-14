$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root 'AF工作流编辑器.exe'
$launcher = Join-Path $root 'AF工作流编辑器_免登录.exe'
$session = (Get-Process -Id $PID).SessionId

function Get-Editors {
    @(Get-Process -Name 'AF工作流编辑器' -ErrorAction SilentlyContinue |
        Where-Object { $_.SessionId -eq $session -and $_.Path -eq $target })
}

function Start-Launcher([string]$argument = '') {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $launcher
    $info.WorkingDirectory = $root
    $info.Arguments = $argument
    $info.UseShellExecute = $false
    [System.Diagnostics.Process]::Start($info)
}

function Wait-Launcher($process) {
    try {
        if (-not $process.WaitForExit(120000)) { throw "启动器超时，PID：$($process.Id)" }
        if ($process.ExitCode -ne 0) { throw '启动器失败，请查看 AF免登录启动日志.txt' }
    } finally { $process.Dispose() }
}

Wait-Launcher (Start-Launcher '--self-test')
$editors = @(Get-Editors)
if ($editors.Count -eq 0) {
    Wait-Launcher (Start-Launcher)
    $editors = @(Get-Editors)
}
if ($editors.Count -ne 1) { throw "测试需要一个编辑器实例，实际数量：$($editors.Count)；不会关闭已有实例。" }
$editorId = $editors[0].Id

function Assert-SingleEditor {
    $current = @(Get-Editors)
    if ($current.Count -ne 1 -or $current[0].Id -ne $editorId) {
        throw '重复打开改变了编辑器进程数量或 PID。'
    }
}

foreach ($index in 1..3) {
    Wait-Launcher (Start-Launcher)
    Assert-SingleEditor
}
$parallel = @(foreach ($index in 1..8) { Start-Launcher })
foreach ($process in $parallel) { Wait-Launcher $process }
Assert-SingleEditor
[ordered]@{ ok = $true; editor_pid = $editorId; serial_launches = 3; parallel_launches = 8 } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot '单实例验证结果.json') -Encoding UTF8
Write-Output "通过：重复打开 3 次、并发打开 8 次，仍为同一个编辑器进程（PID $editorId）。"

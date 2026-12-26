param([Parameter(Mandatory=$true)][ValidateSet("claude","codex")][string]$HostApp, [switch]$Upgrade)
$ErrorActionPreference = "Stop"
$env:UV_UNMANAGED_INSTALL = Join-Path $HOME ".paper-digitizer/uv"
$uv = Join-Path $env:UV_UNMANAGED_INSTALL "uv.exe"
if (!(Test-Path $uv)) {
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("uv-" + [guid]::NewGuid() + ".ps1")
    try {
        Invoke-WebRequest -UseBasicParsing -Uri https://astral.sh/uv/0.9.13/install.ps1 -OutFile $tmp
        & $tmp
    } finally { Remove-Item $tmp -ErrorAction SilentlyContinue }
}
$env:UV_PYTHON_INSTALL_DIR = Join-Path $HOME ".paper-digitizer/python"
& $uv python install --no-bin 3.12
if ($LASTEXITCODE) { throw "Runtime installation failed" }
$runtime = & $uv python find --managed-python --no-project 3.12
if ($LASTEXITCODE) { throw "Python unavailable" }
$options = @($HostApp)
if ($Upgrade) { $options += "--upgrade" }
& $runtime -I (Join-Path $PSScriptRoot "setup_skill.py") @options
exit $LASTEXITCODE

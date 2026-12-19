param(
    [int]$Port = 8089,
    [switch]$Background
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Exe = if ($env:MCPJUNGLE_BIN) { $env:MCPJUNGLE_BIN } else { Join-Path $Root "bin\mcpjungle.exe" }
if (-not (Test-Path $Exe)) {
    throw "MCPJungle binary not found at '$Exe'. Download official release from https://github.com/mcpjungle/MCPJungle/releases or set MCPJUNGLE_BIN."
}
$DataDir = if ($env:MCPJUNGLE_DATA_DIR) { $env:MCPJUNGLE_DATA_DIR } else { Join-Path $Root "data" }
if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}
$DbPath = Join-Path $DataDir "mcpjungle.db"
$ArgsList = @("start", "--host", "127.0.0.1", "--port", "$Port", "--sqlite-db-path", $DbPath)

if ($Background) {
    $LogOut = Join-Path $DataDir "mcpjungle.out.log"
    $LogErr = Join-Path $DataDir "mcpjungle.err.log"
    $Proc = Start-Process -FilePath $Exe -ArgumentList $ArgsList -WindowStyle Hidden -RedirectStandardOutput $LogOut -RedirectStandardError $LogErr -PassThru
    Write-Output "MCPJungle started in background (PID=$($Proc.Id), URL=http://127.0.0.1:$Port/mcp)"
} else {
    & $Exe @ArgsList
}

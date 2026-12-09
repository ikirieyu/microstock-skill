<#
.SYNOPSIS
  Launch VectorCraft desktop app with the MCP/JSON control channel enabled on port 7979.
.DESCRIPTION
  When VectorCraft is started with `--control 7979`, the Antigravity `vectorcraft` MCP server
  automatically connects to the live desktop window so you can watch vector paths, colors,
  and exports happen directly on screen.
#>
param(
    [int]$Port = 7979,
    [string]$File = ""
)

$vcExe = "C:\Program Files\ArtCraft\VectorCraft\vectorcraft.exe"
if (-not (Test-Path $vcExe)) {
    Write-Error "VectorCraft not found at $vcExe"
    exit 1
}

$argsList = @("--new-instance", "--control", $Port.ToString())
if ($File -and (Test-Path $File)) {
    $argsList += (Resolve-Path $File).Path
}

Start-Process -FilePath $vcExe -ArgumentList $argsList
Write-Host "Started VectorCraft on control port $Port."

param(
    [string]$PluginRoot = "$env:USERPROFILE\.gemini\config\plugins\learn-graph",
    [string]$SeedWorkspace = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$HtmlSource = Join-Path $RepoRoot "ui\dashboard.html"

if ((Get-Command npm -ErrorAction SilentlyContinue) -and (Test-Path (Join-Path $RepoRoot "ui\node_modules"))) {
    Write-Host "Building single-file UI bundle..."
    Push-Location (Join-Path $RepoRoot "ui")
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "UI build failed" }
    Pop-Location
    Copy-Item (Join-Path $RepoRoot "ui\dist\index.html") $HtmlSource -Force
} elseif (-not (Test-Path $HtmlSource)) {
    Write-Host "Building single-file UI bundle (installing npm dependencies)..."
    Push-Location (Join-Path $RepoRoot "ui")
    npm install
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "UI build failed" }
    Pop-Location
    Copy-Item (Join-Path $RepoRoot "ui\dist\index.html") $HtmlSource -Force
} else {
    Write-Host "Using prebuilt ui\dashboard.html (run 'npm run build' in ui\ to rebuild)."
}

Write-Host "Installing plugin files to $PluginRoot ..."
New-Item -ItemType Directory -Force -Path $PluginRoot, `
    (Join-Path $PluginRoot "server"), `
    (Join-Path $PluginRoot "ui"), `
    (Join-Path $PluginRoot "assets"), `
    (Join-Path $PluginRoot "skills") | Out-Null

Copy-Item (Join-Path $RepoRoot "plugin.json") $PluginRoot -Force
Copy-Item (Join-Path $RepoRoot "mcp_config.json") $PluginRoot -Force
Copy-Item (Join-Path $RepoRoot "run-server.cmd") $PluginRoot -Force
Copy-Item (Join-Path $RepoRoot "README.md") $PluginRoot -Force
Copy-Item (Join-Path $RepoRoot "assets\*") (Join-Path $PluginRoot "assets") -Force -Recurse
Copy-Item (Join-Path $RepoRoot "server\*.py") (Join-Path $PluginRoot "server") -Force
Copy-Item $HtmlSource (Join-Path $PluginRoot "ui\dashboard.html") -Force
Copy-Item (Join-Path $RepoRoot "skills\*") (Join-Path $PluginRoot "skills") -Force -Recurse

$VenvPython = Join-Path $PluginRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating self-contained Python venv in $PluginRoot\.venv ..."
    python -m venv (Join-Path $PluginRoot ".venv")
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
    & (Join-Path $PluginRoot ".venv\Scripts\pip.exe") install "mcp>=1.10.0"
    if ($LASTEXITCODE -ne 0) { throw "pip install mcp failed" }
}

if ($SeedWorkspace -and (Test-Path (Join-Path $SeedWorkspace "learn"))) {
    Write-Host "Registering initial workspace: $SeedWorkspace"
    $DataDir = Join-Path $env:USERPROFILE ".gemini\antigravity\plugin_data\learn-graph"
    New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
    & $VenvPython -c "import sys; sys.path.insert(0, r'$PluginRoot'); from pathlib import Path; from server.storage import WorkspaceRegistry; WorkspaceRegistry(Path(r'$DataDir'), r'$SeedWorkspace')"
}

Write-Host "Done! Learn Graph installed at $PluginRoot"

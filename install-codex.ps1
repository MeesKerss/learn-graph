param(
    [string]$CodexSkillsDir = "$env:USERPROFILE\.codex\skills"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

New-Item -ItemType Directory -Force -Path $CodexSkillsDir | Out-Null
Copy-Item (Join-Path $RepoRoot "skills\learn-graph-setup") $CodexSkillsDir -Force -Recurse
Copy-Item (Join-Path $RepoRoot "skills\learn-graph-session") $CodexSkillsDir -Force -Recurse

Write-Host "Installed learn-graph-setup and learn-graph-session skills to $CodexSkillsDir"
Write-Host "Next: paste codex.config.toml.example into $env:USERPROFILE\.codex\config.toml to enable MCP tools,"
Write-Host "and run '.\.venv\Scripts\python.exe server\main.py --web' for the live browser dashboard."

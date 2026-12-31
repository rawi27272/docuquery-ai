# Publish only this source project to a NEW public repository under the requested account.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "Install GitHub CLI from https://cli.github.com/." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Install Git for Windows first." }
gh auth status --hostname github.com
if ($LASTEXITCODE -ne 0) {
    gh auth login --hostname github.com --git-protocol https --web
    if ($LASTEXITCODE -ne 0) { throw "GitHub login failed." }
}
$user = (gh api user --jq ".login").Trim()
if ($LASTEXITCODE -ne 0 -or $user -ne "rawi27272") { throw "Switch to rawi27272 before publishing (current account: $user)." }
gh repo view rawi27272/docuquery-ai --json nameWithOwner
if ($LASTEXITCODE -eq 0) {
    Write-Host "Repository already exists. No overwrite or push was attempted."
    exit 0
}
if (-not (Test-Path ".git")) {
    git init -b main
    if ($LASTEXITCODE -ne 0) { throw "git init failed." }
}
git add .
if ($LASTEXITCODE -ne 0) { throw "git add failed." }
git diff --cached --quiet
if ($LASTEXITCODE -eq 1) {
    git commit -m "Build DocuQuery AI document intelligence system"
    if ($LASTEXITCODE -ne 0) { throw "Commit failed. Configure your Git user name/email and retry." }
}
git branch -M main
if ($LASTEXITCODE -ne 0) { throw "Failed to configure main branch." }
gh repo create rawi27272/docuquery-ai --public --source . --remote origin --push --description "Evidence-grounded PDF question answering with FastAPI, Streamlit, MiniLM and FAISS"
if ($LASTEXITCODE -ne 0) { throw "Creation/push failed. Inspect the message above; no force-push was attempted." }
Write-Host "Published: https://github.com/rawi27272/docuquery-ai"

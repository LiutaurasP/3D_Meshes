# Windows, DATA ACCOUNT: install a version that is not on GitHub, from a .bundle file.
#     powershell -ExecutionPolicy Bypass -File scripts\install_local_copy.ps1 C:\Users\Public\<file>.bundle
# The code in it will run next to the data: only install a file a team member gave you.
param([Parameter(Mandatory = $true)][string]$Bundle)
$ErrorActionPreference = "Stop"
$App = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path $Bundle)) { throw "There is no file $Bundle" }
if (git -C $App status --porcelain --untracked-files=no) { throw "The app's files were changed in this account, so nothing was installed." }
$Branch = (git bundle list-heads $Bundle | Where-Object { $_ -match " refs/heads/" } | Select-Object -First 1).Split(" ")[1]
git -C $App fetch --quiet $Bundle $Branch
if ($LASTEXITCODE -ne 0) { throw "The copy could not be read." }
git -C $App checkout --quiet -B local-copy FETCH_HEAD
if ($LASTEXITCODE -ne 0) { throw "The copy could not be installed." }
Write-Host ("Installed: " + (git -C $App log -1 --format="%h %s"))
Write-Host "Close the app if it is open, then start it again."

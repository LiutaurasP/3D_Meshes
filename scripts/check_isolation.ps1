# Windows. Run in your USUAL account (where you code), in a normal window, NOT "as administrator":
#     powershell -ExecutionPolicy Bypass -File scripts\check_isolation.ps1 subdron
# It only checks whether the account's Documents folder is closed to you. It prints no file names.
param([string]$UserName = "subdron")
$Folder = Join-Path (Split-Path -Parent $HOME) "$UserName\Documents"
$me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if ($me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { Write-Host "FAIL: this window runs as administrator."; exit 1 }
if ($env:USERNAME -eq $UserName) { Write-Host "FAIL: run this in your usual account, not the data account."; exit 1 }
if (-not (Get-LocalUser -Name $UserName -ErrorAction SilentlyContinue)) { Write-Host "FAIL: there is no local account called $UserName."; exit 1 }
try {
    Get-ChildItem -LiteralPath $Folder -ErrorAction Stop | Out-Null
    Write-Host "FAIL: this account can open $Folder. Do not put data there yet."
    exit 1
} catch [System.UnauthorizedAccessException] {
    Write-Host "OK: $Folder is closed to this account."
    Write-Host "If Explorer ever offers to 'Continue' into that folder, do not: it opens it to you for good."
    Write-Host "This does not look for copies elsewhere (Downloads, mail, cloud, shared folders, USB drives)."
} catch {
    Write-Host "UNKNOWN: could not check ($($_.Exception.Message)). Do not put data there yet."
    exit 1
}

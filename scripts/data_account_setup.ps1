# Windows. Run in the DATA ACCOUNT, from the copy of the code there:
#     powershell -ExecutionPolicy Bypass -File "$HOME\Documents\3D_Meshes\scripts\data_account_setup.ps1"
# Safe to run again. Holds no data, uploads nothing (it downloads Python packages).
$ErrorActionPreference = "Stop"
$App = Split-Path -Parent $PSScriptRoot
$Data = Join-Path $HOME "Documents\Subdron data"
function Check($What) { if ($LASTEXITCODE -ne 0) { throw "$What failed (see above)." } }

Write-Host "1/3  Installing the Python packages. This can take several minutes..."
if (-not (Test-Path "$App\.venv")) { py -3.12 -m venv "$App\.venv"; Check "Making the Python environment" }
& "$App\.venv\Scripts\python.exe" -m pip install --quiet --upgrade pip; Check "Updating pip"
& "$App\.venv\Scripts\python.exe" -m pip install -r "$App\requirements.txt"; Check "Installing the packages"

Write-Host "2/3  Making the data folder and telling the app about it..."
New-Item -ItemType Directory -Force -Path $Data | Out-Null
[IO.File]::WriteAllText((Join-Path $HOME ".subdron_data_folder"), $Data)
git -C $App config core.hooksPath .githooks; Check "Switching on the data guard"
git -C $App remote set-url --push origin "no-pushing-from-the-data-account"

Write-Host "3/3  Putting a launcher on the Desktop..."
$Launcher = Join-Path ([Environment]::GetFolderPath("Desktop")) "Subdron Sonar Studio.bat"
Set-Content -Path $Launcher -Encoding Default -Value "@echo off`r`ncd /d `"$App`"`r`n.venv\Scripts\python.exe app.py"

Write-Host "`nDone.`nPut the data in:  $Data`nStart the app with 'Subdron Sonar Studio' on the Desktop."

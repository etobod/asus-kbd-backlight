# Build standalone Windows executables with PyInstaller. Output (not committed):
#   .\asus-kbd-backlight.exe        one file, NO console, self-elevating - the user artifact
#   .\asus-kbd-backlight-debug.exe  one file, WITH console + live log - for testing
#
# Neither build carries --uac-admin. Both start asInvoker and re-launch
# themselves elevated once through ShellExecuteW "runas", the same code
# path a source checkout takes. A requireAdministrator manifest would also
# elevate the settings window, which runs from this same exe with --settings
# and must stay unelevated - and Explorer would raise a UAC prompt
# every time it is opened from the tray.
#
#   py -m pip install pyinstaller
#   .\scripts\build.ps1

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

# Resolve a Python interpreter without assuming it is on PATH, and skip the
# Microsoft Store "App execution alias" stub under WindowsApps (it prints
# "Python was not found" and exits 0, which would make every build a silent no-op).
function Test-RealPython($exe) {
    if (-not $exe) { return $false }
    try { & $exe -c "import sys" 2>$null } catch { return $false }
    return ($LASTEXITCODE -eq 0)
}

$py = $null
$candidates = @(
    "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
)
foreach ($name in "py", "python3", "python") {
    $src = (Get-Command $name -ErrorAction SilentlyContinue).Source
    if ($src -and $src -notmatch '\\WindowsApps\\') { $candidates += $src }
}
# An explicit interpreter (the release workflow's setup-python) goes first.
if ($env:PYTHON) { $candidates = @($env:PYTHON) + $candidates }
foreach ($c in $candidates) {
    if ((Test-Path $c) -and (Test-RealPython $c)) { $py = $c; break }
}
if (-not $py) { throw "No usable Python interpreter found (Store alias stubs are ignored)." }
Write-Host "Using interpreter: $py"

$root = (Get-Location).Path

$icons = "src\asus_kbd_backlight\assets"
if (-not ((Test-Path "$icons\icon.ico") -and (Test-Path "$icons\icon-paused.ico"))) {
    & $py scripts\make-icon.py
    if ($LASTEXITCODE -ne 0) { throw "make-icon.py failed" }
}

# --add-data / --icon sources are resolved relative to the .spec file, which
# --specpath puts under build\; give them absolute paths so they still point at
# the package's assets\.
$common = @(
    "--onefile", "--clean", "--noconfirm",
    "--paths", "src",
    "--distpath", "build\dist", "--workpath", "build\work", "--specpath", "build",
    # tray + settings-window icons, resolved at runtime via sys._MEIPASS; only
    # the two .ico files (package data, see paths.asset_dir)
    "--icon", "$root\$icons\icon.ico",
    "--add-data", "$root\$icons\icon.ico;assets",
    "--add-data", "$root\$icons\icon-paused.ico;assets",
    # lazily imported (backlight.py / autostart.py), so PyInstaller can miss them
    "--hidden-import", "win32com.client",
    "--hidden-import", "pythoncom",
    "--hidden-import", "pywintypes",
    # customtkinter (below) already pulls tkinter in; kept explicit so the
    # Tcl/Tk runtime data always rides along via PyInstaller's tkinter hook
    "--hidden-import", "tkinter",
    # the settings window's toolkit, also imported lazily; its theme JSON and
    # fonts are package data PyInstaller only picks up when told to
    "--hidden-import", "customtkinter",
    "--collect-data", "customtkinter",
    # first-party modules reached only through function-level imports in app.py
    "--hidden-import", "asus_kbd_backlight.app_settings",
    "--hidden-import", "asus_kbd_backlight.autostart",
    "--hidden-import", "asus_kbd_backlight.tray",
    "--hidden-import", "asus_kbd_backlight.elevate"
)

& $py -m PyInstaller @common --noconsole --name asus-kbd-backlight `
    src\asus_kbd_backlight\__main__.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed for asus-kbd-backlight" }
Copy-Item build\dist\asus-kbd-backlight.exe .\asus-kbd-backlight.exe -Force

& $py -m PyInstaller @common --console --name asus-kbd-backlight-debug `
    src\asus_kbd_backlight\__main__.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed for asus-kbd-backlight-debug" }
Copy-Item build\dist\asus-kbd-backlight-debug.exe .\asus-kbd-backlight-debug.exe -Force

Write-Host "Built .\asus-kbd-backlight.exe and .\asus-kbd-backlight-debug.exe" -ForegroundColor Green

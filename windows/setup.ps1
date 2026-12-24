# Specialists for Windows: setup. Runs after the installer, and again from the Start menu item
# "Specialists setup". Safe to run any number of times: it only adds what is missing.
#  1. Python 3 with tkinter (installed with winget if missing)
#  2. Ollama, the program that runs the AI models (installed with winget if missing)
#  3. AI models that fit this computer's memory, and settings.txt
#  4. Desktop and Start menu shortcuts, and the "specialists" command for terminals
# Keep this file plain ASCII: Windows PowerShell 5 reads it in the old code page.

$ErrorActionPreference = "Stop"
$App = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Host.UI.RawUI.WindowTitle = "Specialists setup"

function Say($text) { Write-Host ""; Write-Host $text -ForegroundColor Cyan }
function Done($text) { Write-Host "  $text" -ForegroundColor Green }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")
}
function Have-Winget { return [bool](Get-Command winget -ErrorAction SilentlyContinue) }

function Find-Python {
    $tries = @()
    if (Get-Command py -ErrorAction SilentlyContinue) { $tries += ,@("py", "-3") }
    foreach ($p in @(Get-Command python -All -ErrorAction SilentlyContinue)) {
        if ($p.Source -notlike "*WindowsApps*") { $tries += ,@($p.Source) }   # skip the Microsoft Store stand-in
    }
    foreach ($v in @("313", "312", "311", "310")) {
        $guess = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\python.exe"
        if (Test-Path $guess) { $tries += ,@($guess) }
    }
    foreach ($t in $tries) {
        try {
            $exe = $t[0]; $rest = @($t | Select-Object -Skip 1)
            $out = & $exe @rest -c "import sys, tkinter; assert sys.version_info >= (3, 10); print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $out) { return ($out | Select-Object -Last 1).Trim() }
        } catch { }
    }
    return $null
}

function Find-Ollama {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $guess = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
    if (Test-Path $guess) { return $guess }
    return $null
}

function Ollama-Answers {
    try { Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3 | Out-Null; return $true }
    catch { return $false }
}

try {
    Write-Host "Specialists setup" -ForegroundColor White
    Write-Host "Folder: $App"

    # ---------- 1. Python ----------
    Say "1. Python"
    $Python = Find-Python
    if (-not $Python) {
        if (-not (Have-Winget)) {
            throw "Python 3 isn't installed, and winget (Windows' app installer) isn't available to install it. Install Python 3.12 from python.org (tick 'tcl/tk'), then run 'Specialists setup' from the Start menu."
        }
        Write-Host "  Installing Python 3.12 (a few minutes)..."
        winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
        Refresh-Path
        $Python = Find-Python
        if (-not $Python) { throw "Python was installed but can't be found yet. Restart the computer, then run 'Specialists setup' from the Start menu." }
    }
    Done "Python: $Python"
    $Pythonw = Join-Path (Split-Path $Python) "pythonw.exe"
    if (-not (Test-Path $Pythonw)) { $Pythonw = $Python }

    # ---------- 2. Ollama ----------
    Say "2. Ollama (runs the AI models)"
    $Ollama = Find-Ollama
    if (-not $Ollama) {
        if (-not (Have-Winget)) {
            throw "Ollama isn't installed, and winget isn't available to install it. Install it from ollama.com, then run 'Specialists setup' from the Start menu."
        }
        Write-Host "  Installing Ollama (a few minutes)..."
        winget install -e --id Ollama.Ollama --silent --accept-package-agreements --accept-source-agreements
        Refresh-Path
        $Ollama = Find-Ollama
        if (-not $Ollama) { throw "Ollama was installed but can't be found yet. Restart the computer, then run 'Specialists setup' from the Start menu." }
    }
    if (-not (Ollama-Answers)) {
        Write-Host "  Starting Ollama..."
        $appExe = Join-Path (Split-Path $Ollama) "ollama app.exe"
        if (Test-Path $appExe) { Start-Process $appExe } else { Start-Process $Ollama -ArgumentList "serve" -WindowStyle Hidden }
        for ($i = 0; $i -lt 30 -and -not (Ollama-Answers); $i++) { Start-Sleep -Seconds 1 }
        if (-not (Ollama-Answers)) { throw "Ollama doesn't answer. Start Ollama from the Start menu, then run 'Specialists setup' again." }
    }
    Done "Ollama: $Ollama"

    # ---------- 3. Models and settings ----------
    Say "3. AI models"
    $ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
    $vram = 0; $card = "no NVIDIA card found"
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if (-not $smi -and (Test-Path "$env:SystemRoot\System32\nvidia-smi.exe")) { $smi = Get-Item "$env:SystemRoot\System32\nvidia-smi.exe" }
    if ($smi) {
        try {
            $line = (& $smi.Source --query-gpu=name,memory.total --format=csv,noheader,nounits | Select-Object -First 1)
            $name, $mib = $line -split ",\s*"
            $vram = [math]::Round([double]$mib / 1024); $card = "$name, $vram GB"
        } catch { }
    }
    Write-Host "  This computer: $ram GB of memory; graphics card: $card"
    if ($ram + $vram -ge 30) {
        $plan = "gemma4:26b"; $code = "qwen3-coder:30b"
        Write-Host "  Enough for the same models as on Linux:"
    } elseif ($ram + $vram -ge 20) {
        $plan = "gemma4:e4b"; $code = "qwen2.5-coder:14b"
        Write-Host "  Not enough for the big models (they need about 30 GB together with the card), so smaller ones:"
    } else {
        $plan = "gemma4:e4b"; $code = "qwen2.5-coder:7b"
        Write-Host "  Little memory, so small models:"
    }
    Write-Host "    planning, art, reviews, stories: $plan"
    Write-Host "    building and fixing code:        $code"
    Write-Host "  (You can change them later in the window's Settings tab.)"

    $have = @()
    try { $have = (Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags").models | ForEach-Object { $_.name } } catch { }
    $missing = @($plan, $code | Select-Object -Unique | Where-Object { $have -notcontains $_ })
    if ($missing.Count -gt 0) {
        $answer = Read-Host "  Download $($missing -join ' and ') now? Several GB; it can take a while. [Y/n]"
        if ($answer -notmatch "^[nN]") {
            foreach ($m in $missing) {
                Write-Host "  Downloading $m ..."
                & $Ollama pull $m
                if ($LASTEXITCODE -ne 0) { Write-Host "  The download of $m didn't finish. Run 'Specialists setup' again to retry." -ForegroundColor Yellow }
            }
        } else {
            Write-Host "  Skipped. Run 'Specialists setup' from the Start menu when you want them."
        }
    } else {
        Done "The models are already downloaded."
    }

    $settings = Join-Path $App "settings.txt"
    if (Test-Path $settings) {
        Done "Kept your settings.txt (models in it are unchanged)."
    } else {
        $text = @(
            "# Which model every specialist uses (unless a specialist file names its own)",
            "model: $plan",
            "ollama_url: http://127.0.0.1:11434",
            "# How much the model can hold at once, in tokens (request + plan + code + answer)",
            "context_size: 32768",
            "model_builder: $code",
            "model_builder_multi: $code",
            "model_fixer: $code",
            "model_fixer_multi: $code",
            "# In a small test of Godot code the planning model did better than the small coding models",
            "model_builder_godot: $plan",
            "model_fixer_godot: $plan",
            "# claude: when a Godot game is stuck, ask Claude Code online (uses your own Claude plan; see README)",
            "online_helper: off"
        ) -join "`r`n"
        [IO.File]::WriteAllText($settings, $text + "`r`n", (New-Object Text.UTF8Encoding $false))
        Done "Wrote settings.txt"
    }

    # ---------- 4. Shortcuts and the terminal command ----------
    Say "4. Shortcuts"
    $shell = New-Object -ComObject WScript.Shell
    $places = @([Environment]::GetFolderPath("Desktop"), (Join-Path ([Environment]::GetFolderPath("Programs")) ""))
    foreach ($folder in $places) {
        $link = $shell.CreateShortcut((Join-Path $folder "Specialists.lnk"))
        $link.TargetPath = $Pythonw
        $link.Arguments = "-X utf8 `"$App\specialists_window.py`""
        $link.WorkingDirectory = $App
        $link.IconLocation = "$App\windows\specialists.ico"
        $link.Description = "Build games with your local AI models"
        $link.Save()
    }
    Done "Desktop and Start menu: Specialists"

    $cmdText = "@`"$Python`" -X utf8 `"%~dp0specialists.py`" %*"
    [IO.File]::WriteAllText((Join-Path $App "specialists.cmd"), $cmdText + "`r`n", (New-Object Text.ASCIIEncoding))
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $userPath) { $userPath = "" }
    if (-not (($userPath -split ";") -contains $App)) {
        [Environment]::SetEnvironmentVariable("Path", (($userPath.TrimEnd(";") + ";" + $App).TrimStart(";")), "User")
    }
    Done "In a new terminal you can type:  specialists status"

    Say "All done. Start Specialists from the desktop icon."
} catch {
    Write-Host ""
    Write-Host "Setup stopped: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""
Read-Host "Press Enter to close this window"

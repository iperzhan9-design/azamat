# Ставит или чинит Азамата в одну папку, ничего не копируя руками.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072 } catch {}
$base = 'https://raw.githubusercontent.com/iperzhan9-design/azamat/main/'
if ($env:AZAMAT_BASE) { $base = $env:AZAMAT_BASE }
$target = 'C:\azamat'
if ($env:AZAMAT_TARGET) { $target = $env:AZAMAT_TARGET }
try {
    Write-Host 'Ставлю Азамата. Ничего не нажимайте.'
    # закрыть запущенных Азаматов, чтобы файлы заменились
    if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
        Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like '*azamat.py*' } |
            ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Get-CimInstance Win32_Process -Filter "Name='piper.exe'" |
            ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    }
    try { New-Item -ItemType Directory -Force -Path $target | Out-Null }
    catch { $target = Join-Path $env:USERPROFILE 'azamat'; New-Item -ItemType Directory -Force -Path $target | Out-Null }
    # новая версия
    $temp = Join-Path ([IO.Path]::GetTempPath()) ('azamat_' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $temp | Out-Null
    $zip = Join-Path $temp 'a.zip'
    $stamp = '?t=' + [DateTime]::UtcNow.Ticks
    Invoke-WebRequest -UseBasicParsing -Uri ($base + 'version.json' + $stamp) -OutFile (Join-Path $temp 'v.json')
    Invoke-WebRequest -UseBasicParsing -Uri ($base + 'azamat_update.zip' + $stamp) -OutFile $zip
    $info = Get-Content -Raw (Join-Path $temp 'v.json') | ConvertFrom-Json
    if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $info.sha256) { throw 'Файл скачался с ошибкой. Запустите ещё раз через пять минут.' }
    Expand-Archive -Path $zip -DestinationPath $temp -Force
    # старые копии: взять оттуда настройки, голос и модель речи, если здесь их нет. Старые папки не удаляются.
    $places = @($env:USERPROFILE + '\Desktop', $env:USERPROFILE + '\Downloads', $env:USERPROFILE + '\Documents',
                $env:USERPROFILE + '\OneDrive', $env:USERPROFILE + '\azamat', 'C:\azamat')
    if ($env:AZAMAT_OLD) { $places = @($env:AZAMAT_OLD) }
    $old = @($places | Where-Object { Test-Path $_ } | ForEach-Object {
        Get-ChildItem -Path $_ -Filter 'azamat.py' -File -Recurse -Depth 5 -ErrorAction SilentlyContinue } |
        Where-Object { $_.DirectoryName -ne $target -and $_.DirectoryName -notlike '*\backup' } |
        Sort-Object LastWriteTime -Descending | ForEach-Object { $_.DirectoryName } | Select-Object -Unique)
    $wanted = @{ 'model' = 'am/final.mdl'; 'voice' = 'voice.onnx'; 'commands.json' = ''; 'tasks.json' = ''; 'notes.txt' = '';
                 'ideas.txt' = ''; 'reminders.json' = '' }
    foreach ($name in $wanted.Keys) {
        $here = Join-Path $target $name
        $proof = $here
        if ($wanted[$name]) { $proof = Join-Path $here $wanted[$name] }
        if (Test-Path $proof) { continue }
        foreach ($folder in $old) {
            $there = Join-Path $folder $name
            $check = $there
            if ($wanted[$name]) { $check = Join-Path $there $wanted[$name] }
            if (Test-Path $check) {
                if (Test-Path $here) { Remove-Item -Recurse -Force $here }
                Copy-Item -Recurse -Path $there -Destination $here
                Write-Host ('Взял из старой папки: ' + $name)
                break
            }
        }
    }
    Copy-Item -Path (Join-Path (Join-Path $temp 'azamat') '*') -Destination $target -Force
    Remove-Item -Recurse -Force $temp
    # ярлыки
    if (-not $env:AZAMAT_TEST) {
        $shell = New-Object -ComObject WScript.Shell
        $links = @([Environment]::GetFolderPath('Desktop') + '\Azamat.lnk')
        $auto = [Environment]::GetFolderPath('Startup') + '\Azamat.lnk'
        if (Test-Path $auto) { $links += $auto }
        foreach ($path in $links) {
            $link = $shell.CreateShortcut($path)
            $link.TargetPath = Join-Path $target 'start.bat'
            $link.WorkingDirectory = $target
            $link.Save()
        }
        Start-Process -FilePath (Join-Path $target 'start.bat') -WorkingDirectory $target
    }
    Write-Host ('Готово: версия ' + $info.version + ', папка ' + $target)
    Write-Host 'Дальше запускайте Азамата ярлыком Azamat на рабочем столе.'
} catch {
    Write-Host ('Не получилось: ' + $_.Exception.Message)
    if (-not $env:AZAMAT_TEST) { Read-Host 'Нажмите Enter' }
}

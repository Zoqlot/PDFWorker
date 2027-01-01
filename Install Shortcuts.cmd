@echo off
set "PDFWORKER_HOME=%~dp0"
powershell -NoProfile -Command "$p=$env:PDFWORKER_HOME; $s=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('DesktopDirectory'),[Environment]::GetFolderPath('Programs'))) { $l=$s.CreateShortcut((Join-Path $d 'PDFWorker.lnk')); $l.TargetPath=(Join-Path $p 'runtime\pythonw.exe'); $l.Arguments=([char]34)+(Join-Path $p 'app.py')+([char]34); $l.WorkingDirectory=$p; $l.IconLocation=(Join-Path $p 'PDFWorker-Logo.ico')+',0'; $l.Save() }"
pause

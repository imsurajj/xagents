Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\x_agent"
' Launch app.py (Dashboard + Controller) with window mode 0 (hidden)
WshShell.Run "python app.py", 0, False
' Launch the background daemon loop with window mode 0 (hidden)
WshShell.Run "python core\x_daemon.py", 0, False

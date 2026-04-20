@echo off
echo Building mirror_connect.exe...
pip install pyinstaller --quiet
pyinstaller --onefile --console --name mirror_connect mirror_connect.py
echo.
echo Done! Find mirror_connect.exe in the dist\ folder.
pause

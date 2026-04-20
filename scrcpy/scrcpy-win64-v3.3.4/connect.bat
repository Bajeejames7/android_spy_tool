@echo off
title scrcpy - Android Screen Mirror
echo ============================================
echo   scrcpy v3.3.4 - Internet Screen Mirror
echo ============================================
echo.

:menu
echo How do you want to connect?
echo.
echo  [1] USB (phone plugged in)
echo  [2] Same Wi-Fi network (wireless ADB)
echo  [3] Over the internet (remote IP)
echo  [4] Exit
echo.
set /p choice="Choose (1-4): "

if "%choice%"=="1" goto usb
if "%choice%"=="2" goto wifi
if "%choice%"=="3" goto internet
if "%choice%"=="4" exit
goto menu

:usb
echo.
echo Connecting via USB...
echo Make sure USB Debugging is enabled on your phone.
echo.
scrcpy.exe --video-bit-rate=8M --max-fps=60 --turn-screen-off
goto end

:wifi
echo.
set /p device_ip="Enter your phone's IP address (e.g. 192.168.1.50): "
echo.
echo Pairing via ADB over Wi-Fi...
adb.exe connect %device_ip%:5555
scrcpy.exe --video-bit-rate=8M --max-fps=60 --turn-screen-off
goto end

:internet
echo.
echo For internet access, your phone needs to have ADB over TCP exposed.
echo Steps on your phone:
echo   1. Enable Developer Options ^> USB Debugging
echo   2. Connect USB once and run: adb tcpip 5555
echo   3. Use a port-forwarding tool (e.g. ngrok) or open port 5555 on your router
echo.
set /p remote_ip="Enter remote IP or hostname: "
set /p remote_port="Enter port (default 5555): "
if "%remote_port%"=="" set remote_port=5555
echo.
echo Connecting to %remote_ip%:%remote_port%...
adb.exe connect %remote_ip%:%remote_port%
if errorlevel 1 (
    echo Failed to connect. Check IP, port, and that ADB is listening on the phone.
    pause
    goto menu
)
scrcpy.exe --video-bit-rate=8M --max-fps=60 --turn-screen-off
goto end

:end
echo.
echo Session ended.
pause
goto menu

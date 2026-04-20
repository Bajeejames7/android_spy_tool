# Screen Mirror

Auto-connect Android screen to Windows over Wi-Fi or internet. No USB cable needed after setup.

---

## One-Time Setup

### 1. Install the Android App

- Open `android-app/` in Android Studio
- Build and install the APK on your phone
- Open the app once — it starts the background service automatically

### 2. Set App as Device Owner (gives system-level ADB control)

This is a one-time command. You need ADB on your PC for this step only.

If you have ADB available (or use the included one in scrcpy folder):

```
adb shell dpm set-device-owner com.screenmirror.app/.MirrorDeviceAdminReceiver
```

> Note: Your phone must have NO other accounts or must be freshly set up for device owner to work.
> If it fails, use the "Enable Device Admin" button in the app instead — slightly less automation but still works.

### 3. Enable Wireless Debugging on Phone (if not Device Owner)

Settings → Developer Options → Wireless Debugging → ON

---

## Daily Use

### On your phone:
- Just leave the Screen Mirror app installed. It auto-starts on boot.

### On Windows:
- Run `windows-client/mirror_connect.py` (or the built `mirror_connect.exe`)
- It scans your network, finds the phone, connects ADB, and launches scrcpy automatically

---

## Internet (Remote) Access

For connecting over the internet (not same Wi-Fi):

1. On your router, forward port **5555** (TCP) to your phone's local IP
2. On Windows, run `mirror_connect.py` and enter your public IP when prompted

Or use [ngrok](https://ngrok.com) for a quick tunnel:
```
ngrok tcp 5555
```
Then enter the ngrok address when prompted.

---

## Build Windows EXE

To make a standalone double-click `.exe`:
```
cd windows-client
build_exe.bat
```
Requires Python installed. The exe will be in `windows-client/dist/`.

---

## Project Structure

```
android-app/        Android Studio project (Kotlin)
windows-client/     Python auto-connect script
scrcpy/             scrcpy v3.3.4 binaries
```

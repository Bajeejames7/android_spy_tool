"""Simulates a phone check-in to test the PC server."""
import socket, json, time

payload = json.dumps({
    "app": "ScreenMirror",
    "token": "screenmirror-secret-2024",
    "ip": "192.168.1.50",
    "adb_port": 5555,
    "version": "1.0"
})

s = socket.create_connection(("127.0.0.1", 37320), timeout=5)
s.sendall((payload + "\n").encode())
time.sleep(1)
response = s.recv(1024).decode()
s.close()
print("Server response:", response)

import socket
import threading
import time
import webbrowser
import uvicorn
import app

HOST, PORT = "127.0.0.1", 8765

def run_server():
    uvicorn.run(app.app, host=HOST, port=PORT, log_level="warning")

threading.Thread(target=run_server, daemon=True).start()
for _ in range(80):
    try:
        with socket.create_connection((HOST, PORT), timeout=0.2): break
    except OSError: time.sleep(0.1)
webbrowser.open(f"http://{HOST}:{PORT}")
try:
    while True: time.sleep(1)
except KeyboardInterrupt: pass

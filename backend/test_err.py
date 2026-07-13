import asyncio
import threading
import time
import requests
# pyrefly: ignore [missing-import]
import websockets
# pyrefly: ignore [missing-import]
import uvicorn
from main import app

def run_server():
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")

async def test_client():
    await asyncio.sleep(2)  # Wait for server to start
    
    # 1. Login to get token
    login_url = "http://127.0.0.1:8000/auth/login"
    login_data = {"username": "admin", "password": "admin123"}
    response = requests.post(login_url, data=login_data)
    if response.status_code != 200:
        print("Login failed:", response.json())
        return
    
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Start detection
    start_url = "http://127.0.0.1:8000/detection/start"
    start_resp = requests.post(start_url, headers=headers)
    print("Start detection response:", start_resp.json())
    
    # 3. Connect to stream websocket
    ws_url = "ws://127.0.0.1:8000/detection/ws"
    try:
        async with websockets.connect(ws_url) as websocket:
            print("Connected to stream WebSocket successfully.")
            # Receive some messages
            for _ in range(5):
                msg = await websocket.recv()
                print("Received message length:", len(msg))
    except Exception as e:
        print("WebSocket client encountered error:", e)
    finally:
        # Stop detection
        stop_url = "http://127.0.0.1:8000/detection/stop"
        stop_resp = requests.post(stop_url, headers=headers)
        print("Stop detection response:", stop_resp.json())

if __name__ == "__main__":
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    
    asyncio.run(test_client())

#!/usr/bin/env python3
"""
Simple WebSocket test for Task A.3
"""
import asyncio
import websockets
import json

async def test_websocket():
    """Test WebSocket connection and receive start event"""
    uri = "ws://localhost:8000/ws/analysis/test123"
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully")
            
            # Wait for the start event
            try:
                message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                data = json.loads(message)
                print(f"✅ Received message: {data}")
                
                # Check if it contains step_name: "start"
                if data.get('step_name') == 'start':
                    print("✅ Task A.3 PASSED: Received start event with step_name: 'start'")
                else:
                    print(f"❌ Task A.3 FAILED: Expected step_name 'start', got {data.get('step_name')}")
                    
            except asyncio.TimeoutError:
                print("❌ Task A.3 FAILED: No message received within 5 seconds")
                
    except Exception as e:
        print(f"❌ WebSocket connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket())

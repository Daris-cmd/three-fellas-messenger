import asyncio
import websockets
import json

# Словарь: {username: websocket}
connected = {}

async def handler(websocket):
    username = None
    try:
        # Первое сообщение — логин
        msg = await websocket.recv()
        data = json.loads(msg)
        if data['type'] != 'login':
            await websocket.close(1002, "First message must be login")
            return

        username = data['username']
        if username in connected:
            await websocket.close(1002, "Username already taken")
            return

        connected[username] = websocket
        print(f"[+] {username} connected. Online: {list(connected.keys())}")

        # Отправляем подтверждение и список онлайн
        await websocket.send(json.dumps({
            'type': 'login_success',
            'online': list(connected.keys())
        }))

        # Оповещаем всех о новом пользователе
        for user, ws in connected.items():
            if user != username:
                try:
                    await ws.send(json.dumps({
                        'type': 'user_joined',
                        'username': username
                    }))
                except:
                    pass

        # Обрабатываем последующие сообщения (сигналы)
        async for message in websocket:
            data = json.loads(message)
            target = data.get('to')
            if target and target in connected:
                # Пересылаем сообщение целевому пользователю
                await connected[target].send(json.dumps({
                    'type': data['type'],
                    'from': username,
                    'to': target,
                    'sdp': data.get('sdp'),
                    'candidate': data.get('candidate')
                }))
            else:
                print(f"Target {target} not found")

    except websockets.exceptions.ConnectionClosed:
        print(f"Connection closed for {username}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if username:
            del connected[username]
            print(f"[-] {username} disconnected. Online: {list(connected.keys())}")
            # Уведомляем остальных
            for user, ws in connected.items():
                try:
                    await ws.send(json.dumps({
                        'type': 'user_left',
                        'username': username
                    }))
                except:
                    pass

async def main():
    async with websockets.serve(handler, "0.0.0.0", 8765):
        print("Signal server started on port 8765")
        await asyncio.Future()  # бесконечное ожидание

if __name__ == "__main__":
    asyncio.run(main())
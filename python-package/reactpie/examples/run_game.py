"""
Launcher — imports and orchestrates the game server and client.

Both ``game_server`` and ``game_client`` run as asyncio tasks in one
process, communicating over a real WebSocket connection.  This exercises
the same code paths as a multi-process deployment.

The demo ends automatically when the projectile flies off-screen,
triggering a DELETE on the server side that the client detects.

Run with::

    python examples/run_game.py
"""
import asyncio

import websockets

from reactpie import ReactServer

from game_server import build_server, game_loop as server_game_loop
from game_client import run_client


async def _ws_handler(websocket, server: ReactServer):
    print(f"[S] client connected")
    try:
        async for packet in server.serve():
            await websocket.send(packet)
    except websockets.exceptions.ConnectionClosed:
        pass
    print("[S] client disconnected")


async def main():
    print("=== ReactPie Multi-File Example (single-process, WebSocket) ===\n")

    host = "127.0.0.1"

    server, state = build_server()
    print(f"[S] world: {len(state.players)} players, "
          f"{len(state.projectiles)} projectiles")

    loop_t = asyncio.create_task(server_game_loop(state))

    srv = await websockets.serve(
        lambda ws: _ws_handler(ws, server), host, 0,
    )
    port = srv.sockets[0].getsockname()[1]
    print(f"[S] listening on {host}:{port}")

    cli_t = asyncio.create_task(run_client(host, port))

    try:
        await cli_t
    finally:
        srv.close()
        await srv.wait_closed()
        loop_t.cancel()
        await server.wait_stop()

    print("\n[done]")


if __name__ == "__main__":
    asyncio.run(main())

"""
Game server — WebSocket server that streams ``MultiDelta`` packets.

The server owns the canonical game state.  Every mutation produces a
``ReactiveDelta`` that is serialised and sent to all connected clients
via WebSocket.

Can be used standalone or imported by ``run_game.py``::

    python examples/game_server.py [--host 127.0.0.1] [--port 9000]

    from game_server import build_server, run_server
"""
import asyncio
import argparse

import websockets
from websockets.asyncio.server import serve as ws_serve

from reactpie import ReactServer, ReactContext

from game_schema import Player, Projectile, GameState, bind_router


def build_server() -> tuple[ReactServer, GameState]:
    """Create the server-side ReactPie setup and populate the world.

    Returns:
        A ``(ReactServer, GameState)`` tuple ready to serve.
    """
    ctx = ReactContext()
    router = ctx.create_router("game").set_mode(0.1)
    bind_router(router)

    server = ReactServer(context=ctx)
    server.include_type(Player, Projectile, GameState)
    server.append(router)

    game = GameState()
    alice = Player("Alice")
    bob = Player("Bob")
    game.players.append(alice)
    game.players.append(bob)
    game.projectiles.append(
        Projectile(alice, x=0.0, y=0.0, vx=3.0, vy=1.5, damage=15))
    server.collect(game)

    return server, game


async def game_loop(state: GameState) -> None:
    """Mutate the world each tick so clients observe live ReactiveDelta traffic."""
    tick = 0
    while True:
        await asyncio.sleep(0.15)
        tick += 1
        state.tick = tick

        for proj in list(state.projectiles):
            proj.x += proj.vx
            proj.y += proj.vy
            if abs(proj.x) > 100 or abs(proj.y) > 100:
                state.projectiles.remove(proj)


async def _ws_handler(websocket, server: ReactServer):
    print(f"[S] client connected")
    try:
        async for packet in server.serve():
            await websocket.send(packet)
    except websockets.exceptions.ConnectionClosed:
        pass
    print("[S] client disconnected")


async def run_server(host: str = "127.0.0.1", port: int = 9000):
    """Run the game server—blocks until cancelled.

    Args:
        host: Bind address.
        port: Listen port.
    """
    server, game_state = build_server()
    loop_task = asyncio.create_task(game_loop(game_state))

    print(f"[S] world: {len(game_state.players)} players, "
          f"{len(game_state.projectiles)} projectiles")

    async with ws_serve(
        lambda ws: _ws_handler(ws, server), host, port,
    ) as srv:
        print(f"[S] listening on {host}:{port}")
        try:
            await srv.serve_forever()
        except asyncio.CancelledError:
            pass
        finally:
            loop_task.cancel()
            await server.wait_stop()


# ── CLI entry point ─────────────────────────────────────────────────────────

async def main():
    parser = argparse.ArgumentParser(description="ReactPie game server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()
    await run_server(args.host, args.port)


if __name__ == "__main__":
    asyncio.run(main())

"""
Game client — connects to the game server via WebSocket.

Receives ``MultiDelta`` packets over WebSocket and applies them to a
local reactive mirror.  Uses ``on_create`` / ``on_delete`` and ``watch``
to react to entity lifecycle and attribute changes.

The client disconnects automatically when all projectiles are gone
(``done`` event), or after *timeout* seconds.

Can be used standalone or imported by ``run_game.py``::

    python examples/game_client.py [--host 127.0.0.1] [--port 9000]

    from game_client import build_client, run_client
"""
import asyncio
import argparse

import websockets

from reactpie import ReactClient, ReactContext, watch

from game_schema import Player, Projectile, GameState, bind_router


def build_client(done: asyncio.Event | None = None) -> ReactClient:
    """Create and configure the client-side ReactPie mirror.

    Args:
        done: Optional event set when the demo should end (projectiles empty).

    Returns:
        A ``ReactClient`` with all ``on_create`` / ``on_delete``
        callbacks and ``watch`` handlers registered.
    """
    if done is None:
        done = asyncio.Event()

    ctx = ReactContext(is_client=True)
    router = ctx.create_router("client")
    bind_router(router)

    client = ReactClient(context=ctx)
    client.include_type(Player, Projectile, GameState)

    @client.on_create(GameState)
    def on_gs(gs: GameState):
        print(f"[C] game state received  tick={gs.tick}")

        @watch(gs, "tick")
        def _tick(inst: GameState, delta):
            print(f"[C] tick {inst.tick}")

        @watch(gs, "projectiles")
        def _proj(inst: GameState, delta):
            n = len(inst.projectiles)
            if n == 0 and not done.is_set():
                print(f"[C] no projectiles left — ending demo")

    @client.on_create(Player)
    def on_p(inst: Player):
        print(f"[C] player '{inst.name}'  hp={inst.hp}")

    @client.on_create(Projectile)
    def on_pr(inst: Projectile):
        owner = inst.owner.name if inst.owner else "?"
        print(f"[C] projectile  owner={owner}  "
              f"({inst.x:.1f},{inst.y:.1f})  dmg={inst.damage}")

    @client.on_delete(Projectile)
    def on_pr_del(inst: Projectile):
        owner = inst.owner.name if inst.owner else "?"
        print(f"[C] projectile removed  owner={owner}")
        done.set()

    return client


async def run_client(host: str = "127.0.0.1", port: int = 9000,
                     *, timeout: float = 30):
    """Connect to the server and process packets until done or timeout.

    Disconnects when *done* is set (e.g. all projectiles gone), the
    *timeout* expires, or the WebSocket connection is closed.

    Args:
        host: Server host.
        port: Server port.
        timeout: Maximum runtime in seconds.
    """
    done = asyncio.Event()
    client = build_client(done)
    uri = f"ws://{host}:{port}"

    async with websockets.connect(uri) as ws:
        print(f"[C] connected to {uri}")
        try:
            while not done.is_set():
                try:
                    data = await asyncio.wait_for(ws.recv(), timeout=1.0)
                    client.push(data)
                except asyncio.TimeoutError:
                    continue
            await ws.close()
            print("[C] finished — closing connection")
        except websockets.exceptions.ConnectionClosed:
            pass
        except asyncio.CancelledError:
            pass
    print("[C] disconnected")


# ── CLI entry point ─────────────────────────────────────────────────────────

async def main():
    parser = argparse.ArgumentParser(description="ReactPie game client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()
    await run_client(args.host, args.port)


if __name__ == "__main__":
    asyncio.run(main())

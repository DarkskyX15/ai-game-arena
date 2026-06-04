"""
Single-file end-to-end example: server and client in one process.

An asyncio.Queue acts as the transport, simulating what would normally
be a WebSocket or TCP connection.  Run with::

    python examples/01_simple_e2e.py
"""
import asyncio

from reactpie import (
    ReactServer, ReactClient, ReactContext,
    RClass, reactive, watch, DeltaType,
)


# ── schema ──────────────────────────────────────────────────────────────────

ctx = ReactContext()
router = ctx.create_router("demo").set_mode(0.1)


@router
class Player(RClass):
    name = reactive(str, default="")
    hp = reactive(int, default=100)
    score = reactive(int, default=0)

    def __rinit__(self, name: str = ""):
        self.name = name


# ── server setup ────────────────────────────────────────────────────────────

server = ReactServer(context=ctx)
server.include_type(Player)
server.append(router)


# ── client setup ────────────────────────────────────────────────────────────

client = ReactClient()
client.include_type(Player)


@client.on_create(Player)
def on_player_created(instance: Player):
    print(f"[client] Player created: {instance.name}")

    @watch(instance, "hp")
    def on_hp(inst: Player, delta):
        print(f"[client] {inst.name} HP: {inst.hp}")

    @watch(instance, "score")
    def on_score(inst: Player, delta):
        print(f"[client] {inst.name} Score: {inst.score}")


# ── main loop ───────────────────────────────────────────────────────────────

async def main():
    queue: asyncio.Queue[bytes] = asyncio.Queue()

    async def transport():
        async for packet in server.serve():
            await queue.put(packet)

    async def consumer():
        while True:
            packet = await queue.get()
            client.push(packet)

    transport_task = asyncio.create_task(transport())
    consumer_task = asyncio.create_task(consumer())

    alice = Player("Alice")
    server.collect(alice)

    await asyncio.sleep(0.1)

    alice.hp -= 20
    await asyncio.sleep(0.2)

    alice.score += 50
    await asyncio.sleep(0.2)

    alice.hp -= 30
    await asyncio.sleep(0.3)

    transport_task.cancel()
    consumer_task.cancel()
    await server.wait_stop()
    print("[done]")

if __name__ == "__main__":
    asyncio.run(main())

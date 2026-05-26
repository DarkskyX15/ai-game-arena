"""
Shared schema for the multi-file game example.

Both ``game_server.py`` and ``game_client.py`` import from here so that
``include_type()`` assigns consistent numeric type ids on both sides.

Classes are defined *without* a router binding; each side calls
``bind_router()`` to attach its own router before using the types.
"""
from reactpie import RClass, reactive, ReactRouter, ReactContext


class Player(RClass):
    name = reactive(str, default="")
    hp = reactive(int, default=100)
    max_hp = reactive(int, default=100)
    alive = reactive(bool, default=True)

    def __rinit__(self, name: str = ""):
        self.name = name


class Projectile(RClass):
    owner = reactive(Player, default=None)
    x = reactive(float, default=0.0)
    y = reactive(float, default=0.0)
    vx = reactive(float, default=0.0)
    vy = reactive(float, default=0.0)
    damage = reactive(int, default=10)

    def __rinit__(self, owner: Player, x: float, y: float,
                  vx: float = 0.0, vy: float = 0.0, damage: int = 10):
        self.owner = owner
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.damage = damage


class GameState(RClass, also=(Player, Projectile)):
    players: list[Player] = reactive(list, default=[])
    projectiles: list[Projectile] = reactive(list, default=[])
    tick = reactive(int, default=0)


SCHEMA_CLASSES = (Player, Projectile, GameState)


def bind_router(router: ReactRouter, *extra_classes: type[RClass]) -> None:
    """Attach a router and its context to every schema class.

    Call this once on each side (server/client) before creating any
    instances so that deltas are routed correctly.
    """
    for cls in SCHEMA_CLASSES + extra_classes:
        setattr(cls, "__reactive_router__", router)
        setattr(cls, "__reactive_context__", router.context)

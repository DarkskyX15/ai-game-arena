
import asyncio

from reactpie.server import ReactServer
from reactpie.client import ReactClient
from reactpie.core import RClass, reactive, watch

server = ReactServer()
client = ReactClient()
router = server.create_router("test").set_mode(0.1)

@router
class TestRouterInclude(RClass):
    z = reactive(int, default=100)

@router
class TestRouterBase(RClass):
    x = reactive(int, default=10)

    def __rinit__(self, *args, **kwargs):
        print("TestRouterBase", self.x)

@router
class TestReact(TestRouterBase):
    y = reactive(int, default=114)
    include = reactive(TestRouterInclude, factory=TestRouterInclude)

    def __rinit__(self, *args, **kwargs):
        super().__rinit__(*args, **kwargs)
        print("TestReact", self.x, self.y, self.include.z)
    
    def __post_load__(self):
        print("TestReact post load", self.x, self.y, self.include.z)

server.append(router)
server.include_type(TestReact)
client.include_type(TestReact)

@client.on_create(TestReact)
def on_create(instance: TestReact):
    print("on_create", instance)

    @watch(instance, "x")
    def on_x_change(instance: TestReact, delta):
        print("on_x_change", delta)

    @watch(instance, "y")
    def on_y_change(instance: TestReact, delta):
        print("on_y_change", delta)
    
    @watch(instance, "include")
    def on_include_change(instance: TestReact, delta):
        print("on_include_change", delta)


async def main() -> None:

    async def runner():
        async for delta in server.serve():
            print(delta)
            client.push(delta)

    runner_task = asyncio.create_task(runner())

    async def stop() -> None:
        await asyncio.sleep(5)
        runner_task.cancel()
        await server.wait_stop()

    test_react = TestReact()
    server.collect(test_react)

    test_react.x += 100
    test_react.y += 100
    test_react.include.z += 100

    await asyncio.create_task(stop())

if __name__ == "__main__":
    asyncio.run(main())


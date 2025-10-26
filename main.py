import asyncio
import ast

r = ast.parse("import asyncio;2+3")

r = ast.parse("""
def f(a): return a+1
f(a=6)
""")


async def get():
    await asyncio.sleep(1)
    return 3

def as_future(get):
    fut = asyncio.Future()
    async def f():
        r = await get()
        print("res = ", r)
        fut.set_result(r)
        return fut

    t = asyncio.create_task(f())
    print("=========",t)
    return t

async def run():
    futs = [as_future(get) for _ in [1,2]]
    tasks = await asyncio.gather(*futs)

    print([f.result() for f in futs])


asyncio.run(run())

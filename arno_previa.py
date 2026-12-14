"""Tira fotos da página Arno (celular e computador) para a prévia. Só roda no ramo de teste."""
import asyncio, os
from playwright.async_api import async_playwright

async def main():
    os.makedirs("previa-arno", exist_ok=True)
    url = "file://" + os.path.abspath("site-arno/index.html")
    async with async_playwright() as p:
        b = await p.chromium.launch()
        cel = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        await cel.goto(url, wait_until="networkidle")
        await cel.wait_for_timeout(3000)
        await cel.screenshot(path="previa-arno/celular-1-topo.png")
        for i, y in enumerate((760, 1500), start=2):
            await cel.evaluate(f"window.scrollTo(0,{y})")
            await cel.wait_for_timeout(1500)
            await cel.screenshot(path=f"previa-arno/celular-{i}.png")
        pc = await b.new_page(viewport={"width": 1280, "height": 900})
        await pc.goto(url, wait_until="networkidle")
        await pc.wait_for_timeout(3000)
        await pc.screenshot(path="previa-arno/computador-topo.png")
        await b.close()

asyncio.run(main())

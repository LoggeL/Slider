from playwright.async_api import async_playwright
from pathlib import Path
from slider.config import settings


class RendererService:
    def __init__(self, width: int = 1600, height: int = 1200):
        self.width = width
        self.height = height

    async def render_html_to_png(self, html: str, output_path: Path):
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(
                viewport={"width": self.width, "height": self.height}
            )
            await page.set_content(html)
            # Wait for any fonts or images to load
            await page.wait_for_load_state("networkidle")
            await page.screenshot(path=str(output_path), full_page=False)
            await browser.close()


renderer_service = RendererService()

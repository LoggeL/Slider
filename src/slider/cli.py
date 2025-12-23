import typer
import asyncio
from pathlib import Path
from typing import List, Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from slider.models.style import StyleMode

app = typer.Typer()
console = Console()


@app.command()
def generate(
    company: Path = typer.Option(
        ..., "--company", "-c", help="Path to company profile YAML"
    ),
    target: Path = typer.Option(
        ..., "--target", "-t", help="Path to target profile YAML"
    ),
    output: Path = typer.Option(
        Path("./output/deck"), "--output", "-o", help="Output directory"
    ),
    style_ref: Optional[List[Path]] = typer.Option(
        None, "--style-ref", help="Path to style reference images"
    ),
    style_mode: StyleMode = typer.Option(
        StyleMode.HYBRID, "--style-mode", help="Style generation mode"
    ),
    slides_config: Optional[Path] = typer.Option(
        None, "--slides", help="Path to custom slides configuration YAML"
    ),
    generate_images: bool = typer.Option(
        False, "--generate-images", help="Enable image generation via Nano Banana"
    ),
    max_retries: int = typer.Option(
        3, "--max-retries", help="Max regeneration attempts per slide"
    ),
):
    """Generate a pitch deck from company and target profiles."""
    console.print(f"[bold blue]Starting Slider generation pipeline...[/bold blue]")

    from slider.pipeline.orchestrator import Orchestrator

    async def run_pipeline():
        orchestrator = Orchestrator(output_dir=output)
        await orchestrator.run(
            company_path=company,
            target_path=target,
            slides_config_path=slides_config,
            style_ref_paths=style_ref,
            style_mode=style_mode,
            generate_images=generate_images,
            max_retries=max_retries,
        )

    asyncio.run(run_pipeline())
    console.print(f"[bold green]Generation complete![/bold green]")
    console.print(
        f"Deck: [link=file://{output.absolute()}/deck.html]{output}/deck.html[/link]"
    )
    console.print(
        f"Debug Log: [link=file://{output.absolute()}/debug_log.html]{output}/debug_log.html[/link]"
    )


@app.command()
def serve(
    deck_path: Path = typer.Argument(..., help="Path to the generated deck directory"),
):
    """Serve the generated deck locally."""
    import http.server
    import socketserver
    import webbrowser
    import os

    PORT = 8000
    os.chdir(deck_path)

    Handler = http.server.SimpleHTTPRequestHandler

    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        console.print(
            f"[bold green]Serving deck at http://localhost:{PORT}[/bold green]"
        )
        webbrowser.open(f"http://localhost:{PORT}/deck.html")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            console.print("\nServer stopped.")
            httpd.shutdown()


@app.command()
def validate(
    deck_path: Path = typer.Argument(..., help="Path to the deck to validate"),
):
    """Re-validate an existing deck."""
    console.print(f"Validating deck at {deck_path}...")
    # Validation implementation will be added here


if __name__ == "__main__":
    app()

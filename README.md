# Slider 🛝

AI-powered pitch deck generator that creates high-fidelity, brand-compliant HTML slides with a vision-based self-correction loop.

## Features

- **Self-Correction Pipeline**: Every slide is audited by Gemini Vision to detect text overlap, readability issues, and brand compliance.
- **Dynamic Retry Mechanism**: The orchestrator tracks improvement across retries and provides historical context to the LLM to avoid repeating mistakes.
- **Draft-First Workflow**: Separates layout generation from heavy image generation, ensuring the structure is perfect before spending tokens on assets.
- **Multimodal Styles**: Analyzes brand colors and reference images to ensure the deck matches your visual identity.
- **Interactive SPA**: Generates a single-page application with transitions for presenting your deck.
- **Comprehensive Logging**: Produces a `debug_log.html` for every run, showing prompts, validation results, and iteration history.

## Architecture

Slider uses a multi-stage pipeline:
1. **Style Analysis**: Extracts colors and typography from reference images or profiles.
2. **Draft Generation**: Creates HTML with image placeholders.
3. **Vision Audit**: Renders the draft to PNG and uses LLM vision models to score the layout.
4. **Iterative Refinement**: If the score is low, the orchestrator retries with specific feedback.
5. **Final Asset Injection**: Generates actual images via DALL-E/Pollinations and swaps placeholders.
6. **SPA Compilation**: Bundles individual slides into an interactive viewer.

## Installation

```bash
# Clone the repository
git clone https://github.com/your-repo/slider.git
cd slider

# Install dependencies
pip install .

# Setup Playwright (for rendering slides)
playwright install chromium

# Configure environment
cp .env.example .env
# Edit .env with your API keys (OPENROUTER_API_KEY, etc.)
```

## Usage

### Generate a Deck
```bash
python -m slider.cli generate \
  --company examples/profiles/company.yaml \
  --target examples/profiles/target.yaml \
  --output output/my-deck \
  --generate-images
```

### View the Deck
```bash
python -m slider.cli serve output/my-deck
```

## Profiles

Slider uses YAML profiles to define the context:
- **Company Profile**: Brand colors, mission, and product details.
- **Target Profile**: Audience demographics and pain points.

## Project Structure

- `src/slider/pipeline/`: Core logic for orchestrating the generation loop.
- `src/slider/services/`: Specialized services for LLM interaction, image generation, and rendering.
- `src/slider/models/`: Pydantic models for data validation and consistency.
- `prompts/`: YAML-based prompt templates.
- `output/`: Default location for generated decks and debug logs.

## License

MIT

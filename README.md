# ToDoDevoom

Displays your tasks, the current weather, time and continuous glucose (CGM) readings on a **Divoom Pixoo64** 64×64 pixel LED display.

Tasks are pulled from [Singularity App](https://singularity-app.com), weather from OpenWeather, and glucose data from [Nightscout](https://nightscout.github.io/). Everything is rendered with a custom pixel font (Latin + Cyrillic) so it stays legible on the small panel.

## Features

- **Tasks** — up to 3 open tasks from Singularity App, sorted by priority and due date. Overdue and due-today tasks are color-coded, and a `+N` badge shows how many more are hidden.
- **Weather** — current temperature for the configured city (OpenWeather).
- **Clock & date** — shown in the header and footer.
- **Glucose (CGM)** — latest reading from Nightscout with a trend arrow (↗ / → / ↘) and color based on range (low / in-range / high). Supports `mmol/L` and `mg/dL`.
- **Scrolling text** — long task titles scroll horizontally so they stay readable.
- **Caching & offline resilience** — API data is refreshed every 5 minutes and cached; if an API call fails, the last known values keep showing and a red "stale" indicator appears in the corner.

## Requirements

- Python 3.12+
- A Divoom Pixoo64 on your local network
- A Singularity App API token (requires a Pro Elite subscription)
- An OpenWeather API key
- A Nightscout instance with an API token (optional — the glucose panel is simply hidden if not configured)

## Installation

This project uses [uv](https://docs.astral.sh/uv/):

```bash
uv sync
```

Or with pip:

```bash
pip install requests pillow python-dotenv pixoo1664
```

## Configuration

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description |
| --- | --- |
| `PIXOO_IP` | Local IP address of your Pixoo64 |
| `SINGULARITY_API_URL` | Singularity App API base URL (default `https://api.singularity-app.com/v2`) |
| `SINGULARITY_TOKEN` | Singularity App API token (me.singularity-app.com → API Access) |
| `WEATHER_API_KEY` | OpenWeather API key |
| `CITY` | City name for weather (default `Warsaw`) |
| `NIGHTSCOUT_URL` | Nightscout instance URL |
| `NIGHTSCOUT_TOKEN` | Nightscout API secret / token |
| `GLUCOSE_UNITS` | `mmol/L` or `mg/dL` |

## Usage

```bash
uv run main.py
```

On start it does one render, then enters an auto-update loop: API data refreshes every 5 minutes while task text scrolls every 0.5 seconds. Press `Ctrl+C` to stop.

To change the mode, edit the bottom of `main.py`:

- `display_tasks()` — a single render.
- `auto_update()` — refresh every 5 minutes (no scrolling).
- `auto_update_with_scroll()` — refresh every 5 minutes with scrolling text and caching (default, recommended).

import os
import requests
from pixoo1664 import Pixoo
from PIL import Image, ImageDraw, ImageFont
import textwrap
from datetime import datetime, timedelta
import io
import base64

# Load .env if python-dotenv is installed (optional dependency)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# === Settings (from environment variables / .env) ===
PIXOO_IP = os.environ.get("PIXOO_IP", "192.168.0.13")

# Singularity App API (https://singularity-app.com/wiki/api/)
# Create a token at https://me.singularity-app.com → "API Access" section.
# Requires a Pro Elite subscription.
SINGULARITY_API_URL = os.environ.get("SINGULARITY_API_URL", "https://api.singularity-app.com/v2")
SINGULARITY_TOKEN = os.environ.get("SINGULARITY_TOKEN", "")

WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY", "")
CITY = os.environ.get("CITY", "Warsaw")

# Nightscout API settings
NIGHTSCOUT_URL = os.environ.get("NIGHTSCOUT_URL", "")
NIGHTSCOUT_TOKEN = os.environ.get("NIGHTSCOUT_TOKEN", "")

# Glucose units: "mg/dL" or "mmol/L"
GLUCOSE_UNITS = os.environ.get("GLUCOSE_UNITS", "mmol/L")

# Screen active window (HH:MM). Outside this range the display is turned off.
SCREEN_ON_TIME = os.environ.get("SCREEN_ON_TIME", "08:30")
SCREEN_OFF_TIME = os.environ.get("SCREEN_OFF_TIME", "20:00")

pixoo = Pixoo(PIXOO_IP)


def _parse_hhmm(value, default_h, default_m):
    try:
        h, m = value.split(":")
        return int(h), int(m)
    except (ValueError, AttributeError):
        return default_h, default_m


def is_screen_active(now):
    """True if the current time is within the active display window."""
    on_h, on_m = _parse_hhmm(SCREEN_ON_TIME, 8, 30)
    off_h, off_m = _parse_hhmm(SCREEN_OFF_TIME, 20, 0)
    minutes = now.hour * 60 + now.minute
    start = on_h * 60 + on_m
    end = off_h * 60 + off_m
    if start <= end:
        return start <= minutes < end
    # Overnight window (e.g. 20:00 -> 08:30)
    return minutes >= start or minutes < end

# 5x7 pixel font (hand-drawn)
PIXEL_FONT_5x7 = {
    'A': [[0,1,1,1,0],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1]],
    'B': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'C': [[0,1,1,1,1],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[0,1,1,1,1]],
    'D': [[1,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[1,1,1,1,0]],
    'E': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,0],[1,1,1,1,1]],
    'F': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,0],[1,0,0,0,0]],
    'G': [[0,1,1,1,1],[1,0,0,0,0],[1,0,1,1,1],[1,0,0,0,1],[0,1,1,1,1]],
    'H': [[1,0,0,0,1],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1]],
    'I': [[1,1,1],[0,1,0],[0,1,0],[0,1,0],[1,1,1]],
    'J': [[0,0,1,1,1],[0,0,0,1,0],[0,0,0,1,0],[1,0,0,1,0],[0,1,1,0,0]],
    'K': [[1,0,0,1,0],[1,0,1,0,0],[1,1,0,0,0],[1,0,1,0,0],[1,0,0,1,0]],
    'L': [[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[1,1,1,1,1]],
    'M': [[1,0,0,0,1],[1,1,0,1,1],[1,0,1,0,1],[1,0,0,0,1],[1,0,0,0,1]],
    'N': [[1,0,0,0,1],[1,1,0,0,1],[1,0,1,0,1],[1,0,0,1,1],[1,0,0,0,1]],
    'O': [[0,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,0]],
    'P': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,0],[1,0,0,0,0]],
    'Q': [[0,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,1,0],[0,1,1,0,1]],
    'R': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,1,0,0],[1,0,0,1,0]],
    'S': [[0,1,1,1,1],[1,0,0,0,0],[0,1,1,1,0],[0,0,0,0,1],[1,1,1,1,0]],
    'T': [[1,1,1,1,1],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0]],
    'U': [[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,0]],
    'V': [[1,0,0,0,1],[1,0,0,0,1],[0,1,0,1,0],[0,1,0,1,0],[0,0,1,0,0]],
    'W': [[1,0,0,0,1],[1,0,0,0,1],[1,0,1,0,1],[1,1,0,1,1],[1,0,0,0,1]],
    'X': [[1,0,0,0,1],[0,1,0,1,0],[0,0,1,0,0],[0,1,0,1,0],[1,0,0,0,1]],
    'Y': [[1,0,0,0,1],[0,1,0,1,0],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0]],
    'Z': [[1,1,1,1,1],[0,0,0,1,0],[0,0,1,0,0],[0,1,0,0,0],[1,1,1,1,1]],
    # Lowercase letters (rendered the same as uppercase)
    'a': [[0,1,1,1,0],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1]],
    'b': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'c': [[0,1,1,1,1],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[0,1,1,1,1]],
    'd': [[1,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[1,1,1,1,0]],
    'e': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,0],[1,1,1,1,1]],
    'f': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,0],[1,0,0,0,0]],
    'g': [[0,1,1,1,1],[1,0,0,0,0],[1,0,1,1,1],[1,0,0,0,1],[0,1,1,1,1]],
    'h': [[1,0,0,0,1],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1]],
    'i': [[1,1,1],[0,1,0],[0,1,0],[0,1,0],[1,1,1]],
    'j': [[0,0,1,1,1],[0,0,0,1,0],[0,0,0,1,0],[1,0,0,1,0],[0,1,1,0,0]],
    'k': [[1,0,0,1,0],[1,0,1,0,0],[1,1,0,0,0],[1,0,1,0,0],[1,0,0,1,0]],
    'l': [[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[1,1,1,1,1]],
    'm': [[1,0,0,0,1],[1,1,0,1,1],[1,0,1,0,1],[1,0,0,0,1],[1,0,0,0,1]],
    'n': [[1,0,0,0,1],[1,1,0,0,1],[1,0,1,0,1],[1,0,0,1,1],[1,0,0,0,1]],
    'o': [[0,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,0]],
    'p': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,0],[1,0,0,0,0]],
    'q': [[0,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,1,0],[0,1,1,0,1]],
    'r': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,1,0,0],[1,0,0,1,0]],
    's': [[0,1,1,1,1],[1,0,0,0,0],[0,1,1,1,0],[0,0,0,0,1],[1,1,1,1,0]],
    't': [[1,1,1,1,1],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0]],
    'u': [[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,0]],
    'v': [[1,0,0,0,1],[1,0,0,0,1],[0,1,0,1,0],[0,1,0,1,0],[0,0,1,0,0]],
    'w': [[1,0,0,0,1],[1,0,0,0,1],[1,0,1,0,1],[1,1,0,1,1],[1,0,0,0,1]],
    'x': [[1,0,0,0,1],[0,1,0,1,0],[0,0,1,0,0],[0,1,0,1,0],[1,0,0,0,1]],
    'y': [[1,0,0,0,1],[0,1,0,1,0],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0]],
    'z': [[1,1,1,1,1],[0,0,0,1,0],[0,0,1,0,0],[0,1,0,0,0],[1,1,1,1,1]],
    '0': [[0,1,1,1,0],[1,0,0,1,1],[1,0,1,0,1],[1,1,0,0,1],[0,1,1,1,0]],
    '1': [[0,0,1,0],[0,1,1,0],[0,0,1,0],[0,0,1,0],[0,1,1,1]],
    '2': [[0,1,1,1,0],[1,0,0,0,1],[0,0,0,1,0],[0,1,1,0,0],[1,1,1,1,1]],
    '3': [[1,1,1,1,0],[0,0,0,0,1],[0,0,1,1,0],[0,0,0,0,1],[1,1,1,1,0]],
    '4': [[0,0,0,1,0],[0,0,1,1,0],[0,1,0,1,0],[1,1,1,1,1],[0,0,0,1,0]],
    '5': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[0,0,0,0,1],[1,1,1,1,0]],
    '6': [[0,1,1,1,0],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,1],[0,1,1,1,0]],
    '7': [[1,1,1,1,1],[0,0,0,0,1],[0,0,0,1,0],[0,0,1,0,0],[0,1,0,0,0]],
    '8': [[0,1,1,1,0],[1,0,0,0,1],[0,1,1,1,0],[1,0,0,0,1],[0,1,1,1,0]],
    '9': [[0,1,1,1,0],[1,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1],[0,1,1,1,0]],
    '.': [[0],[0],[0],[0],[1]],
    ':': [[0],[1],[0],[1],[0]],
    '-': [[0,0,0],[0,0,0],[1,1,1],[0,0,0],[0,0,0]],
    '+': [[0,0,0],[0,1,0],[1,1,1],[0,1,0],[0,0,0]],
    '°': [[1,1,0],[1,1,0],[0,0,0],[0,0,0],[0,0,0]],
    ' ': [[0],[0],[0],[0],[0]],
    '!': [[1],[1],[1],[0],[1]],
    '(': [[0,1],[1,0],[1,0],[1,0],[0,1]],
    ')': [[1,0],[0,1],[0,1],[0,1],[1,0]],
    # Trend symbols (actual arrows) — symmetric heads
    '↗': [[0,0,1,1,1],[0,0,0,1,1],[0,0,1,0,1],[0,1,0,0,0],[1,0,0,0,0]],
    '↘': [[1,0,0,0,0],[0,1,0,0,0],[0,0,1,0,1],[0,0,0,1,1],[0,0,1,1,1]],
    '→': [[0,0,1,0,0],[0,0,0,1,0],[1,1,1,1,1],[0,0,0,1,0],[0,0,1,0,0]],

    # Cyrillic characters (uppercase Russian letters)
    'А': [[0,1,1,1,0],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1]],
    'Б': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'В': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'Г': [[1,1,1,1,1],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0]],
    'Д': [[0,1,1,1,0],[0,1,0,1,0],[0,1,0,1,0],[1,1,1,1,1],[1,0,0,0,1]],
    'Е': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,0],[1,1,1,1,1]],
    'Ё': [[1,1,1,1,1],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,0],[1,1,1,1,1]],
    'Ж': [[1,0,1,0,1],[1,0,1,0,1],[1,1,1,1,1],[1,0,1,0,1],[1,0,1,0,1]],
    'З': [[1,1,1,1,0],[0,0,0,0,1],[0,1,1,1,0],[0,0,0,0,1],[1,1,1,1,0]],
    'И': [[1,0,0,0,1],[1,0,0,1,1],[1,0,1,0,1],[1,1,0,0,1],[1,0,0,0,1]],
    'Й': [[0,1,1,1,0],[1,0,0,1,1],[1,0,1,0,1],[1,1,0,0,1],[1,0,0,0,1]],
    'К': [[1,0,0,1,0],[1,0,1,0,0],[1,1,0,0,0],[1,0,1,0,0],[1,0,0,1,0]],
    'Л': [[0,0,1,1,1],[0,1,0,0,1],[0,1,0,0,1],[0,1,0,0,1],[1,1,0,0,1]],
    'М': [[1,0,0,0,1],[1,1,0,1,1],[1,0,1,0,1],[1,0,0,0,1],[1,0,0,0,1]],
    'Н': [[1,0,0,0,1],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1]],
    'О': [[0,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,0]],
    'П': [[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1]],
    'Р': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,0],[1,0,0,0,0]],
    'С': [[0,1,1,1,1],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[0,1,1,1,1]],
    'Т': [[1,1,1,1,1],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0]],
    'У': [[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1],[1,1,1,1,0]],
    'Ф': [[0,0,1,0,0],[0,1,1,1,0],[1,0,1,0,1],[0,1,1,1,0],[0,0,1,0,0]],
    'Х': [[1,0,0,0,1],[0,1,0,1,0],[0,0,1,0,0],[0,1,0,1,0],[1,0,0,0,1]],
    'Ц': [[1,0,0,1,0],[1,0,0,1,0],[1,0,0,1,0],[1,1,1,1,1],[0,0,0,0,1]],
    'Ч': [[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1],[0,0,0,0,1]],
    'Ш': [[1,0,0,0,1],[1,0,0,0,1],[1,0,1,0,1],[1,0,0,0,1],[1,1,1,1,1]],
    'Щ': [[1,0,1,0,1,0],[1,0,1,0,1,0],[1,0,1,0,1,0],[1,1,1,1,1,0],[0,0,0,0,1,1]],
    'Ъ': [[1,1,0,0,0],[0,1,0,0,0],[0,1,1,1,0],[0,1,0,0,1],[0,1,1,1,0]],
    'Ы': [[1,0,0,0,1],[1,0,0,0,1],[1,1,1,0,1],[1,0,1,0,1],[1,1,1,0,1]],
    'Ь': [[1,0,0,0,0],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'Э': [[1,1,1,1,0],[0,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1],[1,1,1,1,0]],
    'Ю': [[1,0,1,1,0],[1,0,1,0,1],[1,1,1,0,1],[1,0,1,0,1],[1,0,1,1,0]],
    'Я': [[0,1,1,1,1],[1,0,0,0,1],[0,1,1,1,1],[0,0,1,0,1],[1,0,0,1,1]],

    # Lowercase Russian letters
    'а': [[0,0,0,0,0],[0,1,1,1,0],[0,0,0,0,1],[0,1,1,1,1],[1,0,0,0,1]],
    'б': [[1,1,1,1,0],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'в': [[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0]],
    'г': [[0,0,0,0,0],[0,1,1,1,1],[1,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0]],
    'д': [[0,0,0,0,0],[0,0,1,1,0],[0,1,0,0,1],[0,1,0,0,1],[1,1,1,1,1]],
    'е': [[0,0,0,0,0],[0,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[0,1,1,1,1]],
    'ё': [[0,1,0,0,0],[0,1,1,1,0],[1,0,0,0,1],[1,1,1,1,0],[0,1,1,1,1]],
    'ж': [[0,0,0,0,0],[1,0,1,0,1],[0,1,1,1,0],[1,0,1,0,1],[1,0,1,0,1]],
    'з': [[0,0,0,0,0],[0,1,1,1,0],[0,0,1,1,0],[0,0,0,0,1],[0,1,1,1,0]],
    'и': [[0,0,0,0,0],[1,0,0,0,1],[1,0,0,1,1],[1,0,1,0,1],[1,1,0,0,1]],
    'й': [[0,1,0,0,0],[1,0,0,0,1],[1,0,0,1,1],[1,0,1,0,1],[1,1,0,0,1]],
    'к': [[0,0,0,0,0],[1,0,0,1,0],[1,0,1,0,0],[1,1,0,0,0],[1,0,1,0,0]],
    'л': [[0,0,0,0,0],[0,0,1,1,1],[0,1,0,0,1],[0,1,0,0,1],[1,1,0,0,1]],
    'м': [[0,0,0,0,0],[1,0,0,0,1],[1,1,0,1,1],[1,0,1,0,1],[1,0,0,0,1]],
    'н': [[0,0,0,0,0],[1,0,0,0,1],[1,0,0,0,1],[1,1,1,1,1],[1,0,0,0,1]],
    'о': [[0,0,0,0,0],[0,1,1,1,0],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,0]],
    'п': [[0,0,0,0,0],[1,1,1,1,1],[1,0,0,0,1],[1,0,0,0,1],[1,0,0,0,1]],
    'р': [[0,0,0,0,0],[1,0,1,1,0],[1,0,0,0,1],[1,0,1,1,0],[1,0,0,0,0]],
    'с': [[0,0,0,0,0],[0,1,1,1,1],[1,0,0,0,0],[1,0,0,0,0],[0,1,1,1,1]],
    'т': [[0,0,0,0,0],[1,1,1,1,1],[0,0,1,0,0],[0,0,1,0,0],[0,0,1,0,0]],
    'у': [[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1],[1,1,1,1,0]],
    'ф': [[0,0,0,0,0],[0,1,1,1,0],[1,0,1,0,1],[0,1,1,1,0],[0,0,1,0,0]],
    'х': [[0,0,0,0,0],[1,0,0,0,1],[0,1,0,1,0],[0,0,1,0,0],[0,1,0,1,0]],
    'ц': [[0,0,0,0,0],[1,0,0,1,0],[1,0,0,1,0],[1,1,1,1,1],[0,0,0,0,1]],
    'ч': [[0,0,0,0,0],[1,0,0,0,1],[1,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1]],
    'ш': [[0,0,0,0,0],[1,0,0,0,1],[1,0,1,0,1],[1,0,0,0,1],[1,1,1,1,1]],
    'щ': [[0,0,0,0,0,0],[1,0,1,0,1,0],[1,0,1,0,1,0],[1,1,1,1,1,0],[0,0,0,0,1,1]],
    'ъ': [[0,0,0,0,0],[1,1,0,0,0],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,1]],
    'ы': [[0,0,0,0,0],[1,0,0,0,1],[1,1,1,0,1],[1,0,1,0,1],[1,1,1,0,1]],
    'ь': [[0,0,0,0,0],[1,0,0,0,0],[1,0,0,0,0],[1,1,1,1,0],[1,0,0,0,1]],
    'э': [[1,1,1,1,0],[0,0,0,0,1],[0,1,1,1,1],[0,0,0,0,1],[1,1,1,1,0]],
    'ю': [[0,0,0,0,0],[1,0,1,1,0],[1,0,1,0,1],[1,1,1,0,1],[1,0,1,1,0]],
    'я': [[0,0,0,0,0],[0,1,1,1,1],[1,0,0,0,1],[0,1,1,1,1],[0,0,1,0,1]],
}

def draw_pixel_char(draw, char, x, y, color, scale=1):
    """Draw a single character using the pixel font"""
    # Look up the character in the font (as-is first, then uppercase)
    if char not in PIXEL_FONT_5x7:
        char = char.upper()
        if char not in PIXEL_FONT_5x7:
            char = ' '

    pattern = PIXEL_FONT_5x7[char]
    for row_idx, row in enumerate(pattern):
        for col_idx, pixel in enumerate(row):
            if pixel:
                if scale == 1:
                    draw.point((x + col_idx, y + row_idx), fill=color)
                else:
                    for sx in range(scale):
                        for sy in range(scale):
                            draw.point((x + col_idx*scale + sx, y + row_idx*scale + sy), fill=color)

    return len(pattern[0]) if pattern else 3  # Return the character width

def draw_pixel_text(draw, text, x, y, color, scale=1, spacing=1):
    """Draw text using the pixel font"""
    current_x = x
    for char in text:
        width = draw_pixel_char(draw, char, current_x, y, color, scale)
        current_x += (width + spacing) * scale

def draw_scrolling_text(draw, text, x, y, max_width, color, scroll_offset=0, scale=1, spacing=1):
    """Draw text with horizontal scrolling"""
    text_width = get_text_width(text, scale, spacing)

    if text_width <= max_width:
        # Text fits, draw it normally
        draw_pixel_text(draw, text, x, y, color, scale, spacing)
    else:
        # Text doesn't fit, it needs to scroll
        # Compute how many characters fit on screen
        chars_per_screen = 0
        current_width = 0

        for i, char in enumerate(text):
            char_width = get_text_width(char, scale, spacing)
            if current_width + char_width <= max_width:
                current_width += char_width
                chars_per_screen += 1
            else:
                # If this is the last character and it almost fits, include it
                if i == len(text) - 1 and current_width + char_width <= max_width + 2:
                    chars_per_screen += 1
                break

        # Make sure we have at least one character
        if chars_per_screen == 0:
            chars_per_screen = 1

        # Determine the starting position for scrolling
        max_scroll_positions = len(text) - chars_per_screen + 1
        if max_scroll_positions <= 0:
            max_scroll_positions = 1
        start_pos = scroll_offset % max_scroll_positions

        # Draw the visible portion of the text
        visible_text = text[start_pos:start_pos + chars_per_screen]
        draw_pixel_text(draw, visible_text, x, y, color, scale, spacing)

def get_text_width(text, scale=1, spacing=1):
    """Compute the width of text in pixels"""
    width = 0
    for char in text:
        # Check the character as-is, then uppercase
        if char in PIXEL_FONT_5x7:
            char_width = len(PIXEL_FONT_5x7[char][0]) if PIXEL_FONT_5x7[char] else 3
        elif char.upper() in PIXEL_FONT_5x7:
            char_width = len(PIXEL_FONT_5x7[char.upper()][0]) if PIXEL_FONT_5x7[char.upper()] else 3
        else:
            char_width = 3
        width += (char_width + spacing) * scale
    return width - spacing * scale  # Remove the trailing space

def get_singularity_tasks():
    """Fetch tasks from Singularity App (https://singularity-app.com/wiki/api/)"""
    url = f"{SINGULARITY_API_URL}/task"
    headers = {
        "Authorization": f"Bearer {SINGULARITY_TOKEN}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"Singularity API error: {response.status_code}")
            return None  # None = connection failure (as opposed to an empty task list)

        raw_tasks = response.json()
        # The API returns an object {"tasks": [...]}; also support list and data/items just in case
        if isinstance(raw_tasks, dict):
            raw_tasks = raw_tasks.get('tasks') or raw_tasks.get('data') or raw_tasks.get('items') or []

        tasks = [normalize_singularity_task(t) for t in raw_tasks]

        today = datetime.now().date()

        def is_visible(task):
            # Completed (archived) or deleted
            if task['done']:
                return False
            # Recurrence master template — a series definition, not a real task.
            # Only its generated instances should be shown.
            if task['is_recurrence_template']:
                return False
            # Deferred task whose start date hasn't arrived yet.
            # Once start is today or in the past (e.g. an overdue review), it shows.
            start = task.get('start_date')
            if start:
                try:
                    if datetime.strptime(start, '%Y-%m-%d').date() > today:
                        return False
                except (ValueError, TypeError):
                    pass
            return True

        tasks = [t for t in tasks if is_visible(t)]

        # Sort: high priority first, then by date
        def sort_key(task):
            due_info = task.get('due')
            due_date = due_info.get('date', 'z') if due_info else 'z'
            return (-task.get('priority', 1), due_date)

        tasks.sort(key=sort_key)
        return tasks  # Full list; only the first 3 are shown on screen
    except Exception as e:
        print(f"Error fetching tasks: {e}")
        return None  # None = connection failure

def normalize_singularity_task(task):
    """Normalize a Singularity task to the common UI format.

    Singularity priority: 0=high, 1=normal, 2=low.
    The internal UI uses the Todoist scale: 4=high, 3=medium, 1=normal.
    """
    priority_map = {0: 4, 1: 1, 2: 1}
    sing_priority = task.get('priority', 1)

    # Due date: deadline may be an ISO string or an epoch (ms). Otherwise try start.
    due = None
    raw_due = task.get('deadline') or task.get('start')
    if raw_due:
        try:
            if isinstance(raw_due, (int, float)) or str(raw_due).isdigit():
                dt = datetime.fromtimestamp(int(raw_due) / 1000)
                due = {'date': dt.strftime('%Y-%m-%d')}
            else:
                due = {'date': str(raw_due)[:10]}
        except (ValueError, OSError, TypeError):
            due = None

    done = bool(
        task.get('checked') or task.get('complete')
        or task.get('journalDate') or task.get('deleteDate')
    )

    # A recurrence master template carries a 'recurrence' object but has no
    # 'recurrenceGeneratorId' (that field marks the generated instances).
    is_recurrence_template = bool(task.get('recurrence'))

    # Normalized start date (YYYY-MM-DD) used to hide not-yet-started tasks.
    start_date = None
    raw_start = task.get('start')
    if raw_start:
        try:
            if isinstance(raw_start, (int, float)) or str(raw_start).isdigit():
                start_date = datetime.fromtimestamp(int(raw_start) / 1000).strftime('%Y-%m-%d')
            else:
                start_date = str(raw_start)[:10]
        except (ValueError, OSError, TypeError):
            start_date = None

    return {
        'content': task.get('title', '').strip(),
        'priority': priority_map.get(sing_priority, 1),
        'due': due,
        'done': done,
        'is_recurrence_template': is_recurrence_template,
        'start_date': start_date,
    }

def get_weather():
    """Fetch the current weather"""
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={WEATHER_API_KEY}&units=metric"
        response = requests.get(url, timeout=5)
        data = response.json()

        if response.status_code == 200:
            temp = round(data['main']['temp'])
            return f"{temp}C"
        else:
            return None
    except Exception as e:
        print(f"Error fetching weather: {e}")
        return None


_GEOCODE_CACHE = {}

def _geocode_city(city):
    """Resolve a city name to (lat, lon) via Open-Meteo's free geocoding API."""
    if city in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[city]
    response = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=5,
    )
    results = response.json().get("results")
    if not results:
        return None
    coords = (results[0]["latitude"], results[0]["longitude"])
    _GEOCODE_CACHE[city] = coords
    return coords


# WMO weather codes (Open-Meteo) that mean some form of precipitation.
_PRECIP_WEATHER_CODES = set(range(51, 68)) | set(range(80, 83)) | set(range(95, 100))


def get_forecast():
    """Fetch the +3h and +6h forecast via Open-Meteo (free, hourly resolution).

    Was OpenWeather's 3-hour-bucket forecast, whose `pop` field reported
    100% for a slot that every other source (Open-Meteo, phone weather
    apps) put at ~1-2% — that endpoint's precipitation probability is too
    coarse/binary to trust. Open-Meteo gives real hourly values, so +3h/+6h
    line up with an actual hour instead of an approximate 3-hour bucket.
    """
    try:
        coords = _geocode_city(CITY)
        if not coords:
            return None
        lat, lon = coords

        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": "temperature_2m,precipitation_probability,weathercode",
                "timezone": "auto",
                "forecast_days": 3,
            },
            timeout=5,
        )
        data = response.json()
        times = data["hourly"]["time"]
        temps = data["hourly"]["temperature_2m"]
        pops = data["hourly"]["precipitation_probability"]
        codes = data["hourly"]["weathercode"]

        def slot_at(hours_ahead):
            target = (datetime.now() + timedelta(hours=hours_ahead)).strftime("%Y-%m-%dT%H:00")
            idx = times.index(target)
            return {
                'temp': round(temps[idx]),
                'pop': round(pops[idx]),
                'precip': codes[idx] in _PRECIP_WEATHER_CODES,
            }

        s3, s6 = slot_at(3), slot_at(6)
        return {
            'temp_3h': s3['temp'],
            'temp_6h': s6['temp'],
            'precip_3h': s3['precip'],
            'precip_6h': s6['precip'],
            'pop_3h': s3['pop'],
            'pop_6h': s6['pop'],
        }
    except Exception as e:
        print(f"Error fetching forecast: {e}")
        return None

def convert_glucose_units(glucose_mg_dl, target_units):
    """Convert a glucose level between units"""
    if target_units == "mmol/L":
        # Convert from mg/dL to mmol/L: divide by 18.0182
        return round(glucose_mg_dl / 18.0182, 1)
    else:
        # Return as-is for mg/dL
        return glucose_mg_dl

def get_glucose_data():
    """Fetch glucose data from Nightscout"""
    try:
        headers = {
            "api-secret": NIGHTSCOUT_TOKEN,
            "Content-Type": "application/json"
        }

        # Fetch the latest glucose entries (last 2 entries to compare the trend)
        url = f"{NIGHTSCOUT_URL}/api/v1/entries.json?count=2"
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            entries = response.json()
            if len(entries) >= 1:
                current = entries[0]
                current_glucose_mg_dl = current.get('sgv', 0)
                current_trend = current.get('direction', 'Unknown')

                # Convert to the desired units
                current_glucose = convert_glucose_units(current_glucose_mg_dl, GLUCOSE_UNITS)

                # Determine the trend
                trend_symbol = "→"  # default
                if len(entries) >= 2:
                    previous = entries[1]
                    previous_glucose_mg_dl = previous.get('sgv', 0)
                    diff = current_glucose_mg_dl - previous_glucose_mg_dl

                    if diff > 0:
                        trend_symbol = "↗"
                    elif diff < 0:
                        trend_symbol = "↘"

                # Determine the color based on glucose level (use mg/dL for thresholds)
                if current_glucose_mg_dl < 70:
                    color = (255, 100, 100)  # Red - low
                elif current_glucose_mg_dl > 180:
                    color = (255, 200, 100)  # Orange - high
                else:
                    color = (100, 255, 100)  # Green - in range

                return {
                    'glucose': current_glucose,
                    'trend': trend_symbol,
                    'color': color,
                    'direction': current_trend,
                    'units': GLUCOSE_UNITS
                }
        else:
            print(f"Nightscout API error: {response.status_code}")
            return None

    except Exception as e:
        print(f"Error fetching glucose data: {e}")
        return None

def transliterate_russian(text):
    """Transliterate Russian letters into Latin"""
    cyrillic_to_latin = {
        'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
        'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
        'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
        'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
        'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
        'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Е': 'E', 'Ё': 'YO',
        'Ж': 'ZH', 'З': 'Z', 'И': 'I', 'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M',
        'Н': 'N', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U',
        'Ф': 'F', 'Х': 'H', 'Ц': 'TS', 'Ч': 'CH', 'Ш': 'SH', 'Щ': 'SCH',
        'Ъ': '', 'Ы': 'Y', 'Ь': '', 'Э': 'E', 'Ю': 'YU', 'Я': 'YA'
    }

    result = ""
    for char in text:
        result += cyrillic_to_latin.get(char, char)
    return result

def shorten_text(text, max_len=25):
    """Shorten text to a maximum length using a smart algorithm"""
    # Strip special characters but keep spaces and Russian letters
    import re
    text = re.sub(r'[^\w\s\u0400-\u04FF]', '', text)
    text = text.strip()

    # If the text is short, return it as-is
    if len(text) <= max_len:
        return text

    # Try to shorten it intelligently
    words = text.split()
    if len(words) > 1:
        # Strategy 1: Take the first words that fit
        result = ""
        for word in words:
            if len(result + word) + 1 <= max_len:  # +1 for the space
                result += word + " "
            else:
                break
        if result.strip():
            return result.strip()

        # Strategy 2: Take the first word + initials of the rest
        if len(words[0]) < max_len - 2:
            abbrev = words[0]
            for word in words[1:]:
                if len(abbrev + word[0]) <= max_len:
                    abbrev += word[0]
                else:
                    break
            if len(abbrev) > len(words[0]):
                return abbrev

        # Strategy 3: Only the initials of the words
        abbrev = ''.join([w[0] for w in words[:max_len]])
        if len(abbrev) <= max_len:
            return abbrev

    # A single long word - truncate it, trying to break on syllables
    if len(text) > max_len:
        # Try to find a good place to cut
        for i in range(max_len-1, max(1, max_len-5), -1):
            if text[i] in 'aeiouAEIOUаеёиоуыэюяАЕЁИОУЫЭЮЯ':  # Cut after a vowel (Latin or Russian)
                return text[:i+1]
        return text[:max_len]

    return text

def deadline_info(due):
    """Given a task's due field, return (label, overdue, today).

    Label: 'СЕГ' — today, 'Nд' — in N days, '-Nд' — overdue by N days.
    Returns (None, False, False) if the due date is unset or unrecognized.
    """
    if not due or not due.get('date'):
        return None, False, False
    try:
        due_date = datetime.strptime(due['date'][:10], '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return None, False, False

    delta = (due_date - datetime.now().date()).days
    if delta < 0:
        return f"-{abs(delta)}д", True, False
    if delta == 0:
        return "СЕГ", False, True
    return f"{delta}д", False, False

# Pixel-art umbrella: canopy ('U') on top, handle ('H') with a hook below.
# 9 px wide, 7 px tall — compact enough for two stacked forecast rows.
_UMBRELLA_ICON = [
    "....U....",
    "..UUUUU..",
    ".UUUUUUU.",
    "UUUUUUUUU",
    "....H....",
    "....H....",
    "...HH....",
]

ICON_WIDTH = 9
ICON_HEIGHT = 7

# Compact 3x4 digit font, used only for the rain-probability readout under
# the umbrella — too small a space there for the full 5-row PIXEL_FONT_5x7.
MINI_DIGIT_FONT = {
    '0': ["111", "101", "101", "111"],
    '1': ["001", "011", "001", "001"],
    '2': ["111", "001", "110", "111"],
    '3': ["111", "011", "001", "111"],
    '4': ["101", "101", "111", "001"],
    '5': ["111", "110", "001", "111"],
    '6': ["111", "110", "101", "111"],
    '7': ["111", "001", "001", "001"],
    '8': ["111", "111", "101", "111"],
    '9': ["111", "101", "111", "001"],
}
MINI_DIGIT_WIDTH = 3
MINI_DIGIT_HEIGHT = 4


def draw_mini_number(draw, value, center_x, y, color):
    """Draw an integer using MINI_DIGIT_FONT, centered on center_x."""
    text = str(max(0, min(999, value)))
    width = len(text) * (MINI_DIGIT_WIDTH + 1) - 1
    x = center_x - width // 2
    for ch in text:
        for row_idx, row in enumerate(MINI_DIGIT_FONT[ch]):
            for col_idx, pixel in enumerate(row):
                if pixel == '1':
                    draw.point((x + col_idx, y + row_idx), fill=color)
        x += MINI_DIGIT_WIDTH + 1


def _draw_icon_grid(draw, x, y, grid, canopy, handle):
    for row_idx, row in enumerate(grid):
        for col_idx, ch in enumerate(row):
            if ch == 'U':
                draw.point((x + col_idx, y + row_idx), fill=canopy)
            elif ch == 'H':
                draw.point((x + col_idx, y + row_idx), fill=handle)


def draw_condition_icon(draw, x, y, precip, color):
    """Draw an umbrella icon (9x7). Struck through when no precip is expected.

    `precip` True → bright umbrella (rain coming); False → dim umbrella with a
    red diagonal slash (no rain, panel is alive). Returns its width in px.
    """
    if precip:
        _draw_icon_grid(draw, x, y, _UMBRELLA_ICON, (90, 160, 255), (200, 200, 210))
    else:
        _draw_icon_grid(draw, x, y, _UMBRELLA_ICON, (70, 110, 150), (120, 130, 140))
        # Diagonal strike-through: top-left -> bottom-right
        draw.line((x + 1, y, x + ICON_WIDTH - 2, y + ICON_HEIGHT - 1), fill=(230, 60, 60))
    return ICON_WIDTH


def _draw_forecast_row(draw, y, from_temp, to_temp, precip, hour, pop):
    """One forecast row: 'from→to' temps, target hour, umbrella + rain % on the right."""
    color = (255, 200, 100)
    text = f"{from_temp}→{to_temp}°"
    draw_pixel_text(draw, text, 2, y, color, scale=1)

    # Target hour of the right-hand temperature (dim), left of the umbrella.
    hour_str = f"{hour:02d}h"
    hour_w = get_text_width(hour_str, scale=1)
    hour_x = 64 - ICON_WIDTH - 2 - hour_w - 1
    draw_pixel_text(draw, hour_str, hour_x, y, (120, 130, 150), scale=1)

    icon_x = 64 - ICON_WIDTH - 1
    icon_y = y - 1
    draw_condition_icon(draw, icon_x, icon_y, precip, None)

    # Rain probability, tiny digits directly under the umbrella.
    draw_mini_number(draw, pop, icon_x + ICON_WIDTH // 2, icon_y + ICON_HEIGHT, (140, 160, 190))


def draw_forecast_header(draw, weather, forecast):
    """Two forecast rows: now→+3h and +3h→+6h, each with a rain umbrella."""
    if weather is None or forecast is None:
        # Fall back to whatever current temp we have on a single row.
        if weather:
            draw_pixel_text(draw, weather, 2, 1, (255, 200, 100), scale=1)
        return

    now_temp = weather.rstrip("C")  # get_weather returns e.g. "18C"
    now_hour = datetime.now().hour
    # Umbrellas are cumulative: row 1 = rain within the next 3h, row 2 = within 6h.
    rain_3h = forecast['precip_3h']
    rain_6h = forecast['precip_3h'] or forecast['precip_6h']
    # Row 1: now -> +3h
    _draw_forecast_row(draw, 1, now_temp, forecast['temp_3h'], rain_3h, (now_hour + 3) % 24, forecast['pop_3h'])
    # Row 2: +3h -> +6h (pushed down 2px to leave room for row 1's rain-% readout)
    _draw_forecast_row(draw, 12, forecast['temp_3h'], forecast['temp_6h'], rain_6h, (now_hour + 6) % 24, forecast['pop_6h'])


def draw_weather_icon(draw, x, y, temp_str, color):
    """Draw the weather icon"""
    # Simple thermometer icon
    for i in range(5):
        draw.point((x, y+i), fill=color)
    draw.point((x-1, y+5), fill=color)
    draw.point((x+1, y+5), fill=color)
    draw.point((x, y+6), fill=color)

    # Temperature next to it
    draw_pixel_text(draw, temp_str, x+4, y, color, scale=1)

def draw_priority_icon(draw, x, y, priority, color):
    """Draw the priority icon"""
    if priority == 4:  # High priority - exclamation mark
        for i in range(3):
            draw.point((x, y+i), fill=color)
        draw.point((x, y+4), fill=color)
    elif priority == 3:  # Medium priority - up arrow
        draw.point((x, y+1), fill=color)
        draw.point((x-1, y+2), fill=color)
        draw.point((x+1, y+2), fill=color)
    else:  # Low priority - dot
        draw.point((x, y+2), fill=color)

def create_task_image(tasks, scroll_offset=0):
    """Build the image with tasks"""
    img = Image.new("RGB", size=(64, 64), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)

    # === HEADER: two forecast rows (now->+3h, +3h->+6h) ===
    weather = get_weather()
    forecast = get_forecast()
    draw_forecast_header(draw, weather, forecast)

    # Separator line
    for x in range(64):
        draw.point((x, 22), fill=(50, 50, 50))

    if not tasks:
        # No tasks
        msg = "НЕТ ЗАДАЧ"
        draw_pixel_text(draw, msg, (64 - get_text_width(msg)) // 2, 36, (0, 220, 120), scale=1)

    # === TASKS ===
    y_pos = 24

    for i, task in enumerate(tasks[:3]):  # At most 3 tasks
        task_name = task['content']
        priority = task.get('priority', 1)
        due_date = task.get('due')
        _, _, is_today = deadline_info(due_date)

        # Determine the color (no red — calm palette only)
        if is_today:
            color = (255, 255, 100)  # Yellow for due today
        elif priority == 4:
            color = (255, 180, 100)  # Orange for high priority
        elif priority == 3:
            color = (255, 210, 130)  # Light orange for medium
        else:
            color = (150, 150, 255)  # Blue for normal

        # Priority icon (small)
        draw_priority_icon(draw, 2, y_pos, priority, color)

        # Task number (small)
        draw_pixel_text(draw, f"{i+1}", 7, y_pos, color, scale=1)

        # Task text (scrolling)
        # Strip special characters for cleaner display, but keep Russian letters
        import re
        clean_text = re.sub(r'[^\w\s\u0400-\u04FF]', '', task_name).strip()
        draw_scrolling_text(draw, clean_text, 12, y_pos, 50, color, scroll_offset, scale=1)

        y_pos += 10  # Smaller gap between tasks

    # "+N" badge for hidden tasks when more than three are open
    hidden = len(tasks) - 3
    if hidden > 0:
        badge = f"+{hidden}"
        badge_x = 64 - get_text_width(badge) - 2
        draw_pixel_text(draw, badge, badge_x, 49, (180, 180, 180), scale=1)

    # === BOTTOM PANEL ===
    # Separator line
    for x in range(64):
        draw.point((x, 54), fill=(50, 50, 50))

    # Clock on the right (moved down from the header)
    current_time = datetime.now().strftime("%H:%M")
    time_x = 64 - get_text_width(current_time) - 2
    draw_pixel_text(draw, current_time, time_x, 57, (100, 200, 255), scale=1)

    # Fetch glucose data
    glucose_data = get_glucose_data()

    if glucose_data:
        # Show glucose on the left
        glucose_text = f"{glucose_data['glucose']}"
        draw_pixel_text(draw, glucose_text, 2, 57, glucose_data['color'], scale=1)

        # Show the trend next to the glucose value
        trend_x = 2 + get_text_width(glucose_text) + 2
        draw_pixel_text(draw, glucose_data['trend'], trend_x, 57, glucose_data['color'], scale=1)

    return img

def create_task_image_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset=0, stale=False, cached_forecast=None):
    """Build the image with tasks using cached data"""
    img = Image.new("RGB", size=(64, 64), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)

    # === HEADER: two forecast rows (now->+3h, +3h->+6h) ===
    draw_forecast_header(draw, cached_weather, cached_forecast)

    # Stale-data indicator (API unavailable)
    if stale:
        draw_stale_indicator(draw)

    # Separator line
    for x in range(64):
        draw.point((x, 22), fill=(50, 50, 50))

    if not cached_tasks:
        # No tasks
        msg = "НЕТ ЗАДАЧ"
        draw_pixel_text(draw, msg, (64 - get_text_width(msg)) // 2, 36, (0, 220, 120), scale=1)

    # === TASKS ===
    y_pos = 24

    for i, task in enumerate(cached_tasks[:3]):  # At most 3 tasks
        task_name = task['content']
        priority = task.get('priority', 1)
        due_date = task.get('due')
        _, _, is_today = deadline_info(due_date)

        # Determine the color (no red — calm palette only)
        if is_today:
            color = (255, 255, 100)  # Yellow for due today
        elif priority == 4:
            color = (255, 180, 100)  # Orange for high priority
        elif priority == 3:
            color = (255, 210, 130)  # Light orange for medium
        else:
            color = (150, 150, 255)  # Blue for normal

        # Priority icon (small)
        draw_priority_icon(draw, 2, y_pos, priority, color)

        # Task number (small)
        draw_pixel_text(draw, f"{i+1}", 7, y_pos, color, scale=1)

        # Task text (scrolling)
        # Strip special characters for cleaner display, but keep Russian letters
        import re
        clean_text = re.sub(r'[^\w\s\u0400-\u04FF]', '', task_name).strip()
        draw_scrolling_text(draw, clean_text, 12, y_pos, 50, color, scroll_offset, scale=1)

        y_pos += 10  # Smaller gap between tasks

    # "+N" badge for hidden tasks when more than three are open
    hidden = len(cached_tasks) - 3
    if hidden > 0:
        badge = f"+{hidden}"
        badge_x = 64 - get_text_width(badge) - 2
        draw_pixel_text(draw, badge, badge_x, 49, (180, 180, 180), scale=1)

    # === BOTTOM PANEL ===
    # Separator line
    for x in range(64):
        draw.point((x, 54), fill=(50, 50, 50))

    # Clock on the right (moved down from the header)
    current_time = datetime.now().strftime("%H:%M")
    time_x = 64 - get_text_width(current_time) - 2
    draw_pixel_text(draw, current_time, time_x, 57, (100, 200, 255), scale=1)

    # Glucose data (from cache) on the left
    if cached_glucose_data:
        glucose_text = f"{cached_glucose_data['glucose']}"
        draw_pixel_text(draw, glucose_text, 2, 57, cached_glucose_data['color'], scale=1)

        # Show the trend next to the glucose value
        trend_x = 2 + get_text_width(glucose_text) + 2
        draw_pixel_text(draw, cached_glucose_data['trend'], trend_x, 57, cached_glucose_data['color'], scale=1)

    return img

def draw_stale_indicator(draw):
    """Red dot in the top-right corner: data is stale (API unavailable)"""
    for dx in range(2):
        for dy in range(2):
            draw.point((62 + dx, dy), fill=(255, 40, 40))

def add_animation_frame(img, frame_num):
    """Add animation (optional)"""
    draw = ImageDraw.Draw(img)

    # Blinking dot as an activity indicator
    if frame_num % 2 == 0:
        draw.point((62, 2), fill=(255, 255, 255))
        draw.point((61, 2), fill=(255, 255, 255))
        draw.point((62, 3), fill=(255, 255, 255))
        draw.point((61, 3), fill=(255, 255, 255))

    return img

def display_tasks(scroll_offset=0):
    """Main function"""
    print("📋 Fetching tasks from Singularity App...")
    tasks = get_singularity_tasks()

    if not tasks:
        print("❌ No tasks")
    else:
        print(f"✅ Tasks found: {len(tasks)}")
        for i, task in enumerate(tasks):
            priority_icon = "🔴" if task.get('priority', 1) == 4 else "🟡" if task.get('priority', 1) == 3 else "⚪"
            original = task['content'][:30]
            import re
            clean_text = re.sub(r'[^\w\s\u0400-\u04FF]', '', task['content']).strip()
            print(f"{i+1}. {priority_icon} {original}")
            print(f"   → On screen: {clean_text[:20]}...")

    # Fetch glucose data
    print("🍯 Fetching glucose data...")
    glucose_data = get_glucose_data()

    if glucose_data:
        # Determine status based on the raw mg/dL values
        glucose_mg_dl = glucose_data['glucose'] * 18.0182 if GLUCOSE_UNITS == "mmol/L" else glucose_data['glucose']
        glucose_status = "🟢" if glucose_mg_dl < 180 and glucose_mg_dl > 70 else "🟡" if glucose_mg_dl > 180 else "🔴"
        print(f"{glucose_status} Glucose: {glucose_data['glucose']} {glucose_data['units']} {glucose_data['trend']} ({glucose_data['direction']})")
    else:
        print("❌ Could not fetch glucose data")

    # Build and send the image
    print("🎨 Building the image...")
    img = create_task_image(tasks, scroll_offset)

    print("📡 Sending to Pixoo64...")
    try:
        result = pixoo.send_image(img)  # type: ignore
        if isinstance(result, dict) and result.get('error_code') == 0:
            print("✨ Tasks and glucose displayed on screen!")
        else:
            print(f"⚠️ Send error: {result}")
    except Exception as e:
        print(f"⚠️ Send error: {e}")

def display_tasks_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset=0, stale=False, cached_forecast=None):
    """Display tasks using cached data"""
    # Build and send the image with cached data
    img = create_task_image_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset, stale, cached_forecast)

    try:
        result = pixoo.send_image(img)  # type: ignore
        if isinstance(result, dict) and result.get('error_code') == 0:
            print("✨ Data displayed on screen!")
        else:
            print(f"⚠️ Send error: {result}")
    except Exception as e:
        print(f"⚠️ Send error: {e}")

def auto_update_with_scroll():
    """Auto-update with scrolling text and data caching"""
    import time
    from datetime import datetime, timedelta

    print("🔄 Starting auto-update with scrolling...")
    print("📊 API refreshes every 5 minutes")
    print("📜 Text scrolls every 0.5 seconds")
    print("⛔ Press Ctrl+C to stop\n")

    # Cached data
    cached_tasks = []
    cached_glucose_data = None
    cached_weather = None
    cached_forecast = None
    last_api_update = datetime.now() - timedelta(minutes=10)  # Force a refresh on startup
    last_success = None  # Time of the last successful task fetch

    scroll_offset = 0
    api_update_interval = 5 * 60  # 5 minutes in seconds
    scroll_interval = 0.5  # 0.5 seconds per scroll step
    stale_threshold = 15 * 60  # Data is considered stale after 15 minutes without success

    screen_on = None  # Unknown state; force a set_screen call on the first pass

    try:
        while True:
            current_time = datetime.now()

            # Turn the panel on/off according to the active window.
            # Only send a command when the state actually changes.
            active = is_screen_active(current_time)
            if active != screen_on:
                pixoo.set_screen(active)
                screen_on = active
                print(f"🖥️ Screen {'ON' if active else 'OFF'} at {current_time.strftime('%H:%M')}")

            if not screen_on:
                # Display is off: skip rendering and idle until the next check.
                time.sleep(30)
                continue

            # Check whether the API data needs refreshing
            if (current_time - last_api_update).total_seconds() >= api_update_interval:
                print("🔄 Refreshing data from the API...")

                # Refresh tasks (None = connection failure, keep the cache)
                print("📋 Fetching tasks from Singularity App...")
                fresh_tasks = get_singularity_tasks()
                if fresh_tasks is not None:
                    cached_tasks = fresh_tasks
                    last_success = current_time
                    print(f"✅ Tasks found: {len(cached_tasks)}")
                else:
                    print("⚠️ API failure — showing cache")

                # Refresh glucose data
                print("🍯 Fetching glucose data...")
                fresh_glucose = get_glucose_data()
                if fresh_glucose is not None:
                    cached_glucose_data = fresh_glucose
                    glucose_mg_dl = cached_glucose_data['glucose'] * 18.0182 if GLUCOSE_UNITS == "mmol/L" else cached_glucose_data['glucose']
                    glucose_status = "🟢" if glucose_mg_dl < 180 and glucose_mg_dl > 70 else "🟡" if glucose_mg_dl > 180 else "🔴"
                    print(f"{glucose_status} Glucose: {cached_glucose_data['glucose']} {cached_glucose_data['units']} {cached_glucose_data['trend']}")
                else:
                    print("❌ Could not fetch glucose data")

                # Refresh weather
                print("🌤️ Fetching weather...")
                fresh_weather = get_weather()
                if fresh_weather is not None:
                    cached_weather = fresh_weather
                    print(f"🌡️ Temperature: {cached_weather}")
                else:
                    print("❌ Could not fetch weather")

                # Refresh 3-hour forecast
                print("🔮 Fetching forecast...")
                fresh_forecast = get_forecast()
                if fresh_forecast is not None:
                    cached_forecast = fresh_forecast
                    print(f"📅 +3h: {cached_forecast['temp_3h']}C (rain={cached_forecast['precip_3h']}), +6h: {cached_forecast['temp_6h']}C (rain={cached_forecast['precip_6h']})")
                else:
                    print("❌ Could not fetch forecast")

                last_api_update = current_time
                print("✅ Refresh cycle complete!")

            # Data is stale if tasks haven't updated longer than the threshold
            stale = last_success is None or (current_time - last_success).total_seconds() >= stale_threshold

            # Render with the current scroll offset
            display_tasks_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset, stale, cached_forecast)

            scroll_offset += 1  # Scroll the text
            next_api_update = api_update_interval - (current_time - last_api_update).total_seconds()

            print(f"\n⏰ Next scroll in {scroll_interval}s, API refresh in {int(next_api_update/60)}m {int(next_api_update%60)}s")
            print("-" * 40)
            time.sleep(scroll_interval)

    except KeyboardInterrupt:
        print("\n\n🛑 Auto-update stopped")

def auto_update():
    """Auto-update every 5 minutes"""
    import time

    print("🔄 Starting auto-update every 5 minutes...")
    print("⛔ Press Ctrl+C to stop\n")

    try:
        while True:
            display_tasks()
            print("\n⏰ Next update in 5 minutes...")
            print("-" * 40)
            time.sleep(300)
    except KeyboardInterrupt:
        print("\n\n🛑 Auto-update stopped")

if __name__ == "__main__":
    # One-off update
    display_tasks()

    # Uncomment for auto-update every 5 minutes (no scrolling)
    # auto_update()

    # Auto-update with scrolling text and API caching (recommended)
    auto_update_with_scroll()

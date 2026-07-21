import os
import requests
from pixoo1664 import Pixoo
from PIL import Image, ImageDraw, ImageFont
import textwrap
from datetime import datetime
import io
import base64

# Загружаем .env, если установлен python-dotenv (необязательная зависимость)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# === Настройки (из переменных окружения / .env) ===
PIXOO_IP = os.environ.get("PIXOO_IP", "192.168.0.13")

# Singularity App API (https://singularity-app.com/wiki/api/)
# Токен создаётся на https://me.singularity-app.com → раздел "API Access".
# Требуется подписка Pro Elite.
SINGULARITY_API_URL = os.environ.get("SINGULARITY_API_URL", "https://api.singularity-app.com/v2")
SINGULARITY_TOKEN = os.environ.get("SINGULARITY_TOKEN", "")

WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY", "")
CITY = os.environ.get("CITY", "Warsaw")

# Nightscout API настройки
NIGHTSCOUT_URL = os.environ.get("NIGHTSCOUT_URL", "")
NIGHTSCOUT_TOKEN = os.environ.get("NIGHTSCOUT_TOKEN", "")

# Единицы измерения сахара: "mg/dL" или "mmol/L"
GLUCOSE_UNITS = os.environ.get("GLUCOSE_UNITS", "mmol/L")

pixoo = Pixoo(PIXOO_IP)

# Пиксельный шрифт 5x7 (можно нарисовать вручную)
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
    # Маленькие буквы (будут отображаться как большие)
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
    ' ': [[0],[0],[0],[0],[0]],
    '!': [[1],[1],[1],[0],[1]],
    '(': [[0,1],[1,0],[1,0],[1,0],[0,1]],
    ')': [[1,0],[0,1],[0,1],[0,1],[1,0]],
    # Символы трендов (настоящие стрелки)
    '↗': [[0,0,0,0,1],[0,0,0,1,1],[0,0,1,0,1],[0,1,0,0,0],[1,0,0,0,0]],
    '↘': [[1,0,0,0,0],[0,1,0,0,0],[0,0,1,0,1],[0,0,0,1,1],[0,0,0,0,1]],
    '→': [[0,0,0,0,0],[0,0,0,1,1],[1,1,1,1,1],[0,0,0,1,1],[0,0,0,0,0]],

    # Кириллические символы (русские буквы)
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

    # Маленькие русские буквы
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
    """Рисует символ пиксельным шрифтом"""
    # Проверяем, есть ли символ в шрифте (сначала как есть, потом в верхнем регистре)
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

    return len(pattern[0]) if pattern else 3  # Возвращаем ширину символа

def draw_pixel_text(draw, text, x, y, color, scale=1, spacing=1):
    """Рисует текст пиксельным шрифтом"""
    current_x = x
    for char in text:
        width = draw_pixel_char(draw, char, current_x, y, color, scale)
        current_x += (width + spacing) * scale

def draw_scrolling_text(draw, text, x, y, max_width, color, scroll_offset=0, scale=1, spacing=1):
    """Рисует текст с прокруткой"""
    text_width = get_text_width(text, scale, spacing)

    if text_width <= max_width:
        # Текст помещается, рисуем как обычно
        draw_pixel_text(draw, text, x, y, color, scale, spacing)
    else:
        # Текст не помещается, нужно прокручивать
        # Вычисляем, сколько символов помещается
        chars_per_screen = 0
        current_width = 0

        for i, char in enumerate(text):
            char_width = get_text_width(char, scale, spacing)
            if current_width + char_width <= max_width:
                current_width += char_width
                chars_per_screen += 1
            else:
                # Если это последний символ и он почти помещается, включаем его
                if i == len(text) - 1 and current_width + char_width <= max_width + 2:
                    chars_per_screen += 1
                break

        # Убеждаемся, что у нас есть хотя бы один символ
        if chars_per_screen == 0:
            chars_per_screen = 1

        # Определяем начальную позицию для прокрутки
        max_scroll_positions = len(text) - chars_per_screen + 1
        if max_scroll_positions <= 0:
            max_scroll_positions = 1
        start_pos = scroll_offset % max_scroll_positions

        # Рисуем видимую часть текста
        visible_text = text[start_pos:start_pos + chars_per_screen]
        draw_pixel_text(draw, visible_text, x, y, color, scale, spacing)

def get_text_width(text, scale=1, spacing=1):
    """Вычисляет ширину текста в пикселях"""
    width = 0
    for char in text:
        # Проверяем символ как есть, потом в верхнем регистре
        if char in PIXEL_FONT_5x7:
            char_width = len(PIXEL_FONT_5x7[char][0]) if PIXEL_FONT_5x7[char] else 3
        elif char.upper() in PIXEL_FONT_5x7:
            char_width = len(PIXEL_FONT_5x7[char.upper()][0]) if PIXEL_FONT_5x7[char.upper()] else 3
        else:
            char_width = 3
        width += (char_width + spacing) * scale
    return width - spacing * scale  # Убираем последний пробел

def get_singularity_tasks():
    """Получаем задачи из Singularity App (https://singularity-app.com/wiki/api/)"""
    url = f"{SINGULARITY_API_URL}/task"
    headers = {
        "Authorization": f"Bearer {SINGULARITY_TOKEN}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"Ошибка API Singularity: {response.status_code}")
            return None  # None = сбой связи (в отличие от пустого списка задач)

        raw_tasks = response.json()
        # API отдаёт объект {"tasks": [...]}; на всякий случай поддержим list и data/items
        if isinstance(raw_tasks, dict):
            raw_tasks = raw_tasks.get('tasks') or raw_tasks.get('data') or raw_tasks.get('items') or []

        tasks = [normalize_singularity_task(t) for t in raw_tasks]

        # Отбрасываем выполненные (в архиве) и удалённые задачи
        tasks = [t for t in tasks if not t['done']]

        # Сортируем: сначала высокий приоритет, затем по дате
        def sort_key(task):
            due_info = task.get('due')
            due_date = due_info.get('date', 'z') if due_info else 'z'
            return (-task.get('priority', 1), due_date)

        tasks.sort(key=sort_key)
        return tasks  # Полный список; на экран берутся первые 3
    except Exception as e:
        print(f"Ошибка получения задач: {e}")
        return None  # None = сбой связи

def normalize_singularity_task(task):
    """Приводим задачу Singularity к общему формату UI.

    Singularity priority: 0=высокий, 1=обычный, 2=низкий.
    Внутренний UI использует шкалу Todoist: 4=высокий, 3=средний, 1=обычный.
    """
    priority_map = {0: 4, 1: 1, 2: 1}
    sing_priority = task.get('priority', 1)

    # Срок: deadline может быть ISO-строкой или epoch (мс). Иначе пробуем start.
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

    return {
        'content': task.get('title', '').strip(),
        'priority': priority_map.get(sing_priority, 1),
        'due': due,
        'done': done,
    }

def get_weather():
    """Получаем погоду"""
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
        print(f"Ошибка получения погоды: {e}")
        return None

def convert_glucose_units(glucose_mg_dl, target_units):
    """Конвертирует уровень сахара между единицами измерения"""
    if target_units == "mmol/L":
        # Конвертация из mg/dL в mmol/L: разделить на 18.0182
        return round(glucose_mg_dl / 18.0182, 1)
    else:
        # Возвращаем как есть для mg/dL
        return glucose_mg_dl

def get_glucose_data():
    """Получаем данные о сахаре из Nightscout"""
    try:
        headers = {
            "api-secret": NIGHTSCOUT_TOKEN,
            "Content-Type": "application/json"
        }

        # Получаем последние записи о сахаре (последние 2 записи для сравнения тренда)
        url = f"{NIGHTSCOUT_URL}/api/v1/entries.json?count=2"
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            entries = response.json()
            if len(entries) >= 1:
                current = entries[0]
                current_glucose_mg_dl = current.get('sgv', 0)
                current_trend = current.get('direction', 'Unknown')

                # Конвертируем в нужные единицы
                current_glucose = convert_glucose_units(current_glucose_mg_dl, GLUCOSE_UNITS)

                # Определяем тренд
                trend_symbol = "→"  # по умолчанию
                if len(entries) >= 2:
                    previous = entries[1]
                    previous_glucose_mg_dl = previous.get('sgv', 0)
                    diff = current_glucose_mg_dl - previous_glucose_mg_dl

                    if diff > 0:
                        trend_symbol = "↗"
                    elif diff < 0:
                        trend_symbol = "↘"

                # Определяем цвет на основе уровня сахара (используем mg/dL для пороговых значений)
                if current_glucose_mg_dl < 70:
                    color = (255, 100, 100)  # Красный - низкий
                elif current_glucose_mg_dl > 180:
                    color = (255, 200, 100)  # Оранжевый - высокий
                else:
                    color = (100, 255, 100)  # Зеленый - нормальный

                return {
                    'glucose': current_glucose,
                    'trend': trend_symbol,
                    'color': color,
                    'direction': current_trend,
                    'units': GLUCOSE_UNITS
                }
        else:
            print(f"Ошибка Nightscout API: {response.status_code}")
            return None

    except Exception as e:
        print(f"Ошибка получения данных о сахаре: {e}")
        return None

def transliterate_russian(text):
    """Переводим русские буквы в латинские"""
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
    """Сокращает текст до максимальной длины с умным алгоритмом"""
    # Убираем спецсимволы, но оставляем пробелы и русские буквы
    import re
    text = re.sub(r'[^\w\s\u0400-\u04FF]', '', text)
    text = text.strip()

    # Если текст короткий, возвращаем как есть
    if len(text) <= max_len:
        return text

    # Пытаемся сократить умно
    words = text.split()
    if len(words) > 1:
        # Стратегия 1: Берем первые слова, которые помещаются
        result = ""
        for word in words:
            if len(result + word) + 1 <= max_len:  # +1 для пробела
                result += word + " "
            else:
                break
        if result.strip():
            return result.strip()

        # Стратегия 2: Берем первое слово + сокращения остальных
        if len(words[0]) < max_len - 2:
            abbrev = words[0]
            for word in words[1:]:
                if len(abbrev + word[0]) <= max_len:
                    abbrev += word[0]
                else:
                    break
            if len(abbrev) > len(words[0]):
                return abbrev

        # Стратегия 3: Только первые буквы слов
        abbrev = ''.join([w[0] for w in words[:max_len]])
        if len(abbrev) <= max_len:
            return abbrev

    # Одно длинное слово - обрезаем, но стараемся по слогам
    if len(text) > max_len:
        # Пытаемся найти хорошее место для обрезания
        for i in range(max_len-1, max(1, max_len-5), -1):
            if text[i] in 'aeiouAEIOUаеёиоуыэюяАЕЁИОУЫЭЮЯ':  # Обрезаем после гласной (латинской или русской)
                return text[:i+1]
        return text[:max_len]

    return text

def deadline_info(due):
    """По полю due задачи возвращает (метка, просрочено, сегодня).

    Метка: 'СЕГ' — сегодня, 'Nд' — через N дней, '-Nд' — просрочено на N дней.
    Возвращает (None, False, False), если срок не задан или не распознан.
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

def draw_weather_icon(draw, x, y, temp_str, color):
    """Рисует иконку погоды"""
    # Простая иконка термометра
    for i in range(5):
        draw.point((x, y+i), fill=color)
    draw.point((x-1, y+5), fill=color)
    draw.point((x+1, y+5), fill=color)
    draw.point((x, y+6), fill=color)

    # Температура рядом
    draw_pixel_text(draw, temp_str, x+4, y, color, scale=1)

def draw_priority_icon(draw, x, y, priority, color):
    """Рисует иконку приоритета"""
    if priority == 4:  # Высокий приоритет - восклицательный знак
        for i in range(3):
            draw.point((x, y+i), fill=color)
        draw.point((x, y+4), fill=color)
    elif priority == 3:  # Средний приоритет - стрелка вверх
        draw.point((x, y+1), fill=color)
        draw.point((x-1, y+2), fill=color)
        draw.point((x+1, y+2), fill=color)
    else:  # Низкий приоритет - точка
        draw.point((x, y+2), fill=color)

def create_task_image(tasks, scroll_offset=0):
    """Создаём изображение с задачами"""
    img = Image.new("RGB", size=(64, 64), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)

    # === ЗАГОЛОВОК ===
    # Время слева
    current_time = datetime.now().strftime("%H:%M")
    draw_pixel_text(draw, current_time, 2, 2, (100, 200, 255), scale=1)

    # Погода справа
    weather = get_weather()
    if weather:
        weather_x = 64 - get_text_width(weather) - 2
        draw_pixel_text(draw, weather, weather_x, 2, (255, 200, 100), scale=1)

    # Разделительная линия
    for x in range(64):
        draw.point((x, 10), fill=(50, 50, 50))

    if not tasks:
        # Если нет задач
        msg = "НЕТ ЗАДАЧ"
        draw_pixel_text(draw, msg, (64 - get_text_width(msg)) // 2, 28, (0, 220, 120), scale=1)

    # === ЗАДАЧИ ===
    y_pos = 12

    for i, task in enumerate(tasks[:3]):  # Максимум 3 задачи
        task_name = task['content']
        priority = task.get('priority', 1)
        due_date = task.get('due')
        _, overdue, is_today = deadline_info(due_date)

        # Определяем цвет
        if overdue:
            color = (255, 60, 60)    # Красный для просроченных
        elif is_today:
            color = (255, 255, 100)  # Желтый для задач на сегодня
        elif priority == 4:
            color = (255, 100, 100)  # Красный для высокого приоритета
        elif priority == 3:
            color = (255, 180, 100)  # Оранжевый для среднего
        else:
            color = (150, 150, 255)  # Голубой для обычных

        # Иконка приоритета (уменьшенная)
        draw_priority_icon(draw, 2, y_pos, priority, color)

        # Номер задачи (уменьшенный)
        draw_pixel_text(draw, f"{i+1}", 7, y_pos, color, scale=1)

        # Текст задачи (с прокруткой)
        # Убираем спецсимволы для лучшего отображения, но оставляем русские буквы
        import re
        clean_text = re.sub(r'[^\w\s\u0400-\u04FF]', '', task_name).strip()
        draw_scrolling_text(draw, clean_text, 12, y_pos, 50, color, scroll_offset, scale=1)

        y_pos += 12  # Уменьшенный отступ между задачами

    # Бейдж скрытых задач "+N", если открытых больше трёх
    hidden = len(tasks) - 3
    if hidden > 0:
        badge = f"+{hidden}"
        badge_x = 64 - get_text_width(badge) - 2
        draw_pixel_text(draw, badge, badge_x, 48, (180, 180, 180), scale=1)

    # === НИЖНЯЯ ПАНЕЛЬ ===
    # Разделительная линия
    for x in range(64):
        draw.point((x, 54), fill=(50, 50, 50))

    # Получаем данные о сахаре
    glucose_data = get_glucose_data()

    if glucose_data:
        # Отображаем сахар слева
        glucose_text = f"{glucose_data['glucose']}"
        draw_pixel_text(draw, glucose_text, 2, 57, glucose_data['color'], scale=1)

        # Отображаем тренд рядом с сахаром
        trend_x = 2 + get_text_width(glucose_text) + 2
        draw_pixel_text(draw, glucose_data['trend'], trend_x, 57, glucose_data['color'], scale=1)

        # Дата справа
        current_date = datetime.now().strftime("%d.%m")
        date_x = 64 - get_text_width(current_date) - 2
        draw_pixel_text(draw, current_date, date_x, 57, (120, 120, 120), scale=1)
    else:
        # Если нет данных о сахаре, отображаем только дату по центру
        current_date = datetime.now().strftime("%d.%m")
        date_x = (64 - get_text_width(current_date)) // 2
        draw_pixel_text(draw, current_date, date_x, 57, (120, 120, 120), scale=1)

    return img

def create_task_image_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset=0, stale=False):
    """Создаём изображение с задачами используя кэшированные данные"""
    img = Image.new("RGB", size=(64, 64), color=(0, 0, 0))
    draw = ImageDraw.Draw(img)

    # === ЗАГОЛОВОК ===
    # Время слева
    current_time = datetime.now().strftime("%H:%M")
    draw_pixel_text(draw, current_time, 2, 2, (100, 200, 255), scale=1)

    # Погода справа (из кэша)
    if cached_weather:
        weather_x = 64 - get_text_width(cached_weather) - 2
        draw_pixel_text(draw, cached_weather, weather_x, 2, (255, 200, 100), scale=1)

    # Индикатор устаревших данных (API недоступен)
    if stale:
        draw_stale_indicator(draw)

    # Разделительная линия
    for x in range(64):
        draw.point((x, 10), fill=(50, 50, 50))

    if not cached_tasks:
        # Если нет задач
        msg = "НЕТ ЗАДАЧ"
        draw_pixel_text(draw, msg, (64 - get_text_width(msg)) // 2, 28, (0, 220, 120), scale=1)

    # === ЗАДАЧИ ===
    y_pos = 12

    for i, task in enumerate(cached_tasks[:3]):  # Максимум 3 задачи
        task_name = task['content']
        priority = task.get('priority', 1)
        due_date = task.get('due')
        _, overdue, is_today = deadline_info(due_date)

        # Определяем цвет
        if overdue:
            color = (255, 60, 60)    # Красный для просроченных
        elif is_today:
            color = (255, 255, 100)  # Желтый для задач на сегодня
        elif priority == 4:
            color = (255, 100, 100)  # Красный для высокого приоритета
        elif priority == 3:
            color = (255, 180, 100)  # Оранжевый для среднего
        else:
            color = (150, 150, 255)  # Голубой для обычных

        # Иконка приоритета (уменьшенная)
        draw_priority_icon(draw, 2, y_pos, priority, color)

        # Номер задачи (уменьшенный)
        draw_pixel_text(draw, f"{i+1}", 7, y_pos, color, scale=1)

        # Текст задачи (с прокруткой)
        # Убираем спецсимволы для лучшего отображения, но оставляем русские буквы
        import re
        clean_text = re.sub(r'[^\w\s\u0400-\u04FF]', '', task_name).strip()
        draw_scrolling_text(draw, clean_text, 12, y_pos, 50, color, scroll_offset, scale=1)

        y_pos += 12  # Уменьшенный отступ между задачами

    # Бейдж скрытых задач "+N", если открытых больше трёх
    hidden = len(cached_tasks) - 3
    if hidden > 0:
        badge = f"+{hidden}"
        badge_x = 64 - get_text_width(badge) - 2
        draw_pixel_text(draw, badge, badge_x, 48, (180, 180, 180), scale=1)

    # === НИЖНЯЯ ПАНЕЛЬ ===
    # Разделительная линия
    for x in range(64):
        draw.point((x, 54), fill=(50, 50, 50))

    # Данные о сахаре (из кэша)
    if cached_glucose_data:
        # Отображаем сахар слева
        glucose_text = f"{cached_glucose_data['glucose']}"
        draw_pixel_text(draw, glucose_text, 2, 57, cached_glucose_data['color'], scale=1)

        # Отображаем тренд рядом с сахаром
        trend_x = 2 + get_text_width(glucose_text) + 2
        draw_pixel_text(draw, cached_glucose_data['trend'], trend_x, 57, cached_glucose_data['color'], scale=1)

        # Дата справа
        current_date = datetime.now().strftime("%d.%m")
        date_x = 64 - get_text_width(current_date) - 2
        draw_pixel_text(draw, current_date, date_x, 57, (120, 120, 120), scale=1)
    else:
        # Если нет данных о сахаре, отображаем только дату по центру
        current_date = datetime.now().strftime("%d.%m")
        date_x = (64 - get_text_width(current_date)) // 2
        draw_pixel_text(draw, current_date, date_x, 57, (120, 120, 120), scale=1)

    return img

def draw_stale_indicator(draw):
    """Красная точка в правом верхнем углу: данные устарели (API недоступен)"""
    for dx in range(2):
        for dy in range(2):
            draw.point((62 + dx, dy), fill=(255, 40, 40))

def add_animation_frame(img, frame_num):
    """Добавляет анимацию (опционально)"""
    draw = ImageDraw.Draw(img)

    # Мигающая точка как индикатор активности
    if frame_num % 2 == 0:
        draw.point((62, 2), fill=(255, 255, 255))
        draw.point((61, 2), fill=(255, 255, 255))
        draw.point((62, 3), fill=(255, 255, 255))
        draw.point((61, 3), fill=(255, 255, 255))

    return img

def display_tasks(scroll_offset=0):
    """Основная функция"""
    print("📋 Получаем задачи из Singularity App...")
    tasks = get_singularity_tasks()

    if not tasks:
        print("❌ Нет задач")
    else:
        print(f"✅ Найдено задач: {len(tasks)}")
        for i, task in enumerate(tasks):
            priority_icon = "🔴" if task.get('priority', 1) == 4 else "🟡" if task.get('priority', 1) == 3 else "⚪"
            original = task['content'][:30]
            import re
            clean_text = re.sub(r'[^\w\s\u0400-\u04FF]', '', task['content']).strip()
            print(f"{i+1}. {priority_icon} {original}")
            print(f"   → На экране: {clean_text[:20]}...")

    # Получаем данные о сахаре
    print("🍯 Получаем данные о сахаре...")
    glucose_data = get_glucose_data()

    if glucose_data:
        # Определяем статус на основе исходных значений в mg/dL
        glucose_mg_dl = glucose_data['glucose'] * 18.0182 if GLUCOSE_UNITS == "mmol/L" else glucose_data['glucose']
        glucose_status = "🟢" if glucose_mg_dl < 180 and glucose_mg_dl > 70 else "🟡" if glucose_mg_dl > 180 else "🔴"
        print(f"{glucose_status} Сахар: {glucose_data['glucose']} {glucose_data['units']} {glucose_data['trend']} ({glucose_data['direction']})")
    else:
        print("❌ Не удалось получить данные о сахаре")

    # Создаём и отправляем изображение
    print("🎨 Создаём изображение...")
    img = create_task_image(tasks, scroll_offset)

    print("📡 Отправляем на Pixoo64...")
    try:
        result = pixoo.send_image(img)  # type: ignore
        if isinstance(result, dict) and result.get('error_code') == 0:
            print("✨ Задачи и сахар успешно отображены на экране!")
        else:
            print(f"⚠️ Ошибка отправки: {result}")
    except Exception as e:
        print(f"⚠️ Ошибка отправки: {e}")

def display_tasks_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset=0, stale=False):
    """Отображение задач с использованием кэшированных данных"""
    # Создаём и отправляем изображение с кэшированными данными
    img = create_task_image_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset, stale)

    try:
        result = pixoo.send_image(img)  # type: ignore
        if isinstance(result, dict) and result.get('error_code') == 0:
            print("✨ Данные отображены на экране!")
        else:
            print(f"⚠️ Ошибка отправки: {result}")
    except Exception as e:
        print(f"⚠️ Ошибка отправки: {e}")

def auto_update_with_scroll():
    """Автоматическое обновление с прокруткой текста и кэшированием данных"""
    import time
    from datetime import datetime, timedelta

    print("🔄 Запуск автоматического обновления с прокруткой...")
    print("📊 API обновляется каждые 5 минут")
    print("📜 Текст прокручивается каждые 0.5 секунды")
    print("⛔ Нажмите Ctrl+C для остановки\n")

    # Кэшированные данные
    cached_tasks = []
    cached_glucose_data = None
    cached_weather = None
    last_api_update = datetime.now() - timedelta(minutes=10)  # Принудительное обновление при старте
    last_success = None  # Время последнего успешного получения задач

    scroll_offset = 0
    api_update_interval = 5 * 60  # 5 минут в секундах
    scroll_interval = 0.5  # 0.5 секунды для прокрутки
    stale_threshold = 15 * 60  # Данные считаются устаревшими после 15 минут без успеха

    try:
        while True:
            current_time = datetime.now()

            # Проверяем, нужно ли обновить API данные
            if (current_time - last_api_update).total_seconds() >= api_update_interval:
                print("🔄 Обновляем данные из API...")

                # Обновляем задачи (None = сбой связи, кэш сохраняем)
                print("📋 Получаем задачи из Singularity App...")
                fresh_tasks = get_singularity_tasks()
                if fresh_tasks is not None:
                    cached_tasks = fresh_tasks
                    last_success = current_time
                    print(f"✅ Найдено задач: {len(cached_tasks)}")
                else:
                    print("⚠️ Сбой API — показываем кэш")

                # Обновляем данные о сахаре
                print("🍯 Получаем данные о сахаре...")
                fresh_glucose = get_glucose_data()
                if fresh_glucose is not None:
                    cached_glucose_data = fresh_glucose
                    glucose_mg_dl = cached_glucose_data['glucose'] * 18.0182 if GLUCOSE_UNITS == "mmol/L" else cached_glucose_data['glucose']
                    glucose_status = "🟢" if glucose_mg_dl < 180 and glucose_mg_dl > 70 else "🟡" if glucose_mg_dl > 180 else "🔴"
                    print(f"{glucose_status} Сахар: {cached_glucose_data['glucose']} {cached_glucose_data['units']} {cached_glucose_data['trend']}")
                else:
                    print("❌ Не удалось получить данные о сахаре")

                # Обновляем погоду
                print("🌤️ Получаем погоду...")
                fresh_weather = get_weather()
                if fresh_weather is not None:
                    cached_weather = fresh_weather
                    print(f"🌡️ Температура: {cached_weather}")
                else:
                    print("❌ Не удалось получить погоду")

                last_api_update = current_time
                print("✅ Цикл обновления завершён!")

            # Данные устарели, если задачи не обновлялись дольше порога
            stale = last_success is None or (current_time - last_success).total_seconds() >= stale_threshold

            # Отображаем с текущим offset прокрутки
            display_tasks_with_cache(cached_tasks, cached_glucose_data, cached_weather, scroll_offset, stale)

            scroll_offset += 1  # Прокручиваем текст
            next_api_update = api_update_interval - (current_time - last_api_update).total_seconds()

            print(f"\n⏰ Следующая прокрутка через {scroll_interval}с, обновление API через {int(next_api_update/60)}м {int(next_api_update%60)}с")
            print("-" * 40)
            time.sleep(scroll_interval)

    except KeyboardInterrupt:
        print("\n\n🛑 Автоматическое обновление остановлено")

def auto_update():
    """Автоматическое обновление каждые 5 минут"""
    import time

    print("🔄 Запуск автоматического обновления каждые 5 минут...")
    print("⛔ Нажмите Ctrl+C для остановки\n")

    try:
        while True:
            display_tasks()
            print("\n⏰ Следующее обновление через 5 минут...")
            print("-" * 40)
            time.sleep(300)
    except KeyboardInterrupt:
        print("\n\n🛑 Автоматическое обновление остановлено")

if __name__ == "__main__":
    # Разовое обновление
    display_tasks()

    # Раскомментируйте для автообновления каждые 5 минут (без прокрутки)
    # auto_update()

    # Автообновление с прокруткой текста и кэшированием API (рекомендуется)
    auto_update_with_scroll()

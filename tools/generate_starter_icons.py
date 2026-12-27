#!/usr/bin/env python3
"""
Generate Android 17 / One UI 9 RRO overlay sources and WebUI preview SVGs
for both 'oneui_dark' and 'ios27_dark' icon styles.

If a custom PNG exists in custom_icons/<style>/<app_id>.png, it is used in place
of the generated vector foreground/launcher icon.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "apps.json"
OVERLAYS_SRC = ROOT / "overlays_src"
CUSTOM_ICONS = ROOT / "custom_icons"
WEBROOT_PREVIEWS = ROOT / "module" / "webroot" / "previews"

# Clean 108x108 adaptive-icon safe-zone vector paths (centered around 54,54, safe radius 33)
GLYPH_PATHS: dict[str, list[tuple[str, float]]] = {
    "phone": [
        ("M37.5,33.5 C39.5,31.5 42.5,31.5 44.5,33.8 L48.2,38.4 C49.8,40.4 49.6,43.2 47.8,45.0 L45.3,47.5 C47.9,52.8 52.2,57.1 57.5,59.7 L60.0,57.2 C61.8,55.4 64.6,55.2 66.6,56.8 L71.2,60.5 C73.5,62.5 73.5,65.5 71.5,67.5 L68.2,70.8 C65.4,73.6 60.8,74.2 56.8,72.4 C46.4,67.7 37.3,58.6 32.6,48.2 C30.8,44.2 31.4,39.6 34.2,36.8 Z", 1.0),
    ],
    "messages": [
        ("M32,40 C32,34.5 36.5,30 42,30 L66,30 C71.5,30 76,34.5 76,40 L76,56 C76,61.5 71.5,66 66,66 L52,66 L41,74 L41,66 C36,65.4 32,61.1 32,56 Z", 1.0),
        ("M43,45 L65,45 L65,48.5 L43,48.5 Z", 0.35),
        ("M43,52.5 L58,52.5 L58,56 L43,56 Z", 0.35),
    ],
    "contacts": [
        ("M54,32 C59.8,32 64.5,36.7 64.5,42.5 C64.5,48.3 59.8,53 54,53 C48.2,53 43.5,48.3 43.5,42.5 C43.5,36.7 48.2,32 54,32 Z", 1.0),
        ("M34,71 C34,61.8 42.9,56.5 54,56.5 C65.1,56.5 74,61.8 74,71 L74,73.5 C74,74.8 72.9,76 71.5,76 L36.5,76 C35.1,76 34,74.8 34,73.5 Z", 0.9),
    ],
    "camera": [
        ("M33,42 C33,38.7 35.7,36 39,36 L44,36 L47,32 L61,32 L64,36 L69,36 C72.3,36 75,38.7 75,42 L75,67 C75,70.3 72.3,73 69,73 L39,73 C35.7,73 33,70.3 33,67 Z", 0.95),
        ("M54,44 C59.8,44 64.5,48.7 64.5,54.5 C64.5,60.3 59.8,65 54,65 C48.2,65 43.5,60.3 43.5,54.5 C43.5,48.7 48.2,44 54,44 Z", 0.25),
        ("M54,48.5 C57.3,48.5 60,51.2 60,54.5 C60,57.8 57.3,60.5 54,60.5 C50.7,60.5 48,57.8 48,54.5 C48,51.2 50.7,48.5 54,48.5 Z", 1.0),
    ],
    "gallery": [
        ("M54,31 C58.5,31 61.5,36.5 58.8,42.5 C57.2,46.0 54,48.5 54,48.5 C54,48.5 50.8,46.0 49.2,42.5 C46.5,36.5 49.5,31 54,31 Z", 1.0),
        ("M54,77 C49.5,77 46.5,71.5 49.2,65.5 C50.8,62.0 54,59.5 54,59.5 C54,59.5 57.2,62.0 58.8,65.5 C61.5,71.5 58.5,77 54,77 Z", 0.85),
        ("M31,54 C31,49.5 36.5,46.5 42.5,49.2 C46.0,50.8 48.5,54 48.5,54 C48.5,54 46.0,57.2 42.5,58.8 C36.5,61.5 31,58.5 31,54 Z", 0.85),
        ("M77,54 C77,58.5 71.5,61.5 65.5,58.8 C62.0,57.2 59.5,54 59.5,54 C59.5,54 62.0,50.8 65.5,49.2 C71.5,46.5 77,49.5 77,54 Z", 1.0),
        ("M54,49.5 C56.5,49.5 58.5,51.5 58.5,54 C58.5,56.5 56.5,58.5 54,58.5 C51.5,58.5 49.5,56.5 49.5,54 C49.5,51.5 51.5,49.5 54,49.5 Z", 1.0),
    ],
    "settings": [
        ("M50.5,31 L57.5,31 L59,36.8 C60.7,37.3 62.3,38.0 63.8,38.9 L69,35.8 L73.9,40.7 L70.8,45.9 C71.7,47.4 72.4,49.0 72.9,50.7 L78.7,52.2 L78.7,59.2 L72.9,60.7 C72.4,62.4 71.7,64.0 70.8,65.5 L73.9,70.7 L69,75.6 L63.8,72.5 C62.3,73.4 60.7,74.1 59,74.6 L57.5,80.4 L50.5,80.4 L49,74.6 C47.3,74.1 45.7,73.4 44.2,72.5 L39,75.6 L34.1,70.7 L37.2,65.5 C36.3,64.0 35.6,62.4 35.1,60.7 L29.3,59.2 L29.3,52.2 L35.1,50.7 C35.6,49.0 36.3,47.4 37.2,45.9 L34.1,40.7 L39,35.8 L44.2,38.9 C45.7,38.0 47.3,37.3 49,36.8 Z", 0.95),
        ("M54,47.2 C58.7,47.2 62.5,51.0 62.5,55.7 C62.5,60.4 58.7,64.2 54,64.2 C49.3,64.2 45.5,60.4 45.5,55.7 C45.5,51.0 49.3,47.2 54,47.2 Z", 0.2),
    ],
    "clock": [
        ("M54,31 C66.7,31 77,41.3 77,54 C77,66.7 66.7,77 54,77 C41.3,77 31,66.7 31,54 C31,41.3 41.3,31 54,31 Z", 0.25),
        ("M52,39 L56,39 L56,55 L66,61 L64,64.5 L52,57 Z", 1.0),
        ("M54,35 C64.5,35 73,43.5 73,54 C73,64.5 64.5,73 54,73 C43.5,73 35,64.5 35,54 C35,43.5 43.5,35 54,35 M54,31 C41.3,31 31,41.3 31,54 C31,66.7 41.3,77 54,77 C66.7,77 77,66.7 77,54 C77,41.3 66.7,31 54,31 Z", 0.95),
    ],
    "calendar": [
        ("M34,37 C34,34.2 36.2,32 39,32 L69,32 C71.8,32 74,34.2 74,37 L74,45 L34,45 Z", 1.0),
        ("M34,47 L74,47 L74,70 C74,72.8 71.8,75 69,75 L39,75 C36.2,75 34,72.8 34,70 Z", 0.3),
        ("M42,54 L49,54 L49,61 L42,61 Z M52,54 L59,54 L59,61 L52,61 Z M62,54 L67,54 L67,61 L62,61 Z", 0.95),
    ],
    "calculator": [
        ("M35,32 L73,32 C75.2,32 77,33.8 77,36 L77,46 L31,46 L31,36 C31,33.8 32.8,32 35,32 Z", 0.35),
        ("M35,51 L47,51 L47,61 L35,61 Z M35,64 L47,64 L47,74 L35,74 Z", 0.75),
        ("M50,51 L60,51 L60,61 L50,61 Z M50,64 L60,64 L60,74 L50,74 Z", 0.75),
        ("M63,51 L73,51 L73,74 L63,74 Z", 1.0),
    ],
    "myfiles": [
        ("M32,40 C32,36.7 34.7,34 38,34 L49,34 L54,39 L70,39 C73.3,39 76,41.7 76,45 L76,68 C76,71.3 73.3,74 70,74 L38,74 C34.7,74 32,71.3 32,68 Z", 0.95),
        ("M38,47 L70,47 L70,51 L38,51 Z", 0.25),
    ],
    "internet": [
        ("M54,35 C64.5,35 73,43.5 73,54 C73,64.5 64.5,73 54,73 C43.5,73 35,64.5 35,54 C35,43.5 43.5,35 54,35 Z", 0.85),
        ("M28,60 C35,50 67,38 80,46 C81.5,47 80.5,49.5 78.5,50.5 C64,45 40,54 31,64 C29,65 27,62 28,60 Z", 1.0),
    ],
    "notes": [
        ("M36,31 L65,31 L73,39 L73,73 C73,75.2 71.2,77 69,77 L36,77 C33.8,77 32,75.2 32,73 L32,35 C32,32.8 33.8,31 36,31 Z", 0.9),
        ("M40,47 L65,47 L65,50.5 L40,50.5 Z M40,55 L65,55 L65,58.5 L40,58.5 Z M40,63 L56,63 L56,66.5 L40,66.5 Z", 0.28),
    ],
    "weather": [
        ("M60,34 C66.1,34 71,38.9 71,45 C71,51.1 66.1,56 60,56 C53.9,56 49,51.1 49,45 C49,38.9 53.9,34 60,34 Z", 0.75),
        ("M42,47 C47.5,47 52.1,50.8 53.3,56 L59,56 C63.4,56 67,59.6 67,64 C67,68.4 63.4,72 59,72 L40,72 C34.5,72 30,67.5 30,62 C30,56.9 33.8,52.7 38.7,52.1 C39.7,49.1 40.7,47 42,47 Z", 1.0),
    ],
    "store": [
        ("M35,44 L73,44 L70,73 C69.8,75.2 67.9,77 65.7,77 L42.3,77 C40.1,77 38.2,75.2 38,73 Z", 0.95),
        ("M45,44 L45,39 C45,34.0 49.0,30 54,30 C59.0,30 63,34.0 63,39 L63,44 L59,44 L59,39 C59,36.2 56.8,34 54,34 C51.2,34 49,36.2 49,39 L49,44 Z", 1.0),
    ],
    "music": [
        ("M48,35 L72,31 L72,62 C72,66.4 68.4,70 64,70 C59.6,70 56,66.4 56,62 C56,57.6 59.6,54 64,54 C65.5,54 66.9,54.4 68,55.2 L68,40 L52,42.7 L52,66 C52,70.4 48.4,74 44,74 C39.6,74 36,70.4 36,66 C36,61.6 39.6,58 44,58 C45.5,58 46.9,58.4 48,59.2 Z", 1.0),
    ],
    "health": [
        ("M54,74 C54,74 33,61.5 33,46.5 C33,39.0 38.8,33.5 45.8,33.5 C49.9,33.5 52.6,35.6 54,38.0 C55.4,35.6 58.1,33.5 62.2,33.5 C69.2,33.5 75,39.0 75,46.5 C75,61.5 54,74 54,74 Z", 0.95),
    ],
    "whatsapp": [
        ("M54,31 C66.7,31 77,41.3 77,54 C77,66.7 66.7,77 54,77 C49.9,77 46.1,75.9 42.8,74.1 L32,77 L35,66.6 C32.5,63.0 31,58.7 31,54 C31,41.3 41.3,31 54,31 Z", 0.3),
        ("M44.5,41.5 C46.0,40.0 48.0,40.2 49.2,41.8 L51.4,44.8 C52.4,46.2 52.1,48.0 50.8,49.1 L49.4,50.3 C51.1,53.6 54.4,56.9 57.7,58.6 L58.9,57.2 C60.0,55.9 61.8,55.6 63.2,56.6 L66.2,58.8 C67.8,60.0 68.0,62.0 66.5,63.5 L64.5,65.5 C62.5,67.5 59.0,67.8 56.0,66.2 C48.8,62.5 45.5,59.2 41.8,52.0 C40.2,49.0 40.5,45.5 42.5,43.5 Z", 1.0),
    ],
    "instagram": [
        ("M38,32 L70,32 C73.3,32 76,34.7 76,38 L76,70 C76,73.3 73.3,76 70,76 L38,76 C34.7,76 32,73.3 32,70 L32,38 C32,34.7 34.7,32 38,32 Z", 0.25),
        ("M54,42 C60.6,42 66,47.4 66,54 C66,60.6 60.6,66 54,66 C47.4,66 42,60.6 42,54 C42,47.4 47.4,42 54,42 M54,46.5 C49.9,46.5 46.5,49.9 46.5,54 C46.5,58.1 49.9,61.5 54,61.5 C58.1,61.5 61.5,58.1 61.5,54 C61.5,49.9 58.1,46.5 54,46.5 Z", 1.0),
        ("M67,38.5 C68.4,38.5 69.5,39.6 69.5,41 C69.5,42.4 68.4,43.5 67,43.5 C65.6,43.5 64.5,42.4 64.5,41 C64.5,39.6 65.6,38.5 67,38.5 Z", 1.0),
    ],
    "youtube": [
        ("M32,43 C32,38.0 36.0,35 42,35 L66,35 C72.0,35 76,38.0 76,43 L76,65 C76,70.0 72.0,73 66,73 L42,73 C36.0,73 32,70.0 32,65 Z", 0.3),
        ("M47,44 L66,54 L47,64 Z", 1.0),
    ],
    "tiktok": [
        ("M58,31 L64,31 C64.6,36.8 68.4,41.4 74,42.5 L74,48.5 C69.8,48.2 66.2,46.6 63.5,44.2 L63.5,61.5 C63.5,69.8 56.8,76.5 48.5,76.5 C40.2,76.5 33.5,69.8 33.5,61.5 C33.5,53.2 40.2,46.5 48.5,46.5 L50,46.5 L50,52.8 L48.5,52.8 C43.7,52.8 39.8,56.7 39.8,61.5 C39.8,66.3 43.7,70.2 48.5,70.2 C53.3,70.2 57.5,66.3 57.5,61.5 Z", 1.0),
    ],
    "x": [
        ("M34,33 L44,33 L55.5,49 L68,33 L74,33 L58.5,53 L75,75 L65,75 L52.5,58 L39,75 L33,75 L49.5,54 Z", 1.0),
    ],
    "telegram": [
        ("M74,34 L66,72 C65.4,74.8 63.5,75.5 61.0,74.2 L48.5,65.0 L42.5,70.8 C41.8,71.5 41.2,72.1 39.8,72.1 L40.7,59.3 L64.0,38.2 C65.0,37.3 63.8,36.8 62.4,37.7 L33.6,55.8 L28,54.0 C25.3,53.2 25.2,51.3 28.6,50.0 L70.2,34.0 C72.5,33.1 74.5,34.5 74,34 Z", 1.0),
    ],
    "discord": [
        ("M36,41 C41,37.5 46,36.5 46,36.5 L47.5,39.5 C51.8,38.8 56.2,38.8 60.5,39.5 L62,36.5 C62,36.5 67,37.5 72,41 C75.5,48.5 77,57 76,66 C71.5,69.5 66,71.5 66,71.5 L63.5,67.5 C65.5,66.7 67.3,65.6 69,64.3 C60.5,68.2 47.5,68.2 39,64.3 C40.7,65.6 42.5,66.7 44.5,67.5 L42,71.5 C42,71.5 36.5,69.5 32,66 C31,57 32.5,48.5 36,41 Z", 0.9),
        ("M45.5,51.5 C47.7,51.5 49.5,53.5 49.5,56 C49.5,58.5 47.7,60.5 45.5,60.5 C43.3,60.5 41.5,58.5 41.5,56 C41.5,53.5 43.3,51.5 45.5,51.5 Z M62.5,51.5 C64.7,51.5 66.5,53.5 66.5,56 C66.5,58.5 64.7,60.5 62.5,60.5 C60.3,60.5 58.5,58.5 58.5,56 C58.5,53.5 60.3,51.5 62.5,51.5 Z", 0.2),
    ],
    "spotify": [
        ("M54,31 C66.7,31 77,41.3 77,54 C77,66.7 66.7,77 54,77 C41.3,77 31,66.7 31,54 C31,41.3 41.3,31 54,31 Z", 0.25),
        ("M40,46 C49,43.5 60,44.2 68.5,48.5 L66.5,52.2 C59,48.5 49.5,47.8 41.5,50 Z", 1.0),
        ("M42,54.5 C49.5,52.5 58.5,53.2 65.5,57 L63.8,60.2 C57.5,56.8 49.8,56.2 43.2,58 Z", 0.9),
        ("M44,62.5 C50,61.0 57,61.6 62.5,64.5 L61,67.3 C56.2,64.8 50.2,64.2 45,65.5 Z", 0.8),
    ],
    "chrome": [
        ("M54,31 C66.7,31 77,41.3 77,54 C77,66.7 66.7,77 54,77 C41.3,77 31,66.7 31,54 C31,41.3 41.3,31 54,31 Z", 0.3),
        ("M54,44 C59.5,44 64,48.5 64,54 C64,59.5 59.5,64 54,64 C48.5,64 44,59.5 44,54 C44,48.5 48.5,44 54,44 Z", 1.0),
    ],
    "gmail": [
        ("M33,40 C33,37.2 35.2,35 38,35 L70,35 C72.8,35 75,37.2 75,40 L75,68 C75,70.8 72.8,73 70,73 L38,73 C35.2,73 33,70.8 33,68 Z", 0.25),
        ("M35,40 L54,55 L73,40 L73,46 L54,61 L35,46 Z", 1.0),
    ],
    "maps": [
        ("M54,30 C63.4,30 71,37.6 71,47 C71,59.5 54,77 54,77 C54,77 37,59.5 37,47 C37,37.6 44.6,30 54,30 Z", 0.95),
        ("M54,40.5 C57.6,40.5 60.5,43.4 60.5,47 C60.5,50.6 57.6,53.5 54,53.5 C50.4,53.5 47.5,50.6 47.5,47 C47.5,43.4 50.4,40.5 54,40.5 Z", 0.2),
    ],
    "photos": [
        ("M54,31 C60.1,31 65,35.9 65,42 L65,54 L54,54 C47.9,54 43,49.1 43,43 C43,36.4 47.9,31 54,31 Z", 1.0),
        ("M77,54 C77,60.1 72.1,65 66,65 L54,65 L54,54 C54,47.9 58.9,43 65,43 C71.6,43 77,47.9 77,54 Z", 0.8),
        ("M54,77 C47.9,77 43,72.1 43,66 L43,54 L54,54 C60.1,54 65,58.9 65,65 C65,71.6 60.1,77 54,77 Z", 0.65),
        ("M31,54 C31,47.9 35.9,43 42,43 L54,43 L54,54 C54,60.1 49.1,65 43,65 C36.4,65 31,60.1 31,54 Z", 0.85),
    ],
    "playstore": [
        ("M37,33 L73,54 L37,75 Z", 0.95),
        ("M37,33 L58,54 L37,75 Z", 0.35),
    ],
    "reddit": [
        ("M54,40 C65.5,40 75,47.6 75,57 C75,66.4 65.5,74 54,74 C42.5,74 33,66.4 33,57 C33,47.6 42.5,40 54,40 Z", 0.95),
        ("M46.5,53.5 C48.4,53.5 50,55.1 50,57 C50,58.9 48.4,60.5 46.5,60.5 C44.6,60.5 43,58.9 43,57 C43,55.1 44.6,53.5 46.5,53.5 Z M61.5,53.5 C63.4,53.5 65,55.1 65,57 C65,58.9 63.4,60.5 61.5,60.5 C59.6,60.5 58,58.9 58,57 C58,55.1 59.6,53.5 61.5,53.5 Z", 0.2),
        ("M64,32 C66.2,32 68,33.8 68,36 C68,38.2 66.2,40 64,40 C61.8,40 60,38.2 60,36 C60,33.8 61.8,32 64,32 Z", 1.0),
    ],
    "snapchat": [
        ("M54,32 C62.8,32 67,38.5 67,46.5 L67,52 C69.5,52.8 72,54.2 72,56.5 C72,58.5 69.5,59.5 67.5,60 C68.5,63.5 71.5,66.2 75,67.5 C72,70.2 67.5,71.2 64,71.5 C61.5,73.8 58,75 54,75 C50,75 46.5,73.8 44,71.5 C40.5,71.2 36,70.2 33,67.5 C36.5,66.2 39.5,63.5 40.5,60 C38.5,59.5 36,58.5 36,56.5 C36,54.2 38.5,52.8 41,52 L41,46.5 C41,38.5 45.2,32 54,32 Z", 1.0),
    ],
    "facebook": [
        ("M58,76 L58,57 L65,57 L66.2,49 L58,49 L58,44 C58,41.6 59.1,40 62.5,40 L66.5,40 L66.5,33 C65.1,32.7 62.6,32.5 59.8,32.5 C52.8,32.5 48.5,36.8 48.5,44.2 L48.5,49 L41.5,49 L41.5,57 L48.5,57 L48.5,76 Z", 1.0),
    ],
    "messenger": [
        ("M54,31 C66.7,31 77,40.4 77,52.2 C77,64.0 66.7,73.4 54,73.4 C51.6,73.4 49.3,73.0 47.1,72.4 L38,76 L40.2,67.8 C34.6,64.0 31,58.4 31,52.2 C31,40.4 41.3,31 54,31 Z", 0.3),
        ("M41,57 L51.5,46 L57,51.5 L67,46 L56.5,57 L51,51.5 Z", 1.0),
    ],
    "netflix": [
        ("M40,32 L48,32 L60,64 L60,32 L68,32 L68,76 L60,76 L48,44 L48,76 L40,76 Z", 1.0),
    ],
    "chatgpt": [
        ("M54,31 C60.5,31 66,35.5 67.5,41.5 C73.2,43.2 77,48.5 77,54.5 C77,61.0 72.5,66.5 66.5,68.0 C64.8,73.5 59.8,77 54,77 C47.5,77 42,72.5 40.5,66.5 C34.8,64.8 31,59.5 31,53.5 C31,47.0 35.5,41.5 41.5,40.0 C43.2,34.5 48.2,31 54,31 Z", 0.3),
        ("M54,43 C60.1,43 65,47.9 65,54 C65,60.1 60.1,65 54,65 C47.9,65 43,60.1 43,54 C43,47.9 47.9,43 54,43 M54,48 C50.7,48 48,50.7 48,54 C48,57.3 50.7,60 54,60 C57.3,60 60,57.3 60,54 C60,50.7 57.3,48 54,48 Z", 1.0),
    ],
    "github": [
        ("M54,31 C66.7,31 77,41.3 77,54 C77,64.2 70.4,72.8 61.3,75.8 C60.1,76.0 59.7,75.3 59.7,74.7 L59.7,68.8 C59.7,66.8 59.0,65.5 58.2,64.8 C63.2,64.2 68.5,62.3 68.5,53.6 C68.5,51.1 67.6,49.1 66.2,47.5 C66.4,46.9 67.2,44.6 66.0,41.5 C66.0,41.5 64.1,40.9 59.8,43.8 C58.0,43.3 56.0,43.0 54.0,43.0 C52.0,43.0 50.0,43.3 48.2,43.8 C43.9,40.9 42.0,41.5 42.0,41.5 C40.8,44.6 41.6,46.9 41.8,47.5 C40.4,49.1 39.5,51.1 39.5,53.6 C39.5,62.3 44.8,64.2 49.8,64.8 C49.1,65.4 48.5,66.5 48.3,68.0 C46.9,68.6 43.4,69.7 41.2,66.0 C41.2,66.0 39.9,63.7 37.5,63.5 C37.5,63.5 35.1,63.5 37.3,65.0 C37.3,65.0 38.9,65.8 40.0,68.6 C40.0,68.6 41.4,72.8 48.2,71.4 L48.2,74.7 C48.2,75.3 47.8,76.0 46.7,75.8 C37.6,72.8 31,64.2 31,54 C31,41.3 41.3,31 54,31 Z", 0.95),
    ],
    "brave": [
        ("M54,31 L71,38 L74,51 L67,67 L54,76 L41,67 L34,51 L37,38 Z", 0.9),
        ("M46,48 L54,53 L62,48 L58,61 L54,64 L50,61 Z", 0.25),
    ],
    "drive": [
        ("M47,34 L61,34 L76,60 L69,72 L54,46 Z", 1.0),
        ("M32,60 L47,34 L54,46 L39,72 Z", 0.75),
        ("M39,72 L69,72 L76,60 L46,60 Z", 0.55),
    ],
    "amazon": [
        ("M34,58 C46,66.5 62,66.5 74,58 L71.5,54.8 C61,61.8 47,61.8 36.5,54.8 Z", 1.0),
        ("M67,55 L75.5,56.5 L72.5,64.5 Z", 1.0),
        ("M45,38 L63,38 L63,44 L51,44 L51,52 L45,52 Z", 0.75),
    ],
    "uber": [
        ("M36,36 L44,36 L44,58 C44,63.5 48.5,68 54,68 C59.5,68 64,63.5 64,58 L64,36 L72,36 L72,58 C72,67.9 63.9,76 54,76 C44.1,76 36,67.9 36,58 Z", 1.0),
    ],
}


def write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def make_manifest(overlay_pkg: str, target_pkg: str, label: str, min_sdk: int, target_sdk: int) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{overlay_pkg}"
    android:versionCode="100"
    android:versionName="1.0.0">

    <uses-sdk android:minSdkVersion="{min_sdk}" android:targetSdkVersion="{target_sdk}" />

    <overlay
        android:targetPackage="{target_pkg}"
        android:isStatic="false"
        android:priority="100"
        android:resourcesMap="@xml/overlays" />

    <application
        android:hasCode="false"
        android:label="{label}" />
</manifest>
"""


def make_overlays_xml(icon_targets: list[str]) -> str:
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<overlay>"]
    for target in icon_targets:
        if target.endswith("_foreground"):
            val = "@drawable/overlay_ic_foreground"
        elif target.endswith("_background"):
            val = "@drawable/overlay_ic_background"
        else:
            val = "@drawable/overlay_ic_launcher"
        lines.append(f'    <item target="{target}" value="{val}" />')
    lines.append("</overlay>")
    lines.append("")
    return "\n".join(lines)


def make_adaptive_icon_xml(use_custom_png: bool) -> str:
    fg = "@drawable/overlay_custom_icon" if use_custom_png else "@drawable/overlay_ic_foreground"
    return f"""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/overlay_ic_background" />
    <foreground android:drawable="{fg}" />
    <monochrome android:drawable="@drawable/overlay_ic_monochrome" />
</adaptive-icon>
"""


def make_background_vector(style_cfg: dict) -> str:
    bg_top = style_cfg["bgTop"]
    bg_bottom = style_cfg["bgBottom"]
    rim = style_cfg["rimColor"]
    is_ios = style_cfg["shape"] == "ios_glass"
    gloss = (
        f'    <path android:pathData="M0,0 L108,0 L108,52 C80,62 28,62 0,52 Z" '
        f'android:fillColor="#FFFFFF" android:fillAlpha="0.06" />\n'
        f'    <path android:pathData="M18,18 L90,18 L90,90 L18,90 Z" '
        f'android:strokeColor="{rim}" android:strokeWidth="1.5" android:strokeAlpha="0.45" />'
        if is_ios
        else f'    <path android:pathData="M0,0 L108,0 L108,54 L0,54 Z" '
        f'android:fillColor="{bg_top}" android:fillAlpha="0.45" />'
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:pathData="M0,0 L108,0 L108,108 L0,108 Z" android:fillColor="{bg_bottom}" />
{gloss}
</vector>
"""


def make_foreground_vector(app_id: str, accent: str, is_ios: bool, monochrome: bool = False) -> str:
    paths = GLYPH_PATHS.get(app_id, GLYPH_PATHS["settings"])
    color = "#FFFFFF" if monochrome else accent
    path_tags: list[str] = []
    if is_ios and not monochrome:
        # Subtle iOS 27 dark ambient glow behind glyph
        path_tags.append(
            f'    <path android:pathData="M54,24 C70.6,24 84,37.4 84,54 C84,70.6 70.6,84 54,84 '
            f'C37.4,84 24,70.6 24,54 C24,37.4 37.4,24 54,24 Z" '
            f'android:fillColor="{color}" android:fillAlpha="0.14" />'
        )
    for d, alpha in paths:
        a = alpha if not monochrome else max(0.4, alpha)
        path_tags.append(
            f'    <path android:pathData="{d}" android:fillColor="{color}" android:fillAlpha="{a:.2f}" />'
        )
    joined = "\n".join(path_tags)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
{joined}
</vector>
"""


def make_preview_svg(app_id: str, style_cfg: dict, accent: str) -> str:
    is_ios = style_cfg["shape"] == "ios_glass"
    bg_top = style_cfg["bgTop"]
    bg_bottom = style_cfg["bgBottom"]
    rim = style_cfg["rimColor"]
    rx = "24" if is_ios else "30"
    paths = GLYPH_PATHS.get(app_id, GLYPH_PATHS["settings"])
    glyph_svg = []
    if is_ios:
        glyph_svg.append(f'  <circle cx="54" cy="54" r="30" fill="{accent}" fill-opacity="0.14"/>')
    for d, alpha in paths:
        glyph_svg.append(f'  <path d="{d}" fill="{accent}" fill-opacity="{alpha:.2f}"/>')
    glass_overlay = (
        '  <path d="M8,32 C8,15 15,8 32,8 L76,8 C93,8 100,15 100,32 L100,48 C72,58 36,58 8,48 Z" '
        'fill="#FFFFFF" fill-opacity="0.06"/>'
        if is_ios
        else ""
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108" width="108" height="108">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{bg_top}"/>
      <stop offset="100%" stop-color="{bg_bottom}"/>
    </linearGradient>
  </defs>
  <rect x="6" y="6" width="96" height="96" rx="{rx}" fill="url(#bg)" stroke="{rim}" stroke-width="1.8"/>
{glass_overlay}
{chr(10).join(glyph_svg)}
</svg>
"""


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    prefix = cfg["overlayPrefix"]
    min_sdk = cfg["minSdk"]
    target_sdk = cfg["targetSdk"]
    styles = cfg["styles"]
    apps = cfg["apps"]

    total = 0
    for style_id, style_cfg in styles.items():
        is_ios = style_cfg["shape"] == "ios_glass"
        for app in apps:
            app_id = app["id"]
            target_pkg = app["package"]
            accent = app["iosAccent"] if is_ios else app["oneuiAccent"]
            overlay_pkg = f"{prefix}.{style_id}.{app_id}"
            label = f"{style_cfg['shortName']} - {app['label']}"

            out_dir = OVERLAYS_SRC / style_id / app_id
            res_dir = out_dir / "res"

            custom_png = CUSTOM_ICONS / style_id / f"{app_id}.png"
            use_custom_png = custom_png.exists()

            write_lf(out_dir / "AndroidManifest.xml", make_manifest(overlay_pkg, target_pkg, label, min_sdk, target_sdk))
            write_lf(res_dir / "xml" / "overlays.xml", make_overlays_xml(app["iconTargets"]))
            write_lf(res_dir / "drawable" / "overlay_ic_launcher.xml", make_adaptive_icon_xml(use_custom_png))
            write_lf(res_dir / "drawable" / "overlay_ic_background.xml", make_background_vector(style_cfg))
            write_lf(res_dir / "drawable" / "overlay_ic_foreground.xml", make_foreground_vector(app_id, accent, is_ios, False))
            write_lf(res_dir / "drawable" / "overlay_ic_monochrome.xml", make_foreground_vector(app_id, accent, is_ios, True))

            if use_custom_png:
                dst = res_dir / "drawable-xxxhdpi" / "overlay_custom_icon.png"
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(custom_png, dst)

            preview_path = WEBROOT_PREVIEWS / style_id / f"{app_id}.svg"
            write_lf(preview_path, make_preview_svg(app_id, style_cfg, accent))
            total += 1

    print(f"Generated {total} RRO overlay projects and WebUI preview SVGs in {OVERLAYS_SRC}")


if __name__ == "__main__":
    main()

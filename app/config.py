"""All configuration for VANI. Every value is a plain environment variable."""
import os
import secrets
import sys
from pathlib import Path


def _project_root() -> Path:
    if getattr(sys, "frozen", False):          # running as Vani.exe
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]  # running as source


ROOT = _project_root()

# When PyInstaller bundles the app as a one-file .exe, static assets are
# extracted to a temp folder referenced by sys._MEIPASS. We serve from there
# so the .exe finds its CSS/JS/icons even though no files sit next to it.
_BUNDLE = getattr(sys, "_MEIPASS", str(ROOT))

DATA_DIR = Path(os.environ.get("VANI_DATA_DIR", ROOT / "data"))
STATIC_DIR = Path(_BUNDLE) / "static"
ASSETS_DIR = Path(_BUNDLE) / "assets"

DB_PATH = DATA_DIR / "vani.db"
AVATARS_DIR = DATA_DIR / "avatars"

SECRET_KEY = os.environ.get("VANI_SECRET_KEY", secrets.token_hex(32))

HOST = os.environ.get("VANI_HOST", "127.0.0.1")
PORT = int(os.environ.get("VANI_PORT", "8000"))

MAX_AVATAR_BYTES = 5 * 1024 * 1024
AVATAR_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

SESSION_TTL_DAYS = 60
MAX_WORD_BODY = 400

# Every writing system VANI can display. The CSS file maps these to real fonts.
SCRIPTS = {
    "latin": "Latin / Roman",
    "devanagari": "Devanagari",
    "bengali": "Bengali",
    "gurmukhi": "Gurmukhi",
    "gujarati": "Gujarati",
    "goyi": "Goyi",
    "kannada": "Kannada",
    "telugu": "Telugu",
    "tamil": "Tamil",
    "malayalam": "Malayalam",
    "odia": "Odia",
    "perso-arabic": "Perso-Arabic",
    "roman": "Romanised",
    "tirhuta": "Tirhuta",
    "modi": "Modi",
    "ol-chiki": "Ol Chiki",
    "nag-mundari": "Nag Mundari",
    "kharosthi": "Kharoshthi",
    "khojki": "Khojki",
    "multani": "Multani",
    "grantha": "Grantha",
    "todhri": "Todhri",
    "sorang": "Sorang Sompeng",
    "ol-olik": "Ol Onal",
}

LANGUAGE_REGIONS = {
    "Hindi": ["UP", "Bihar", "MP", "Rajasthan", "Chhattisgarh"],
    "Marathi": ["Maharashtra"],
    "Bhojpuri": ["UP-East", "Bihar", "Jharkhand"],
    "Gujarati": ["Gujarat"],
    "Rajasthani": ["Rajasthan"],
    "Punjabi": ["Punjab"],
    "Tamil": ["Tamil Nadu"],
    "Telugu": ["Andhra", "Telangana"],
    "Kannada": ["Karnataka"],
    "Malayalam": ["Kerala"],
    "Odia": ["Odisha"],
    "Bengali": ["West Bengal", "Tripura"],
    "Assamese": ["Assam"],
    "Gondi": ["MP", "Chhattisgarh", "Maharashtra"],
    "Kui": ["Odisha", "Andhra"],
    "Kharia": ["Jharkhand", "Odisha"],
    "Baiga": ["MP", "Chhattisgarh"],
    "Korwa": ["Chhattisgarh", "Jharkhand"],
    "Vasavi": ["Gujarat"],
    "Bhili": ["MP", "Gujarat", "Rajasthan"],
    "Kangri": ["Himachal"],
    "Garhwali": ["Uttarakhand"],
    "Kumaoni": ["Uttarakhand"],
    "Sambalpuri": ["Odisha"],
    "Ahirani": ["Maharashtra"],
    "Vadari": ["Maharashtra"],
    "Naiki": ["Maharashtra"],
    "Tulu": ["Karnataka", "Kerala"],
    "Kodava": ["Karnataka"],
    "Santhali": ["Jharkhand", "WB", "Odisha"],
    "Kondh": ["Odisha"],
    "Pali": ["Rajasthan"],
    "Bhadrawahi": ["Jammu & Kashmir"],
}

VERIFIED_KINDS = ("elder", "institution", "researcher")
MODERATOR_KINDS = ("moderator", "institution")
SUPPORTER_LEVELS = ("friend", "sustainer", "patron")
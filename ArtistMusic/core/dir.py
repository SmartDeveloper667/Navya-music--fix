# ==========================================================
# Copyright (c) 2026 ArtistBots
# All Rights Reserved.
#
# Project      : SMART X MUSIC Telegram Music Bot
# Maintained By : SMART BOY (@SMART_OPll)
# Brand         : SMART X MUSIC
# Type         : API Based Telegram Music Bot
#
# Bot          : @navya_x_musicbot
# Channel      : https://t.me/GIRLS_BOYS_DP_STYLISH
# GitHub        : https://github.com/SmartDeveloper667/Navya-music--fix
#
# Unauthorized copying, modification, or redistribution
# of this source code without permission is prohibited.
# ==========================================================
from pathlib import Path

from ArtistMusic import logger


def ensure_dirs():
    """
    Create necessary directories if they don't exist.

    Creates:
    - cache/: For temporary cache files
    - downloads/: For downloaded media files
    """
    # List of required directories
    for dir in ["cache", "downloads"]:
        # Create directory (and parents if needed)
        Path(dir).mkdir(parents=True, exist_ok=True)
    logger.info("📁 Cache directories updated.")

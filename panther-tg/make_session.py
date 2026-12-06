# -*- coding: utf-8 -*-
"""
Session string generator.
Phone number se ek baar login karke StringSession banata hai.

Termux ya PC par chalao:
    pip install telethon
    python make_session.py

Jo string print ho, usko app ke login box me paste kar do.
"""

from telethon.sync import TelegramClient
from telethon.sessions import StringSession

import config

api_id = config.API_ID or int(input("API ID: ").strip())
api_hash = config.API_HASH or input("API HASH: ").strip()

with TelegramClient(StringSession(), api_id, api_hash) as client:
    print()
    print("=" * 60)
    print("YEH AAPKA SESSION STRING HAI (kisi ko mat do):")
    print()
    print(client.session.save())
    print("=" * 60)

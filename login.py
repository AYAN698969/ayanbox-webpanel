#!/usr/bin/env python3
# One-time login: prints the TG_SESSION string to put in the server env.
import os
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
api_id = int(input("API_ID: "))
api_hash = input("API_HASH: ").strip()
with TelegramClient(StringSession(), api_id, api_hash) as c:
    print("\nTG_SESSION=" + c.session.save())

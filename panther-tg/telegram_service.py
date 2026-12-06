# -*- coding: utf-8 -*-
"""
Telethon client ko ek alag background thread + asyncio loop me chalata hai,
aur result Kivy ke main thread par callback ke through wapas bhejta hai.
"""

import asyncio
import threading

from kivy.clock import Clock
from telethon import TelegramClient, events, functions
from telethon.sessions import StringSession
from telethon.tl.types import User, Chat, Channel, InputPhoneContact

import config


class TelegramService:
    def __init__(self, media_dir=None):
        self.client = None
        self.me = None
        self.media_dir = media_dir or "."

        self.loop = None
        self._thread = None
        self._ready = threading.Event()
        self.on_new_message = None   # UI isko set karta hai

    # ---------- thread / loop management ----------

    def start(self, timeout=10):
        if self._thread and self._thread.is_alive():
            return True
        self._ready.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        return self._ready.wait(timeout)

    def _run_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self._ready.set()
        self.loop.run_forever()

    def submit(self, coro, on_done=None, on_error=None):
        """Coroutine ko background loop me chalao, callback main thread par."""
        if self.loop is None:
            if on_error:
                on_error(RuntimeError("Service start nahi hua"))
            return None

        future = asyncio.run_coroutine_threadsafe(coro, self.loop)

        def _finished(fut):
            try:
                result = fut.result()
            except Exception as exc:          # noqa: BLE001
                if on_error:
                    Clock.schedule_once(lambda dt, e=exc: on_error(e), 0)
                return
            if on_done:
                Clock.schedule_once(lambda dt, r=result: on_done(r), 0)

        future.add_done_callback(_finished)
        return future

    def stop(self):
        if self.loop and self.loop.is_running():
            if self.client:
                asyncio.run_coroutine_threadsafe(
                    self.client.disconnect(), self.loop
                )
            self.loop.call_soon_threadsafe(self.loop.stop)

    async def logout_client(self):
        """Sirf current client disconnect karo, loop chalu rehta hai (switch ke liye)."""
        if self.client:
            try:
                await self.client.disconnect()
            except Exception:                 # noqa: BLE001
                pass
            self.client = None
            self.me = None

    # ---------- telegram operations ----------

    async def login(self, session_string, api_id=None, api_hash=None):
        session_string = (session_string or "").strip()
        if not session_string:
            raise ValueError("Session string khali hai")

        api_id = int(api_id or config.API_ID or 0)
        api_hash = (api_hash or config.API_HASH or "").strip()
        if not api_id or not api_hash:
            raise ValueError("API ID aur API HASH dono chahiye")

        self.client = TelegramClient(
            StringSession(session_string),
            api_id,
            api_hash,
            device_model=config.APP_NAME,
            system_version="Android",
            app_version=config.APP_VERSION,
        )
        await self.client.connect()

        if not await self.client.is_user_authorized():
            await self.client.disconnect()
            self.client = None
            raise PermissionError("Session invalid ya expire ho gaya hai")

        self.me = await self.client.get_me()
        self.client.add_event_handler(self._handle_new_message, events.NewMessage)
        return self.me

    async def _handle_new_message(self, event):
        if not self.on_new_message:
            return
        try:
            sender = await event.get_sender()
            name = display_name(sender)
        except Exception:                     # noqa: BLE001
            name = "Unknown"

        payload = {
            "chat_id": event.chat_id,
            "id": event.message.id,
            "text": event.message.message or "[media]",
            "out": bool(event.message.out),
            "sender": name,
        }
        cb = self.on_new_message
        Clock.schedule_once(lambda dt: cb(payload), 0)

    async def fetch_dialogs(self, limit=None):
        limit = limit or config.DIALOG_LIMIT
        items = []
        async for dialog in self.client.iter_dialogs(limit=limit):
            last = dialog.message
            preview = ""
            if last is not None:
                preview = last.message or "[media]"
            title = dialog.name or "Unnamed"
            items.append(
                {
                    "id": dialog.id,
                    "title": title,
                    "preview": preview.replace("\n", " ")[:60],
                    "unread": dialog.unread_count,
                    "initial": (title.strip()[:1] or "?").upper(),
                }
            )
        return items

    async def fetch_history(self, chat_id, limit=None):
        limit = limit or config.HISTORY_LIMIT
        messages = []
        async for msg in self.client.iter_messages(chat_id, limit=limit):
            messages.append(self._msg_dict(msg))
        messages.reverse()
        return messages

    def _msg_dict(self, msg):
        is_photo = bool(getattr(msg, "photo", None))
        has_doc = bool(getattr(msg, "document", None))
        kind = "photo" if is_photo else ("file" if has_doc else "text")
        text = msg.message or ""
        if not text:
            text = {"photo": "[photo]", "file": "[file]"}.get(kind, "[media]")
        return {
            "id": msg.id,
            "text": text,
            "out": bool(msg.out),
            "date": msg.date.strftime("%d %b %H:%M") if msg.date else "",
            "kind": kind,
            "has_media": is_photo or has_doc,
        }

    async def send(self, chat_id, text):
        msg = await self.client.send_message(chat_id, text)
        return {
            "id": msg.id,
            "text": msg.message or "",
            "out": True,
            "date": msg.date.strftime("%d %b %H:%M") if msg.date else "",
        }

    async def mark_read(self, chat_id):
        try:
            await self.client.send_read_acknowledge(chat_id)
        except Exception:                     # noqa: BLE001
            pass

    # ---------- profile ----------

    async def get_profile(self, chat_id):
        entity = await self.client.get_entity(chat_id)
        info = {
            "name": display_name(entity),
            "username": getattr(entity, "username", None),
            "phone": getattr(entity, "phone", None),
            "bio": "",
            "type": "user",
            "photo": None,
        }
        if isinstance(entity, User):
            try:
                full = await self.client(functions.users.GetFullUserRequest(entity))
                info["bio"] = getattr(full.full_user, "about", "") or ""
            except Exception:                 # noqa: BLE001
                pass
        elif isinstance(entity, (Chat, Channel)):
            info["type"] = "chat"
            try:
                full = await self.client(
                    functions.channels.GetFullChannelRequest(entity)
                ) if isinstance(entity, Channel) else None
                if full is not None:
                    info["bio"] = getattr(full.full_chat, "about", "") or ""
            except Exception:                 # noqa: BLE001
                pass

        try:
            import os
            path = os.path.join(self.media_dir, "avatar_%s.jpg" % chat_id)
            got = await self.client.download_profile_photo(entity, file=path)
            info["photo"] = got
        except Exception:                     # noqa: BLE001
            info["photo"] = None
        return info

    # ---------- contacts ----------

    async def add_contact(self, phone, first_name, last_name=""):
        phone = (phone or "").strip()
        first_name = (first_name or "").strip() or "Contact"
        if not phone:
            raise ValueError("Phone number chahiye")
        result = await self.client(
            functions.contacts.ImportContactsRequest(
                contacts=[
                    InputPhoneContact(
                        client_id=0,
                        phone=phone,
                        first_name=first_name,
                        last_name=last_name or "",
                    )
                ]
            )
        )
        if not result.users:
            raise ValueError("Is number par koi Telegram account nahi mila")
        user = result.users[0]
        return {"name": display_name(user), "id": user.id}

    # ---------- media ----------

    async def send_file(self, chat_id, path, caption=""):
        msg = await self.client.send_file(chat_id, path, caption=caption or "")
        return self._msg_dict(msg)

    async def download_message_media(self, chat_id, message_id):
        import os
        msg = await self.client.get_messages(chat_id, ids=message_id)
        if msg is None:
            raise ValueError("Message nahi mila")
        path = await self.client.download_media(
            msg, file=os.path.join(self.media_dir, "media_%s_%s" % (chat_id, message_id))
        )
        return path


def display_name(entity):
    if entity is None:
        return "Unknown"
    if isinstance(entity, User):
        parts = [entity.first_name or "", entity.last_name or ""]
        name = " ".join(p for p in parts if p).strip()
        return name or (entity.username or "User")
    if isinstance(entity, (Chat, Channel)):
        return entity.title or "Chat"
    return "Unknown"

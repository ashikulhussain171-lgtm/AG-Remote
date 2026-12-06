# -*- coding: utf-8 -*-
"""
Panther TG — session string se login karne wala chhota Telegram client.
"""

import json
import os

from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout          # noqa: F401  (KV me use hota hai)
from kivymd.uix.button import MDIconButton, MDRaisedButton  # noqa: F401
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, TwoLineListItem   # noqa: F401
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager  # noqa: F401
from kivymd.uix.textfield import MDTextField          # noqa: F401
from kivymd.uix.toolbar import MDTopAppBar            # noqa: F401

import config
from telegram_service import TelegramService

KV = """
MDScreenManager:
    LoginScreen:
    ChatsScreen:
    ChatScreen:

<LoginScreen>:
    name: "login"
    MDBoxLayout:
        orientation: "vertical"
        MDTopAppBar:
            title: "Panther TG"
            elevation: 2
        ScrollView:
            MDBoxLayout:
                orientation: "vertical"
                adaptive_height: True
                padding: dp(18)
                spacing: dp(12)
                MDLabel:
                    text: "Session string se login"
                    font_style: "H5"
                    adaptive_height: True
                MDLabel:
                    text: "my.telegram.org wale API ID / HASH, phir apna Telethon StringSession."
                    theme_text_color: "Secondary"
                    adaptive_height: True
                MDTextField:
                    id: api_id_field
                    hint_text: "API ID"
                    mode: "rectangle"
                    input_filter: "int"
                MDTextField:
                    id: api_hash_field
                    hint_text: "API HASH"
                    mode: "rectangle"
                MDTextField:
                    id: session_field
                    hint_text: "Session string — 1BVtsOK8Bu..."
                    mode: "rectangle"
                    multiline: True
                    size_hint_y: None
                    height: dp(120)
                MDRaisedButton:
                    text: "LOGIN"
                    pos_hint: {"center_x": 0.5}
                    on_release: app.do_login(session_field.text, api_id_field.text, api_hash_field.text)
                MDLabel:
                    id: status
                    text: ""
                    theme_text_color: "Error"
                    adaptive_height: True

<ChatsScreen>:
    name: "chats"
    MDBoxLayout:
        orientation: "vertical"
        MDTopAppBar:
            id: chats_bar
            title: "Chats"
            elevation: 2
            right_action_items: [["refresh", lambda x: app.load_dialogs()], ["logout", lambda x: app.do_logout()]]
        ScrollView:
            MDList:
                id: dialog_list

<ChatScreen>:
    name: "chat"
    MDBoxLayout:
        orientation: "vertical"
        MDTopAppBar:
            id: chat_bar
            title: "Chat"
            elevation: 2
            left_action_items: [["arrow-left", lambda x: app.back_to_chats()]]
        ScrollView:
            id: msg_scroll
            MDBoxLayout:
                id: msg_box
                orientation: "vertical"
                adaptive_height: True
                padding: dp(10)
                spacing: dp(8)
        MDBoxLayout:
            size_hint_y: None
            height: dp(64)
            padding: dp(8)
            spacing: dp(8)
            MDTextField:
                id: input_field
                hint_text: "Message..."
                mode: "rectangle"
            MDIconButton:
                icon: "send"
                on_release: app.do_send()
"""


class LoginScreen(MDScreen):
    pass


class ChatsScreen(MDScreen):
    pass


class ChatScreen(MDScreen):
    pass


class Bubble(MDCard):
    """Ek message bubble."""

    def __init__(self, text, outgoing, when="", **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(10),
            size_hint_x=0.78,
            adaptive_height=True,
            radius=[dp(14)],
            elevation=1,
            md_bg_color=(0.16, 0.45, 0.72, 1) if outgoing else (0.22, 0.22, 0.24, 1),
            pos_hint={"right": 1} if outgoing else {"x": 0},
            **kwargs,
        )
        self.add_widget(
            MDLabel(text=text, adaptive_height=True, theme_text_color="Custom",
                    text_color=(1, 1, 1, 1))
        )
        if when:
            self.add_widget(
                MDLabel(text=when, font_style="Caption", adaptive_height=True,
                        halign="right", theme_text_color="Custom",
                        text_color=(0.8, 0.8, 0.8, 1))
            )


class PantherTGApp(MDApp):
    def build(self):
        self.title = config.APP_NAME
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Amber"
        self.service = TelegramService()
        self.current_chat = None
        self.current_title = ""
        return Builder.load_string(KV)

    # ---------- storage ----------

    @property
    def session_file(self):
        return os.path.join(self.user_data_dir, "session.json")

    def load_saved(self):
        try:
            with open(self.session_file, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:                     # noqa: BLE001
            data = {}
        return {
            "session": data.get("session", ""),
            "api_id": str(data.get("api_id") or config.API_ID or ""),
            "api_hash": data.get("api_hash") or config.API_HASH or "",
        }

    def save_session(self, session_string, api_id, api_hash):
        try:
            with open(self.session_file, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "session": session_string,
                        "api_id": api_id,
                        "api_hash": api_hash,
                    },
                    fh,
                )
        except Exception:                     # noqa: BLE001
            pass

    def clear_session(self):
        try:
            os.remove(self.session_file)
        except Exception:                     # noqa: BLE001
            pass

    def on_start(self):
        saved = self.load_saved()
        login = self.root.get_screen("login")
        login.ids.api_id_field.text = saved["api_id"]
        login.ids.api_hash_field.text = saved["api_hash"]
        if saved["session"]:
            login.ids.session_field.text = saved["session"]
            self.set_status("Saved session mil gaya — LOGIN dabao.", error=False)

    def on_stop(self):
        self.service.stop()

    # ---------- login ----------

    def set_status(self, text, error=True):
        status = self.root.get_screen("login").ids.status
        status.theme_text_color = "Error" if error else "Secondary"
        status.text = text

    def do_login(self, session_string, api_id="", api_hash=""):
        session_string = (session_string or "").strip()
        api_id = (api_id or "").strip()
        api_hash = (api_hash or "").strip()

        if not api_id or not api_hash:
            self.set_status("API ID aur API HASH bharo.")
            return
        if not session_string:
            self.set_status("Pehle session string paste karo.")
            return

        self.set_status("Connect ho raha hai...", error=False)
        if not self.service.start():
            self.set_status("Background service start nahi hua.")
            return
        self.service.on_new_message = self.on_new_message
        self.service.submit(
            self.service.login(session_string, api_id, api_hash),
            on_done=lambda me: self._login_ok(me, session_string, api_id, api_hash),
            on_error=lambda exc: self.set_status("Login fail: %s" % exc),
        )

    def _login_ok(self, me, session_string, api_id, api_hash):
        self.save_session(session_string, api_id, api_hash)
        name = getattr(me, "first_name", None) or getattr(me, "username", "User")
        self.root.get_screen("chats").ids.chats_bar.title = "Chats — %s" % name
        self.root.current = "chats"
        self.load_dialogs()

    def do_logout(self):
        self.clear_session()
        self.service.stop()
        self.service = TelegramService()
        self.current_chat = None
        login = self.root.get_screen("login")
        login.ids.session_field.text = ""
        self.set_status("Logout ho gaya. Naya session string daalo.", error=False)
        self.root.current = "login"

    # ---------- chats ----------

    def load_dialogs(self):
        container = self.root.get_screen("chats").ids.dialog_list
        container.clear_widgets()
        container.add_widget(TwoLineListItem(text="Loading...", secondary_text=""))
        self.service.submit(
            self.service.fetch_dialogs(),
            on_done=self._show_dialogs,
            on_error=lambda exc: self._show_dialogs_error(exc),
        )

    def _show_dialogs(self, dialogs):
        container = self.root.get_screen("chats").ids.dialog_list
        container.clear_widgets()
        for item in dialogs:
            title = item["title"]
            if item["unread"]:
                title = "%s  (%d)" % (title, item["unread"])
            row = TwoLineListItem(
                text=title,
                secondary_text=item["preview"] or " ",
            )
            row.bind(
                on_release=lambda _w, cid=item["id"], name=item["title"]:
                self.open_chat(cid, name)
            )
            container.add_widget(row)

    def _show_dialogs_error(self, exc):
        container = self.root.get_screen("chats").ids.dialog_list
        container.clear_widgets()
        container.add_widget(
            TwoLineListItem(text="Chats load nahi hue", secondary_text=str(exc))
        )

    # ---------- single chat ----------

    def open_chat(self, chat_id, title):
        self.current_chat = chat_id
        self.current_title = title
        screen = self.root.get_screen("chat")
        screen.ids.chat_bar.title = title
        screen.ids.msg_box.clear_widgets()
        self.root.current = "chat"
        self.service.submit(
            self.service.fetch_history(chat_id),
            on_done=self._show_history,
            on_error=lambda exc: self._append_bubble(
                {"text": "History load nahi hui: %s" % exc, "out": False, "date": ""}
            ),
        )
        self.service.submit(self.service.mark_read(chat_id))

    def _show_history(self, messages):
        box = self.root.get_screen("chat").ids.msg_box
        box.clear_widgets()
        for msg in messages:
            box.add_widget(Bubble(msg["text"], msg["out"], msg.get("date", "")))
        Clock.schedule_once(lambda dt: self._scroll_bottom(), 0.1)

    def _append_bubble(self, msg):
        box = self.root.get_screen("chat").ids.msg_box
        box.add_widget(Bubble(msg["text"], msg["out"], msg.get("date", "")))
        Clock.schedule_once(lambda dt: self._scroll_bottom(), 0.1)

    def _scroll_bottom(self):
        self.root.get_screen("chat").ids.msg_scroll.scroll_y = 0

    def do_send(self):
        screen = self.root.get_screen("chat")
        field = screen.ids.input_field
        text = (field.text or "").strip()
        if not text or self.current_chat is None:
            return
        field.text = ""
        self.service.submit(
            self.service.send(self.current_chat, text),
            on_done=self._append_bubble,
            on_error=lambda exc: self._append_bubble(
                {"text": "Send fail: %s" % exc, "out": False, "date": ""}
            ),
        )

    def on_new_message(self, payload):
        """Live incoming message."""
        if payload["out"]:
            return
        if self.current_chat is not None and payload["chat_id"] == self.current_chat:
            self._append_bubble(
                {"text": payload["text"], "out": False, "date": ""}
            )
        elif self.root.current == "chats":
            self.load_dialogs()

    def back_to_chats(self):
        self.current_chat = None
        self.root.current = "chats"
        self.load_dialogs()


if __name__ == "__main__":
    PantherTGApp().run()

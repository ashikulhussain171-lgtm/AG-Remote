# -*- coding: utf-8 -*-
"""
Panther TG — session string se login karne wala Telegram client.
Multi-account: kai accounts add karo, switcher se ek-ek chalao.
"""

import json
import os

from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout          # noqa: F401
from kivymd.uix.button import MDIconButton, MDRaisedButton  # noqa: F401
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.list import (                          # noqa: F401
    IconRightWidget,
    MDList,
    OneLineAvatarIconListItem,
    TwoLineListItem,
)
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager   # noqa: F401
from kivymd.uix.textfield import MDTextField           # noqa: F401
from kivymd.uix.toolbar import MDTopAppBar             # noqa: F401

import config
from telegram_service import TelegramService

KV = """
MDScreenManager:
    AccountsScreen:
    AddAccountScreen:
    ChatsScreen:
    ChatScreen:

<AccountsScreen>:
    name: "accounts"
    MDBoxLayout:
        orientation: "vertical"
        MDTopAppBar:
            title: "Panther TG — Accounts"
            elevation: 2
            right_action_items: [["plus", lambda x: app.go_add_account()]]
        ScrollView:
            MDList:
                id: account_list
        MDLabel:
            id: acc_status
            text: ""
            theme_text_color: "Secondary"
            adaptive_height: True
            padding: dp(14), dp(6)

<AddAccountScreen>:
    name: "add"
    MDBoxLayout:
        orientation: "vertical"
        MDTopAppBar:
            title: "Account add karo"
            elevation: 2
            left_action_items: [["arrow-left", lambda x: app.back_to_accounts()]]
        ScrollView:
            MDBoxLayout:
                orientation: "vertical"
                adaptive_height: True
                padding: dp(18)
                spacing: dp(12)
                MDLabel:
                    text: "API ID / HASH (my.telegram.org), label aur session string."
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
                    id: label_field
                    hint_text: "Label (optional, e.g. Account 1)"
                    mode: "rectangle"
                MDTextField:
                    id: session_field
                    hint_text: "Session string — 1BVtsOK8Bu..."
                    mode: "rectangle"
                    multiline: True
                    size_hint_y: None
                    height: dp(120)
                MDRaisedButton:
                    text: "ADD & LOGIN"
                    pos_hint: {"center_x": 0.5}
                    on_release: app.do_add_account(api_id_field.text, api_hash_field.text, label_field.text, session_field.text)
                MDLabel:
                    id: add_status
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
            left_action_items: [["account-switch", lambda x: app.back_to_accounts()]]
            right_action_items: [["refresh", lambda x: app.load_dialogs()]]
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
            left_action_items: [["arrow-left", lambda x: app.open_chats()]]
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


class AccountsScreen(MDScreen):
    pass


class AddAccountScreen(MDScreen):
    pass


class ChatsScreen(MDScreen):
    pass


class ChatScreen(MDScreen):
    pass


class Bubble(MDCard):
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


class AccountRow(OneLineAvatarIconListItem):
    """Ek account, right me delete icon."""

    def __init__(self, label, on_tap, on_delete, active=False, **kwargs):
        super().__init__(text=("● " + label) if active else label, **kwargs)
        self.bind(on_release=lambda _w: on_tap())
        icon = IconRightWidget(icon="delete")
        icon.bind(on_release=lambda _w: on_delete())
        self.add_widget(icon)


class PantherTGApp(MDApp):
    def build(self):
        self.title = config.APP_NAME
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Amber"
        self.service = TelegramService()
        self.accounts = []          # [{label, session, api_id, api_hash}]
        self.active_index = None
        self.current_chat = None
        return Builder.load_string(KV)

    # ---------- storage ----------

    @property
    def store_file(self):
        return os.path.join(self.user_data_dir, "accounts.json")

    def load_accounts(self):
        try:
            with open(self.store_file, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.accounts = data.get("accounts", [])
        except Exception:                     # noqa: BLE001
            self.accounts = []

    def save_accounts(self):
        try:
            with open(self.store_file, "w", encoding="utf-8") as fh:
                json.dump({"accounts": self.accounts}, fh)
        except Exception:                     # noqa: BLE001
            pass

    def on_start(self):
        self.load_accounts()
        if self.service.start():
            self.service.on_new_message = self.on_new_message
        self.refresh_account_list()
        if not self.accounts:
            self.root.current = "add"

    def on_stop(self):
        self.service.stop()

    # ---------- accounts screen ----------

    def set_acc_status(self, text):
        self.root.get_screen("accounts").ids.acc_status.text = text

    def refresh_account_list(self):
        container = self.root.get_screen("accounts").ids.account_list
        container.clear_widgets()
        if not self.accounts:
            self.set_acc_status("Koi account nahi. + se add karo.")
            return
        for i, acc in enumerate(self.accounts):
            container.add_widget(
                AccountRow(
                    label=acc.get("label") or ("Account %d" % (i + 1)),
                    active=(i == self.active_index),
                    on_tap=lambda idx=i: self.switch_to(idx),
                    on_delete=lambda idx=i: self.delete_account(idx),
                )
            )

    def go_add_account(self):
        add = self.root.get_screen("add")
        # API creds last account se prefill (aksar same hote hain)
        if self.accounts:
            last = self.accounts[-1]
            add.ids.api_id_field.text = str(last.get("api_id", "") or "")
            add.ids.api_hash_field.text = last.get("api_hash", "") or ""
        add.ids.label_field.text = ""
        add.ids.session_field.text = ""
        add.ids.add_status.text = ""
        self.root.current = "add"

    def back_to_accounts(self):
        self.root.current = "accounts"
        self.refresh_account_list()

    def delete_account(self, index):
        if 0 <= index < len(self.accounts):
            removed_active = index == self.active_index
            self.accounts.pop(index)
            if removed_active:
                self.active_index = None
                self.service.submit(self.service.logout_client())
            elif self.active_index is not None and index < self.active_index:
                self.active_index -= 1
            self.save_accounts()
            self.refresh_account_list()

    # ---------- add account ----------

    def do_add_account(self, api_id, api_hash, label, session):
        api_id = (api_id or "").strip()
        api_hash = (api_hash or "").strip()
        label = (label or "").strip()
        session = (session or "").strip()

        add = self.root.get_screen("add")
        if not api_id or not api_hash:
            add.ids.add_status.text = "API ID aur HASH bharo."
            return
        if not session:
            add.ids.add_status.text = "Session string paste karo."
            return

        add.ids.add_status.theme_text_color = "Secondary"
        add.ids.add_status.text = "Connect ho raha hai..."

        acc = {
            "label": label or ("Account %d" % (len(self.accounts) + 1)),
            "session": session,
            "api_id": api_id,
            "api_hash": api_hash,
        }
        self.service.submit(
            self.service.login(session, api_id, api_hash),
            on_done=lambda me: self._add_ok(acc, me),
            on_error=lambda exc: self._add_err(exc),
        )

    def _add_ok(self, acc, me):
        name = getattr(me, "first_name", None) or getattr(me, "username", "")
        if name and (not acc["label"] or acc["label"].startswith("Account ")):
            acc["label"] = name
        self.accounts.append(acc)
        self.active_index = len(self.accounts) - 1
        self.save_accounts()
        self._enter_active(name)

    def _add_err(self, exc):
        add = self.root.get_screen("add")
        add.ids.add_status.theme_text_color = "Error"
        add.ids.add_status.text = "Login fail: %s" % exc

    # ---------- switch ----------

    def switch_to(self, index):
        if not (0 <= index < len(self.accounts)):
            return
        if index == self.active_index and self.service.client:
            self.open_chats()
            return
        acc = self.accounts[index]
        self.set_acc_status("Switching to %s..." % acc.get("label", ""))

        def _after_logout(_=None):
            self.service.submit(
                self.service.login(acc["session"], acc["api_id"], acc["api_hash"]),
                on_done=lambda me: self._switch_ok(index, me),
                on_error=lambda exc: self.set_acc_status("Switch fail: %s" % exc),
            )

        self.service.submit(self.service.logout_client(), on_done=_after_logout,
                            on_error=_after_logout)

    def _switch_ok(self, index, me):
        self.active_index = index
        self.save_accounts()
        name = getattr(me, "first_name", None) or getattr(me, "username", "")
        self.refresh_account_list()
        self._enter_active(name)

    def _enter_active(self, name):
        self.root.get_screen("chats").ids.chats_bar.title = "Chats — %s" % (name or "")
        self.current_chat = None
        self.root.current = "chats"
        self.load_dialogs()

    # ---------- chats ----------

    def open_chats(self):
        self.current_chat = None
        self.root.current = "chats"

    def load_dialogs(self):
        container = self.root.get_screen("chats").ids.dialog_list
        container.clear_widgets()
        container.add_widget(TwoLineListItem(text="Loading...", secondary_text=""))
        self.service.submit(
            self.service.fetch_dialogs(),
            on_done=self._show_dialogs,
            on_error=self._show_dialogs_error,
        )

    def _show_dialogs(self, dialogs):
        container = self.root.get_screen("chats").ids.dialog_list
        container.clear_widgets()
        for item in dialogs:
            title = item["title"]
            if item["unread"]:
                title = "%s  (%d)" % (title, item["unread"])
            row = TwoLineListItem(text=title, secondary_text=item["preview"] or " ")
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
        if payload["out"]:
            return
        if self.current_chat is not None and payload["chat_id"] == self.current_chat:
            self._append_bubble({"text": payload["text"], "out": False, "date": ""})
        elif self.root.current == "chats":
            self.load_dialogs()


if __name__ == "__main__":
    PantherTGApp().run()

# Panther TG

Android Telegram client jo **session string (Telethon StringSession)** se login karta hai.
App ke andar OTP nahi chahiye — ek baar string bana lo, bas.

## Kya kaam karta hai
- **Multi-account**: kai accounts session string se add karo, switcher se ek-ek chalao
- Har account API ID / HASH + session string se add hota hai (phone me save)
- Chat list (naam + last message + unread count)
- Chat kholo, purane messages padho, naya message bhejo
- Incoming message live screen par aa jata hai
- Account delete (swipe nahi, list me delete icon)

## Account switch
Accounts screen par sab accounts dikhte hain, active account par `●`.
Kisi par tap = us account par switch (ek time par ek active rehta hai).
Upar-right `+` se naya account add karo.

## Features (real Telegram jaisa)
- **Profile dekho**: chat me upar-right account icon se naam, @username, phone number, bio aur profile photo.
- **Contact add**: chats screen par account-plus icon → number (+country code) aur naam se contact add.
- **Photo / file bhejo**: chat me paperclip icon → file picker se photo/file.
- **Media dekho**: aaye hue photo/file par *Open* dabao — photo turant screen par dikhegi, file phone me save.
- Chat list me avatars.

> Note: naye Android (11+) par file picker kabhi-kabhi aisa path deta hai jise seedhe bhejna fail ho sakta hai — agar photo-send na chale to batana, native picker ka dusra tarika laga denge. Media *dekhna* (download + view) har jagah chalta hai.

## Step 1 — Session string banao
Termux ya PC par:

```bash
pip install telethon
python make_session.py
```

API ID / API HASH (my.telegram.org se), phir number + OTP (aur 2FA password) daalo.
Jo lambi string print hoti hai (`1BVtsOK8Bu...`), usko copy kar lo.

> Yeh string aapke poore account ka access hai — kisi ko mat bhejo, repo me commit mat karo.

## Step 2 — APK
Is repo ke `panther-tg` branch par push hone se GitHub Actions khud APK banata hai:
**Actions → Build Panther TG APK → Artifacts → panther-tg-apk**

Pehla build ~25-40 minute (SDK/NDK download). Baad ke builds cache se tez.

Local build (Linux):
```bash
pip install buildozer Cython==0.29.36
buildozer -v android debug      # APK: bin/panthertg-1.0-debug.apk
```

## Step 3 — Install aur login
APK install karo → API ID, API HASH, session string daalo → **LOGIN**.
Dobara kholne par sab prefilled rahega.

## Credentials kahan rakhe
`config.py` jaan-boojh kar khali hai, kyunki yeh repo public hai. Do options:
1. App ke login screen me ek baar type karo (default, sabse safe)
2. Repo me **Settings → Secrets and variables → Actions** me `TG_API_ID` aur `TG_API_HASH`
   add karo — build ke waqt workflow khud `config.py` bhar dega, phir app me type karna nahi padega

## Files
| File | Kaam |
|---|---|
| `main.py` | UI (KivyMD): login, chat list, chat screen |
| `telegram_service.py` | Telethon client, background thread + asyncio loop |
| `config.py` | API credentials (khali) aur limits |
| `make_session.py` | Session string generator |
| `buildozer.spec` | APK build config |

## Note
- `cryptg` include nahi kiya (compile karna padta hai), Telethon pure-python `pyaes` use karega — thoda slow lekin stable.
- Sirf text messages. Media `[media]` dikhega.
- Apne hi account par use karo — ek account par bahut parallel session / spam se account limit ho sakta hai.

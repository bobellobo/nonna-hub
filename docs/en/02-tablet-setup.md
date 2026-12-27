# 2. Tablet setup

*[Version française](../fr/02-configuration-tablette.md)*

Goal: the tablet always shows NonnaHub full screen, starts by itself, and cannot be "broken" by an accidental tap.

Recommended: any Android tablet from the last few years (10" or larger) with a front camera, plus **[Fully Kiosk Browser](https://www.fully-kiosk.com)**. The kiosk lock-down features need the **Fully PLUS** licence (a one-time fee of a few euros per device). Everything else works in the free version.

## Which tablet?
You don't need to buy a new one: an old tablet from a drawer often works. Video calls are the only demanding part.

| You want | Minimum |
|---|---|
| Family note, ringing, photos | Android **7.1.1** or later, 2 GB of memory (RAM), a 7" screen or larger. Most tablets from 2016 onwards. |
| The same, plus **video calls** | Android **9** or later (10 or later is better), **3 GB** of memory (2 GB at the very least), a front camera. In practice a mid-range tablet from 2018–2019 onwards. Older or slower tablets connect, but the picture stutters and the tablet heats up. |

Good to know:
- **Below Android 7.1.1 it can't work at all:** the tablet doesn't recognise the free HTTPS certificates NonnaHub uses, so the page won't open.
- **Fully Kiosk uses the "Android System WebView" app to show the page.** Update it from the Play Store. On an old Android version it stops getting updates, and one day video calls may refuse it: that is why Android 10 or later is the comfortable choice.
- **Amazon Fire tablets** (Fire OS 7 or later) are supported by Fully Kiosk and are a cheap option.
- **iPad:** Fully Kiosk doesn't exist there. Safari with Guided Access shows the page, but the tablet can't wake up or ring on its own when the family calls. Not tested.
- **Old phones** work too, but the screen is small for reading.
- **The battery:** the tablet stays plugged in day and night, and an old battery can swell. If the tablet has a charging limit (e.g. Samsung's "Protect battery"), turn it on.
- **Wi-Fi:** an ordinary home connection is enough (a video call uses 1–2 Mbit/s each way).

**Quick test of a tablet:** open the start URL (if the page appears, the certificate is fine), then make a 5-minute video call and check the picture, the heat and the battery.

These figures come from what the page and the video calls need; they have not yet been checked on a range of real tablets.

## 1. Prepare the tablet
1. Reset it or create a dedicated account, then install system updates.
2. **Settings > Display:** maximum screen timeout, large font if needed.
3. **Tailscale mode only:** install the Tailscale app and sign in with the account the server is on (or one it is shared with), and leave it connected: in Android's VPN settings, turn on **Always-on VPN** for Tailscale.

## 2. Install and configure Fully Kiosk Browser
Install it from the Play Store, open it, and allow camera, microphone and "display over other apps" when asked. For camera and microphone choose **While using the app** (not "Only this time"), or Android will ask again at every call. With the two Web Content settings below on, Fully then grants them to NonnaHub on its own: no permission prompt during calls.

Fully's menu names change between versions; look for these settings:

| Section | Setting | Value |
|---|---|---|
| Web Content | **Start URL** | The *tablet start URL* printed by the installer (`https://…/?key=…`); also on the admin dashboard, **Tablet** page, with a QR code to scan instead of typing it |
| Web Content | Enable Webcam Access / Enable Microphone Access | ON |
| Web Content | Autoplay videos | ON |
| Web Auto Reload | **Go back to Start URL on idle** | e.g. 300 s (a safety net: brings the home screen back if something was left open; a slideshow also has its own Home button) |
| Device Management | Keep screen on | ON |
| Advanced Web Settings (PLUS) | Enable JavaScript Interface | ON (lets the tablet play the ringtone and wake its screen when the family rings) |
| Device Management | Launch on boot | ON |
| Kiosk Mode (PLUS) | Enable kiosk mode + PIN | ON, with a PIN the family knows |

Open the start URL once: the tablet is now **paired** (the key is remembered and removed from the address bar). You can check that the family note appears.

## 3. Test each button
- **Family note:** the note from the dashboard shows at the top of the home screen. A long note shows its first three lines and a **Read more** button. **OK, I've seen it** tells the person who wrote it.
- **Video call:** rings the family's phones and shows "Calling…" with a ringing tone and a large red **Hang up** button. Once someone answers, the call opens full screen with the **front camera** and the microphone on, with no permission prompt (see above). If nobody answers (after 3 minutes by default), the tablet says so and offers **Call again**. The call screen has no camera-switch button, so the front camera can't be changed by accident. The red **Hang up** button brings back the home screen; it is the only hang-up button.
- **Ringing:** in the family app (`<tablet link>/family/`), open **Call** and press the green **Call** button. The tablet rings within 5 seconds. In Fully Kiosk the ringtone always plays (with the JavaScript Interface on). In a normal browser it only plays if the screen was touched since the page loaded (a browser rule).
- **Photos:** starts the slideshow full screen (or says "No photos yet" until the family sends some). The large **Home** button at the top left brings back the home screen.

## Without Fully Kiosk
In Chrome, open the start URL, then **⋮ > Add to Home screen**, and use Android's **app pinning** (Settings > Security > App pinning) to lock the tablet to it. This is less robust: no automatic return to the home screen and no auto-start.

## Why HTTPS matters
Android browsers only allow camera and microphone on secure (`https://`) pages. Every NonnaHub link is one, with a domain or with Tailscale.

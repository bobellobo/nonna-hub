# 2. Tablet setup

*[Version française](../fr/02-configuration-tablette.md)*

Goal: the tablet always shows NonnaHub full screen, starts by itself, and cannot be "broken" by an accidental tap.

Recommended: any Android tablet from the last few years (10" or larger) with a front camera, plus **[Fully Kiosk Browser](https://www.fully-kiosk.com)**. The kiosk lock-down features need the **Fully PLUS** licence (a one-time fee of a few euros per device). Everything else works in the free version.

## 1. Prepare the tablet
1. Reset it or create a dedicated account, then install system updates.
2. **Settings > Display:** maximum screen timeout, large font if needed.
3. **Tailscale mode only:** install the Tailscale app, sign in, and leave it connected (enable "Always-on VPN" in Android's VPN settings).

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
- **Family note:** the note from the dashboard shows at the top of the home screen. A long note shows its first three lines and a **Read more** button.
- **Emergency:** confirm, and the family phones should be notified (see the [caregiver guide](03-caregiver-guide.md)). Tell the family it is a test first!
- **Video call:** opens the call full screen with the **front camera** and the microphone on, with no permission prompt (see above). The call screen has no camera-switch button, so the front camera can't be changed by accident. Under the video, a line says who is being called until someone joins (and, after a minute, that nobody has answered yet). The large red **Hang up** button brings back the home screen; it is the only hang-up button.
- **Ringing:** from Home Assistant, turn on "NonnaHub – Ring the tablet". The tablet rings within 5 seconds. In Fully Kiosk the ringtone always plays (with the JavaScript Interface on). In a normal browser it only plays if the screen was touched since the page loaded (a browser rule).
- **Photos:** starts the slideshow full screen (or says "No photos yet" while the family album is empty). The large **Home** button at the top left brings back the home screen.

## Without Fully Kiosk
In Chrome, open the start URL, then **⋮ > Add to Home screen**, and use Android's **app pinning** (Settings > Security > App pinning) to lock the tablet to it. This is less robust: no automatic return to the home screen and no auto-start.

## Why HTTPS matters
Android browsers only allow camera and microphone on secure (`https://`) pages. In home-Wi-Fi mode (`http://`), the video call button is hidden for this reason.

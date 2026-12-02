# 3. Family & caregiver guide

*[Version française](../fr/03-guide-aidants.md)*

Everything the family does day to day goes through two free phone apps:
- **Home Assistant** (link "Family / caregivers"): write notes, receive alerts.
- **Immich** (link "Family photos"): send photos to the tablet.

Video calls just use a browser link (or the Jitsi Meet app).

Home Assistant opens on the **NonnaHub** dashboard (also in its side menu), for every account. It has everything in one place: ring the tablet, the video room link, the note shown on the tablet, and recent activity (emergencies, calls, rings).

## Receive alerts on your phone (do this first)
1. Install the **Home Assistant** app ([Android](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) / [iPhone](https://apps.apple.com/app/home-assistant/id1099568401)) and log in with the caregiver link and the account the administrator created for you.
2. Allow notifications when the app asks. That's all: every phone logged in to the app gets the alerts automatically, delivered at once even when the phone is asleep. They also show up in Home Assistant's **Notifications** panel.
   To leave a phone out, or add other ways to be alerted, the administrator edits **Settings > Automations & scenes > Scripts > "NonnaHub – Alert family"**.
3. Test it with the tablet's **Emergency** button. Warn everyone first!

You are notified when:
- 🚨 the **Emergency** button is confirmed: call right away;
- 📞 the **Video call** button is pressed: the notification contains the room link, so join it;
- ✅ the tablet answered your ring, or 📵 it rang for 3 minutes without an answer (with a **Ring again** button).

To avoid a burst of alerts, a second video-call notification within 30 seconds is skipped.

Alerts also appear in Home Assistant's **Notifications** panel.

## Write the note shown on the tablet
On the **NonnaHub** dashboard, type the text in **Note shown on the tablet** (255 characters max) and press Enter. The tablet shows it within one minute.

## Send photos
1. Install the **Immich** app and log in with the photos link (the administrator creates your account under **Administration > Users**). On first login Immich asks you to choose a new password: it needs **at least 8 characters**, otherwise it only says there was an error.
2. The administrator shares the tablet album (e.g. **Photos for Nonna**, created by the installer in their account) with each family member: open the album > **Share** > add the person.
3. Add photos to that album from your phone.

The tablet shows only the photos in that album. You can rename the album; the slideshow follows it. If it is deleted, `./INSTALL.sh update` creates a new one.

## Video calls
- **When the tablet calls you:** you get the 📞 notification, so open the link.
- **To call the tablet (ring it):**
  1. Open the video room link (`./INSTALL.sh links` shows it).
  2. On the **NonnaHub** dashboard in Home Assistant, turn on **Ring the tablet**. The dashboard also has a **Join the video room** link.
  3. The tablet rings and shows a big **Answer** button. When your relative answers, you get a ✅ notification and they join you. After 3 minutes without an answer it stops and you get a 📵 notification.
- On a computer, any recent browser works. On a phone, use the browser or the Jitsi Meet app with the server address.

## When the emergency alert arrives
1. Call your relative right away (landline/mobile).
2. If there is no answer, contact a neighbour or the emergency services: **112** in Europe.
3. Tell the rest of the family in your usual group chat, so nobody duplicates or forgets.

> NonnaHub is a convenience tool and **not a certified medical alarm**. Alerts depend on the internet connection, the server and your phone's notifications.

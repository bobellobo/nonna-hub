# 3. Family & caregiver guide

*[Version française](../fr/03-guide-aidants.md)*

Everything the family does day to day goes through one free phone app and one web page:
- **Home Assistant** (link "Family / caregivers"): write notes, receive alerts.
- **The family page** (`<tablet link>/family/`, link "Family photos"): call the tablet, change the message it shows, send photos and get its calls.

Video calls just use a browser link (or the Jitsi Meet app).

On the family page, a menu leads to **Call**, **Message**, **Photos** and **Settings**. In **Settings**, turn on notifications: the tablet's calls then arrive on that phone too (on an iPhone, only once the page is on the home screen; Settings explains how). Keep the Home Assistant app for now: calls arrive in both.

## Your accounts
The administrator adds each family member with `./INSTALL.sh step family` (it can be redone any time to add someone). It creates your Home Assistant account and prints a short message to send you: the links, your username and your password. The same username and password work on the photo page. You can change your password in the Home Assistant app (your profile). You can change your password on the family page: **Settings > Change my password** (it changes in Home Assistant too). Forgotten? Ask the administrator for a new one.

Home Assistant opens on the **NonnaHub** dashboard (also in its side menu), for every account. It has everything in one place: ring the tablet, the video room link, the note shown on the tablet, and recent activity (calls, rings).

## Receive alerts on your phone (do this first)
1. Install the **Home Assistant** app ([Android](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) / [iPhone](https://apps.apple.com/app/home-assistant/id1099568401)) and log in with the caregiver link, the username and the password from the administrator's message.
2. Allow notifications when the app asks. That's all: every phone logged in to the app gets the alerts automatically, delivered at once even when the phone is asleep. They also show up in Home Assistant's **Notifications** panel.
   To leave a phone out, or add other ways to be alerted, the administrator edits **Settings > Automations & scenes > Scripts > "NonnaHub – Alert family"**.
3. Ask the administrator to press **Send a test** next to your phone (admin dashboard, **Family** page): only your phone gets it. For a full test, press **Video call** on the tablet.

You are notified when:
- 📞 the **Video call** button is pressed: the notification contains the room link, so join it;
- ✅ the tablet answered your ring, or 📵 it rang without an answer (3 minutes by default) (with a **Ring again** button).

To avoid a burst of alerts, a second video-call notification within 30 seconds is skipped.

Alerts also appear in Home Assistant's **Notifications** panel.

## Write the note shown on the tablet
On the family page, open **Message**, write the text (255 characters max) and press **Show on the tablet**. The tablet shows it within one minute. The **NonnaHub** dashboard in Home Assistant can change it too.

## Send photos
1. Open the photo link from the administrator's message (`<tablet link>/family/#photos`; the old `/send/` link leads there too) on your phone, and log in with your Home Assistant username and password. The phone stays logged in for 90 days after your last visit; a new password logs it out.
2. Press **Send photos** and pick one or more. Each photo is made smaller on your phone before it is sent (so it is quick even on mobile data) and its location is removed. The tablet shows it within a few minutes, newest first, with "From" and your name.
3. The page lists the latest photos; yours have a **Delete** button. The administrator can delete any photo from the admin dashboard (**Photos**).

Tip: add the page to your phone's home screen (browser menu, **Add to Home screen**) to find it again in one tap.

## Video calls
- **When the tablet calls you:** you get the 📞 notification: tap it (or open the link) to join. When you press **Video call**, the tablet shows the family members with their photo, plus **Everyone**. If your relative picks you, only your phones get the notification; **Everyone** alerts the whole family. Someone whose phone isn't set up yet can't be reached alone, so a call to them alerts everyone.
- **To call the tablet (ring it):**
  1. On the family page, open **Call** and press **Ring the tablet**. (The **NonnaHub** dashboard in Home Assistant can ring it too.)
  2. Press **Join the video call**.
  3. The tablet rings and shows a big **Answer** button. When your relative answers, you get a ✅ notification and they join you. After a few minutes without an answer (3 by default) it stops and you get a 📵 notification.
- On a computer, any recent browser works. On a phone, use the browser or the Jitsi Meet app with the server address.

> NonnaHub is a convenience tool, **not a medical alarm**: the tablet has no emergency button. In an emergency your relative should use the telephone (**112** in Europe). Notifications depend on the internet connection, the server and your phone's notifications.

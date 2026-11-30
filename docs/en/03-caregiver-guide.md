# 3. Family & caregiver guide

*[Version française](../fr/03-guide-aidants.md)*

Everything the family does day to day goes through two free phone apps:
- **Home Assistant** (link "Family / caregivers"): write notes, receive alerts.
- **Immich** (link "Family photos"): send photos to the tablet.

Video calls just use a browser link (or the Jitsi Meet app).

## Receive alerts on your phone (do this first)
1. Install the **Home Assistant** app ([Android](https://play.google.com/store/apps/details?id=io.homeassistant.companion.android) / [iPhone](https://apps.apple.com/app/home-assistant/id1099568401)) and log in with the caregiver link and the account the administrator created for you.
2. The administrator then opens **Settings > Automations & scenes > Scripts > "NonnaHub – Alert family"** and adds one *Notifications: Send a notification via mobile_app_…* action per phone, with `{{ title }}` as the title and `{{ message }}` as the message. Keep the existing "persistent notification" action, so alerts also show up in Home Assistant.
3. Test it with the tablet's **Emergency** button. Warn everyone first!

You are notified when:
- 🚨 the **Emergency** button is confirmed: call right away;
- 📞 the **Video call** button is pressed: the notification contains the room link, so join it.

Alerts also appear in Home Assistant's **Notifications** panel.

## Write the note shown on the tablet
In Home Assistant: **Settings > Devices & services > Helpers > "NonnaHub – Family note"**, type the text (255 characters max) and confirm. The tablet shows it within one minute.

Tip: add the note to your Home Assistant dashboard (Edit dashboard > Add card > Entities > `input_text.nonna_latest_note`) to change it in two taps.

## Send photos
1. Install the **Immich** app and log in with the photos link (the administrator creates your account under **Administration > Users**).
2. The administrator creates an album (e.g. "Tablet") and shares it with each family member.
3. Add photos to that album from your phone.

The slideshow uses the Immich account whose API key was given to the installer. To show only one album, set the album in the slideshow configuration (see [immich-kiosk](https://github.com/damongolding/immich-kiosk) settings; automating this is on the [roadmap](../ROADMAP.md)).

## Video calls
- **When the tablet calls you:** you get the 📞 notification, so open the link.
- **To call the tablet:** open the video room link (`./INSTALL.sh links` shows it), then ask your relative to press **Video call**. For now there is no "ringing" on the tablet; this is on the roadmap.
- On a computer, any recent browser works. On a phone, use the browser or the Jitsi Meet app with the server address.

## When the emergency alert arrives
1. Call your relative right away (landline/mobile).
2. If there is no answer, contact a neighbour or the emergency services: **112** in Europe.
3. Tell the rest of the family in your usual group chat, so nobody duplicates or forgets.

> NonnaHub is a convenience tool and **not a certified medical alarm**. Alerts depend on the internet connection, the server and your phone's notifications.

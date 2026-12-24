# NarraPaper

A talking newspaper for Android and iPhone, in Arabic and English. Iraq first, then the rest of the world.

## Install or update it on Android

1. On your phone, open the [latest release](../../releases/latest) and tap `NarraPaper.apk`.
2. If Android asks, allow your browser to install apps, then tap **Install**.

To update, do the same again.

For Arabic, the phone needs an Arabic voice: Settings › search for "Text-to-speech" › Google voice › Install voice data › Arabic.

## Install it on an iPhone

Open https://powergenerationmur.github.io/NarraPaper/ in Safari, tap **Share**, then **Add to Home Screen**. It needs no computer and no Apple signature, and it updates itself. It has everything except breaking news alerts and saving a story as a photo.

This address works once GitHub Pages is on: Settings › Pages › Source › **GitHub Actions**.

### The full iPhone app

Apple does not let an iPhone install an app straight from a website. `NarraPaper-iPhone.ipa` in the [latest release](../../releases/latest) is the finished app without an Apple signature. There are two ways to sign it:

- **With a free Apple account and a computer.** A tool such as Sideloadly or AltStore signs the file with your Apple account and puts it on an iPhone connected to the computer. Apple makes this signature expire after 7 days, so it has to be repeated.
- **With a paid Apple Developer membership.** The app can then go to TestFlight or the App Store, and people install it with one tap.

The iPhone app needs iOS 17 or later.

## What it does

- Two sections: Iraq, and the rest of the world. Swipe left and right between stories, and tap one to read it in full.
- Fetches the news itself, straight from about 35 news feeds, when you open it and whenever you tap refresh.
- One small button holds everything for reading aloud: play, pause, speed, text size and whether to ask first. Each word lights up as it is spoken.
- Reads one story, the stories you choose, or all the news one by one, with the clearest male voice the phone has for Arabic and English.
- One Arabic and one American announcer read the news, the same on Android and iPhone. Both voices are made by a computer: [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) (Apache 2.0) in a voice designed for NarraPaper that belongs to no real person, with vowel marks by [CATT](https://github.com/abjadai/catt) (Apache 2.0), and [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0). A story too new to have a recording, or a phone without a connection, uses the phone's own voice.
- Groups the news by country and by issue, keeps reports of the same event side by side, and lists related news under each story.
- The whole app is an old wooden radio. Upright it shows the photo above a glowing dial; on its side the photo makes room for a big speaker. The left knob is the volume (press it to start and pause), the right knob turns the news, and the needle moves to the topic of each story. Keys clack, and the dial scratches when the news turns.
- A moving strip of prices on top: the dollar in dinars, gold, silver, oil and other currencies. Dollar and metal prices are read from Shafaq News's market reports, other currencies come from frankfurter.dev. A tap lists them all.
- Sends breaking news as a notification, if you turn it on. The phone itself compares the main feeds, about every 15 minutes on Android and when iOS allows it on iPhone. It alerts you when several outlets report the same grave event, or when an outlet marks a story as breaking, at most eight times a day.
- Saves a story, its picture and its full text, as one photo in the phone's gallery.
- Links every story to its source. Headlines and text are the outlets' own words.
- Keeps up to 14 days and 2,000 stories on the phone. There is no account, no tracking and no server.

## Add or remove an outlet

Edit [`feeds.json`](app/src/main/assets/feeds.json). Each line has a name, a language (`en` or `ar`), a group (`iraq`, `mideast`, `world`, or `small`; the last three share the second section) and the address of an RSS feed. Saving the change on `main` builds a new version.

## How it is built

`app/src/main/assets/index.html` is the whole interface, `native.js` fetches and reads the feeds, and `breaking.js` decides what is breaking news. `topics.js` sorts stories into countries and issues. `MainActivity.java` and `Alerts.java` lend the page the phone's voices, network and notifications on Android, and the Swift files in `ios` do the same on iPhone. The web version for iPhone is the same page with the files in `web`; `tools/build-web.mjs` puts fresh copies of the feeds beside it every half hour, and `tools/voice.py` records the announcers there. GitHub Actions builds both apps, uses them on a virtual Android phone and a virtual iPhone, and then makes a release.

Releases are signed with the key in the `SIGNING_KEY` repository secret (a PKCS12 file in base64). Keep that key: Android only updates an app signed with the same one.

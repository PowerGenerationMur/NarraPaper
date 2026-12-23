# NarraPaper · نارا بيبر

A talking newspaper for Android, in Arabic and English. Iraq and the Middle East come first, then the world, then small stories that matter.

## Install or update it

1. On your phone, open the [latest release](../../releases/latest) and tap `NarraPaper.apk`.
2. If Android asks, allow your browser to install apps, then tap **Install**.

To update, do the same again. Your saved stories stay.

For Arabic, the phone needs an Arabic voice: Settings › search for "Text-to-speech" › Google voice › Install voice data › Arabic.

## What it does

- Fetches the news itself, straight from about 30 news feeds, when you open it and whenever you tap refresh.
- Swipe left and right between stories. Tap the globe for a surprise.
- Asks before it reads a story, or reads the ones you choose, and lights each word as it is spoken.
- Links every story to its source. Headlines and text are the outlets' own words.
- Keeps up to 14 days and 2,000 stories on the phone. There is no account, no tracking and no server.

## Add or remove an outlet

Edit [`feeds.json`](app/src/main/assets/feeds.json). Each line has a name, a language (`en` or `ar`), a section (`iraq`, `mideast`, `world`, or `small`) and the address of an RSS feed. Saving the change on `main` builds a new version.

## How it is built

`app/src/main/assets/index.html` is the whole interface, `native.js` fetches and reads the feeds, and `MainActivity.java` lends the page the phone's voices and network. GitHub Actions builds the app, starts it in an Android emulator, and then makes a release.

Releases are signed with the key in the `SIGNING_KEY` repository secret (a PKCS12 file in base64). Keep that key: Android only updates an app signed with the same one.

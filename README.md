# NarraPaper

A talking newspaper for Android and iPhone, in Arabic and English. Iraq first, then the rest of the world.

## Its own address

`site.yml` puts the app at an address of its own on a free Cloudflare account, so that people who use it never see GitHub: `/get` is the page to send them, with the Android app and the steps for an iPhone. A phone signs up for breaking news there with one tap and no account. It needs the repository secret `CLOUDFLARE_API_TOKEN` (Cloudflare Pages: Edit, Workers KV Storage: Edit); the address then goes in `tools/site.json`.

## Updates

Every release is an update that people must take. The Android app looks at `version.json` when it is opened, and shows nothing else until the newer version is installed; Android asks once whether it may. From Android 12 on, a closed app also updates itself every few hours without a tap. The web version starts itself again when the page has changed. A push to `main` makes a release only when something in `app` or `ios` changed, and at most one a day: what is merged within a day of the last release waits for the daily release at four in the morning in Baghdad. Put `[release now]` in the commit message, or start *Build the app* by hand, to release at once.

## Install or update it on Android

1. On your phone, open the [latest release](../../releases/latest) and tap `NarraPaper.apk`.
2. If Android asks, allow your browser to install apps, then tap **Install**.

The app then updates itself. Version 1.55 and older can't: install over them once more.

## Install it on an iPhone

Open https://powergenerationmur.github.io/NarraPaper/ in Safari, tap **Share**, then **Add to Home Screen**. It needs no computer and no Apple signature, and it updates itself. Open it from the Home Screen and tap **Turn on** once, then **Create** on the GitHub page that opens: breaking news then appears on the lock screen (iOS 16.4 or later). Only saving a story as a photo is missing.

This address works once GitHub Pages is on: Settings › Pages › Source › **GitHub Actions**.

### The full iPhone app

Apple does not let an iPhone install an app straight from a website. `NarraPaper-iPhone.ipa` in the [latest release](../../releases/latest) is the finished app without an Apple signature. There are two ways to sign it:

- **With a free Apple account and a computer.** A tool such as Sideloadly or AltStore signs the file with your Apple account and puts it on an iPhone connected to the computer. Apple makes this signature expire after 7 days, so it has to be repeated.
- **With a paid Apple Developer membership.** The app can then go to TestFlight or the App Store, and people install it with one tap.

The iPhone app needs iOS 17 or later.

## What it does

- Two sections: Iraq, and the rest of the world. Swipe left and right between stories, and tap one to read it in full.
- Fetches the news itself, straight from about 25 news feeds, when you open it and whenever you tap refresh.
- One small button holds everything for reading aloud: play, pause, all the news or only this story, text size and notifications. The speed has a key of its own. Each word lights up as it is spoken.
- Reads one story, the stories you choose, or all the news one by one, in Arabic and English.
- One Arabic and one American announcer read the news, the same on Android and iPhone. Both voices are made by a computer: [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) (Apache 2.0) in the voice of the app's owner, from a recording they made for this and which is kept sealed (`tools/seal.py`), and [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache 2.0). Arabic is only ever read by this one announcer: a story too new to have a recording waits a few minutes for him. English uses the phone's own voice until then. His text gets its figures in words (`tools/arabic.py`) and the vowel marks that two [CATT](https://github.com/abjadai/catt) models agree on; every line is read up to four times until a listener finds it right (`tools/listen.py`), and every reading is compared with the owner's recording (`tools/owner.py`): one that is not the owner's voice from beginning to end is never published. The recording is fixed in `tools/voice.py` (`LOCK`).
- After every five stories since the app was opened, however the listener came to them, the announcer calls a short break: eight seconds of music (`tools/break-music.py`), or an advertisement that can be heard and seen. It stands where the news stands, the picture in the place of the picture and the words in the place of the words, always plays at its own speed, and can't be passed. It has no key: when somebody leaves the app it waits, and goes on by itself when they are back; if the app was closed meanwhile, it comes again before the next story. Everything in it is in `web/breaks`. To add an advertisement put its MP3 there, a picture (3:2) or a silent video for the screen, and a line in `ads` of `breaks.json`: `{ "src": "file.mp3", "sec": 12, "image": "file.webp", "name": "Company", "url": "https://…", "lang": "ar", "until": "2027-03-01" }`. The apps play it within minutes, without a new version. The other places kept for advertisements are empty boxes without words (`AD` in `index.html`); the edition for Google Play has none until there are advertisements. On the radio itself two places are kept, under the picture and under the news, drawn for now as a faint dashed line (`.gad` in `index.html`, its look set in one rule).
- When it starts, an old radio lights up with the music of the breaks and opens on the news. A browser lets sound begin only with a tap, so there its knob asks for one. A tap goes straight in while the music plays on to its end, and an alert opens its story without it.
- Groups the news by country and by issue, keeps reports of the same event side by side, and lists related news under each story.
- The whole app is an old wooden radio. Upright it shows the photo above a glowing dial; on its side the photo makes room for a big speaker. The left knob is the volume and nothing else, the right knob turns the news, and the needle moves to the topic of each story. Keys clack, and the dial scratches when the news turns.
- A moving strip of prices on top: the dollar in dinars, and gold and silver by the gram, worked out from the live world price and the dollar in Baghdad's market. Shop prices differ. The time in Baghdad stands at its start. A tap lists them all.
- Has a radio for the car. In Android Auto (`Car.java`) the car shows the sections, the stories that have a recording, and the story being read with its picture in the wooden radio; its keys play, turn on, change the speed and the section, and it works without the app being open. The car and the app are one radio: while the app is on the phone's screen both show the same story at the same second, and when it leaves the screen the car goes on from there (`tools/car-link-test.sh`). A car decides by itself how a list and the player look, and shows no long text to a driver. The stories come from `car/ar.json` and `car/en.json` (`tools/car.mjs`). Android Auto shows an app that did not come from Google Play only after "Unknown sources" is turned on in Android Auto's developer settings. On Android 15 and later the whole app can also open on the car's screen while the car is parked (`CAR_LAUNCHER`); Google offers this for games only, so it is for phones with "Unknown sources" on and is left out of the edition for Google Play. On an iPhone, CarPlay's player shows the headline, the picture and the keys of the web version (`onAir` in `index.html`); an own place on CarPlay's screen needs an app with Apple's CarPlay permission.
- Has a widget for Android's home screen, four cells wide and three high (`Widget.java`): Baghdad's clock, the dollar, and the news of Iraq with pictures. Its knobs turn the news, its key reads it without opening the app, and a tap on the story opens it.
- Sends breaking news as a notification, if you turn it on. Ordinary stories are no notification. Once a day, at seven in the evening in Baghdad, a reminder invites the listener to the news of the day. On Android the phone itself compares the main feeds, about every 15 minutes. For the web version a GitHub Action does so every minute and a half and sends the alert straight to Apple's, Google's or Mozilla's push service. A phone signs up with one tap at the app's own address (`site/_worker.js`), where its address is kept encrypted. The notification says how old the news is. On Android its "Listen" reads the story without opening the app (`hear` in `Car.java`); Apple gives the notifications of a web app no keys. Alerts are about Iraq, or about Iraq and the world, and there is no limit on how many a day brings. Each headline is weighed by its kind, its victims, its place and the outlets that carry it, and it must be confirmed: an authority announced it, two outlets that do not belong together report it, or an agency marked `agreed` reports it itself. Until then the app marks it "Not confirmed yet", and what an authority denies is held back. Holidays, exams, salaries and other public notices need an authority behind them ([`breaking.js`](app/src/main/assets/breaking.js)). While no outlet in `feeds.json` is marked `alert`, the app offers no alerts.
- Saves a story, its picture and its full text, as one photo in the phone's gallery. The button is at the end of the story.
- A tap on the app's name opens a page where people can leave their name and e-mail for the trial version (“Help us grow”, kept by `site/_worker.js`; the owner sees them on `/numbers`, a private page that asks for its password once on each phone and can stand on the home screen; an arrow beside the name and a light on the tab lead there until it was opened once), and rate the app once with stars and a short comment, after which the stars are gone and only the word and the thanks stay (`/rate` in the same worker, shown on `/numbers`; Google's own rating window comes by itself in the Google Play edition only, `Review.java`, because Google lets no app send stars or open that window with a key), with a moving picture that shows how to use it (`tools/guide.mjs` films it from the app itself), the developer's contact, and privacy and rights. The credits for the dollar price and the announcers stand at its end in very small print.
- From December to the end of February it snows on the radio, with lights and a sleigh around Christmas (`?season=xmas`, `winter` or `none` shows it on any day).
- Saves data: outlets' pictures are made small once (`pics/`), what has not changed is not sent again, and slow outlets are asked every half hour.
- Names the source of every story. Openly licensed ones also link to the original, which opens inside the app. Headlines and text are the outlets' own words: a short quotation, or about a page of the text where the outlet agreed (Shafaq News, with its photos) or openly allows it (Global Voices, SciDev.Net, 360info, VOA, the UK Foreign Office, the European Commission).
- Keeps a month of news on the phone, two months for Iraq, and at most 2,000 stories. There is no account, no tracking and no server. Everything runs by itself on GitHub: `alerts.yml` watches the news, `now.yml` reads what is new at once, and `web.yml` refreshes the site and records the announcers. To stop it, disable both on the Actions page.

## Add or remove an outlet

Edit [`feeds.json`](app/src/main/assets/feeds.json). Each line has a name, a language (`en` or `ar`), a group (`iraq`, `mideast`, `world`, or `small`; the last three share the second section) and the address of an RSS feed. Read the outlet's terms first. The app is to carry advertisements, so only outlets whose terms allow that belong here; on 26 December 2026 all others were taken out, except those that agreed in writing. Shafaq News agreed on 27 December 2026 to have its news and materials republished and read aloud, as long as the source is named as «وكالة شفق نيوز». Al Mada and Baghdad Today wait for their answer. Mark an outlet `agreed` when it has agreed, `home` when it is an Iraqi newsroom, and put its Arabic name in `ar`. Set `open` only when it allows its full text to be republished, `nophoto` when its licence leaves out photos, `only` (a pattern for the author) or `skip` (one for the headline) to leave out reports it did not write itself, and `alert` to use it for breaking news. Saving the change on `main` builds a new version.

## How it is built

`app/src/main/assets/index.html` is the whole interface, `native.js` fetches and reads the feeds, and `breaking.js` decides what is breaking news. `topics.js` sorts stories into countries and issues. `MainActivity.java` and `Alerts.java` lend the page the phone's voices, network and notifications on Android, and the Swift files in `ios` do the same on iPhone. The web version for iPhone is the same page with the files in `web`; `tools/build-web.mjs` puts fresh copies of the feeds beside it several times an hour, and `tools/voice.py` records the announcers there. GitHub Actions builds both apps, uses them on a virtual Android phone and a virtual iPhone, and then makes a release.

Releases are signed with the key in the `SIGNING_KEY` repository secret (a PKCS12 file in base64). Keep that key: Android only updates an app signed with the same one.

## Credits

- News: [VOA News](https://www.voanews.com) (public domain; only its own reports), [Global Voices](https://globalvoices.org) (CC BY 3.0), [SciDev.Net](https://www.scidev.net) (CC BY), [360info](https://360info.org) (CC BY 4.0), [UK Foreign Office](https://www.gov.uk/government/organisations/foreign-commonwealth-development-office) (contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)), [European Commission](https://ec.europa.eu/commission/presscorner/) (CC BY 4.0), [Agência Brasil](https://agenciabrasil.ebc.com.br/en) (free with credit). Texts are cut to length.
- The dollar in Baghdad: [Iraq Parallel Exchange Rate](https://github.com/HusseinKh90/Iraq-parallel-exchange-rate), Hussein, H. K. (2026), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [doi.org/10.5281/zenodo.23209867](https://doi.org/10.5281/zenodo.23209867). Shown for 100 dollars and rounded, and used to work out the other prices.
- Gold and silver: [gold-api.com](https://gold-api.com), whose terms permit use in apps. Yesterday's prices: [exchange-api](https://github.com/fawazahmed0/exchange-api) (CC0).
- Voices: [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) and [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), both Apache 2.0, made by a computer.

## Google Play

The same app is built twice. `site` is the one that people download from its own address; it updates itself (`app/src/site`). `play` is for Google Play: it targets Android 16, has no permission to install anything, and leaves updates to the store (`app/src/play`, tested by `tools/play-test.sh`). Both have the same key. Every release puts the bundle `NarraPaper-play.aab` into the prerelease `play`. The privacy policy is `site/privacy.html`.

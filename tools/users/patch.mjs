// Turns the checked-out app into a test build: its feeds come through feeds.mjs on this computer. Never used for a release. Usage: patch.mjs android|iphone
import { readFileSync, writeFileSync } from 'node:fs';
const to = process.argv[2] === 'android' ? 'http://10.0.2.2:8000/' : 'http://localhost:8000/', F = 'app/src/main/assets/feeds.json';
const swap = (f, a, b) => { const t = readFileSync(f, 'utf8'); if (!t.includes(a)) throw Error(`${f} has no ${a}`); writeFileSync(f, t.replace(a, b)) };
writeFileSync(F, JSON.stringify(JSON.parse(readFileSync(F, 'utf8')).map(f => ({ ...f, url: to + 'f?u=' + encodeURIComponent(f.url) }))));
if (process.argv[2] === 'android') {
  swap('app/src/main/java/app/narrapaper/MainActivity.java', 'if (!"https".equals(u.getProtocol()))', 'if (!"https".equals(u.getProtocol()) && !"10.0.2.2".equals(u.getHost()))');
  swap('app/src/main/java/app/narrapaper/MainActivity.java', 'web = new WebView(this);', 'WebView.setWebContentsDebuggingEnabled(true); web = new WebView(this);');
} else {
  swap('ios/NarraPaper/App.swift', 'u.scheme == "https" else { throw', 'u.scheme == "https" || u.host == "localhost" else { throw');
  swap('ios/NarraPaper/Alerts.swift', 'print("NP_ALERTED \\(title)")', 'print("NP_ALERTED \\(title) | \\(text)")');
  swap('ios/Info.plist', '<key>LSRequiresIPhoneOS</key>', '<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>\n\t<key>LSRequiresIPhoneOS</key>');
}

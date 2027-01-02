import AVFoundation
import MediaPlayer
import BackgroundTasks
import Photos
import SafariServices
import UIKit
import UserNotifications
import WebKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    func application(_ app: UIApplication, didFinishLaunchingWithOptions o: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        BGTaskScheduler.shared.register(forTaskWithIdentifier: Alerts.task, using: nil) { task in
            Alerts.schedule()
            let work = Task { await Alerts.check(); task.setTaskCompleted(success: true) }
            task.expirationHandler = { work.cancel(); task.setTaskCompleted(success: false) }
        }
        return true
    }

    func userNotificationCenter(_ c: UNUserNotificationCenter, willPresent n: UNNotification, withCompletionHandler done: @escaping (UNNotificationPresentationOptions) -> Void) { done([.banner, .list, .sound]) }

    func userNotificationCenter(_ c: UNUserNotificationCenter, didReceive r: UNNotificationResponse, withCompletionHandler done: @escaping () -> Void) {
        if let story = r.notification.request.content.userInfo["story"] as? String { DispatchQueue.main.async { PageController.open(story) } }
        done()
    }
}

final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let s = scene as? UIWindowScene else { return }
        window = UIWindow(windowScene: s)
        window?.rootViewController = PageController()
        window?.makeKeyAndVisible()
    }

    /// There are no playback controls outside the app, so the voice pauses when the app leaves the screen.
    func sceneDidEnterBackground(_ scene: UIScene) {
        PageController.shown?.pause()
        Alerts.schedule()
    }
}

/// Gives the page the app's own files.
final class Files: NSObject, WKURLSchemeHandler {
    static let types = ["html": "text/html", "js": "text/javascript", "json": "application/json", "css": "text/css", "woff2": "font/woff2", "svg": "image/svg+xml", "webp": "image/webp"]
    nonisolated static func asset(_ name: String) -> URL? { Bundle.main.resourceURL?.appendingPathComponent("assets").appendingPathComponent(name) }

    func webView(_ v: WKWebView, start t: WKURLSchemeTask) {
        guard let u = t.request.url, !u.path.contains(".."), let f = Files.asset(u.path), let data = try? Data(contentsOf: f) else {
            t.didFailWithError(URLError(.fileDoesNotExist))
            return
        }
        let head = ["Content-Type": (Files.types[f.pathExtension] ?? "application/octet-stream") + "; charset=utf-8", "Content-Length": String(data.count)]
        t.didReceive(HTTPURLResponse(url: u, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: head)!)
        t.didReceive(data)
        t.didFinish()
    }

    func webView(_ v: WKWebView, stop t: WKURLSchemeTask) {}
}

enum Net {
    static func load(_ address: String, most: Int = 8_000_000) async throws -> (Data, String) {
        guard let u = URL(string: address), u.scheme == "https" else { throw URLError(.badURL) }
        var r = URLRequest(url: u, timeoutInterval: 15)
        r.setValue("Mozilla/5.0 (iPhone) NarraPaper/1.0", forHTTPHeaderField: "User-Agent")
        r.setValue("application/rss+xml, application/xml, text/xml, text/html, */*", forHTTPHeaderField: "Accept")
        let (d, a) = try await URLSession.shared.data(for: r)
        guard let h = a as? HTTPURLResponse, h.statusCode == 200 else { throw URLError(.badServerResponse) }
        return (d.prefix(most), h.value(forHTTPHeaderField: "Content-Type") ?? "")
    }

    static func text(_ address: String, most: Int = 8_000_000) async throws -> String {
        let (d, type) = try await load(address, most: most)
        let head = type + " " + String(decoding: d.prefix(200), as: UTF8.self)
        if let m = head.range(of: #"(?:charset|encoding)\s*=\s*["']?[\w-]+"#, options: [.regularExpression, .caseInsensitive]) {
            let name = head[m].components(separatedBy: CharacterSet(charactersIn: "=\"' ")).last ?? ""
            let e = CFStringConvertIANACharSetNameToEncoding(name as CFString)
            if e != kCFStringEncodingInvalidId, e != CFStringBuiltInEncodings.UTF8.rawValue,
               let s = String(data: d, encoding: String.Encoding(rawValue: CFStringConvertEncodingToNSStringEncoding(e))) { return s }
        }
        return String(decoding: d, as: UTF8.self)
    }
}

/// Shows the page, and lends it what a web page can't do: fetch feeds, use the phone's voices, save photos, keep the screen on, send alerts.
final class PageController: UIViewController, WKNavigationDelegate, WKScriptMessageHandler, AVSpeechSynthesizerDelegate {
    static weak var shown: PageController?
    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }
    private static var waiting: String?
    private var web: WKWebView!
    private let voice = AVSpeechSynthesizer()
    private var sounds: [String: AVAudioPlayer] = [:]
    private var ids: [ObjectIdentifier: String] = [:]
    private var loaded = false
    private var reading = false
    private var picture: URL?
    /// Apple lets an app move the phone's volume only through this slider. It sits outside the screen.
    private let slider = MPVolumeView(frame: CGRect(x: -400, y: -400, width: 200, height: 40))
    private var volume: NSKeyValueObservation?

    /// Opens the story of an alert that was tapped, now or as soon as the page is ready.
    static func open(_ story: String) {
        waiting = story
        shown?.openWaiting()
    }

    private func openWaiting() {
        guard loaded, let s = Self.waiting else { return }
        Self.waiting = nil
        js("window.NP_OPEN&&NP_OPEN(JSON.parse(\(quote(s))))")
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        Self.shown = self
        view.backgroundColor = UIColor(named: "Page")
        let c = WKWebViewConfiguration()
        c.setURLSchemeHandler(Files(), forURLScheme: "np")
        c.userContentController.add(self, name: "np")
        // The announcer's recordings play one after another without a new tap.
        c.mediaTypesRequiringUserActionForPlayback = []
        let calls = ["get", "head", "image", "savePhoto", "share", "speak", "stop", "installVoices", "keepAwake", "alerts", "openSettings", "check", "sound", "turn", "setVolume", "screen"]
        let bridge = """
        {const post=(f,a)=>webkit.messageHandlers.np.postMessage([f,...a]);window.NP_VOICES=\(quote(voices()));
        window.NP_VOL=\(AVAudioSession.sharedInstance().outputVolume);window.Native={voices:()=>window.NP_VOICES,volume:v=>{if(v>=0)post('setVolume',[window.NP_VOL=v]);return window.NP_VOL}};for(const f of \(json(calls)))Native[f]=(...a)=>post(f,a);
        const log=console.log;console.log=(...a)=>{log(...a);post('log',[a.join(' ')])};
        addEventListener('error',e=>post('log',['Uncaught '+e.message]));addEventListener('unhandledrejection',e=>post('log',['Uncaught '+e.reason]))}
        """
        c.userContentController.addUserScript(WKUserScript(source: bridge, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        web = WKWebView(frame: .zero, configuration: c)
        web.navigationDelegate = self
        web.isOpaque = false
        web.backgroundColor = .clear
        web.scrollView.isScrollEnabled = false
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor), web.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor), web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
        ])
        voice.delegate = self
        view.addSubview(slider)
        volume = AVAudioSession.sharedInstance().observe(\.outputVolume, options: [.new]) { [weak self] _, c in
            if let v = c.newValue { self?.js("window.NP_VOL=\(v);window.NP_VOLUME&&NP_VOLUME(\(v))") }
        }
        NotificationCenter.default.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: .main) { [weak self] _ in self?.pause() }
        NotificationCenter.default.addObserver(forName: AVSpeechSynthesizer.availableVoicesDidChangeNotification, object: nil, queue: .main) { [weak self] _ in self?.sendVoices() }
        web.load(URLRequest(url: URL(string: "np://app/index.html")!))
    }

    func pause() { js("window.NP_PAUSE&&NP_PAUSE()") }

    private nonisolated func js(_ code: String) { DispatchQueue.main.async { self.web.evaluateJavaScript(code + ";0") } }
    private nonisolated func json(_ x: Any) -> String { String(decoding: (try? JSONSerialization.data(withJSONObject: x)) ?? Data("[]".utf8), as: UTF8.self) }
    private nonisolated func quote(_ s: String) -> String { String(json([s]).dropFirst().dropLast()) }
    private nonisolated func answer(_ id: String, _ ok: Bool, _ body: String) { js("NP_LIVE.got(\(quote(id)),\(ok),\(quote(body)))") }

    // MARK: the page

    func webView(_ v: WKWebView, didFinish n: WKNavigation!) {
        loaded = true
        openWaiting()
        #if DEBUG
        // The automatic test passes the steps to try.
        if let s = ProcessInfo.processInfo.environment["NP_TEST"], let d = Data(base64Encoded: s) { js(String(decoding: d, as: UTF8.self)) }
        #endif
    }

    func webViewWebContentProcessDidTerminate(_ v: WKWebView) { loaded = false; v.reload() }

    func webView(_ v: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url, u.scheme != "np" else { return decisionHandler(.allow) }
        if u.scheme == "https" { present(SFSafariViewController(url: u), animated: true) }  // The outlet's own page, inside the app.
        else if u.scheme == "mailto" || u.scheme == "tel" { UIApplication.shared.open(u) }
        decisionHandler(.cancel)
    }

    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        guard let a = m.body as? [Any], let f = a.first as? String else { return }
        let s = a.dropFirst().map { $0 as? String ?? "" }
        switch f {
        case "log": print(s[0]); fflush(stdout)
        #if DEBUG
        case "check": Task { await Alerts.check() }
        case "turn": view.window?.windowScene?.requestGeometryUpdate(.iOS(interfaceOrientations: s[0] == "side" ? .landscapeRight : .portrait))
        #endif
        case "get", "head":
            Task {
                do { answer(s[0], true, try await Net.text(s[1], most: f == "head" ? 200_000 : 8_000_000)) } catch { answer(s[0], false, error.localizedDescription) }
            }
        case "image":
            Task {
                do {
                    let (d, t) = try await Net.load(s[1])
                    let type = t.components(separatedBy: ";")[0]
                    answer(s[0], true, "data:\(type.hasPrefix("image/") ? type : "image/jpeg");base64,\(d.base64EncodedString())")
                } catch { answer(s[0], false, error.localizedDescription) }
            }
        case "savePhoto": save(s[0], s[1], s[2])
        case "share": share()
        case "speak": speak(s[0], s[1], s[2], s[3], (a[5] as? NSNumber)?.floatValue ?? 1)
        case "stop": voice.stopSpeaking(at: .immediate)
        case "setVolume": (slider.subviews.first { $0 is UISlider } as? UISlider)?.value = min(1, max(0, (a[1] as? NSNumber)?.floatValue ?? 1))
        case "sound": sound(s[0], s[1], (a[3] as? NSNumber)?.boolValue ?? false)
        case "installVoices": tell("For a clear male voice, download the Enhanced version of Majed (Arabic) and Daniel (English) here:\nSettings › Accessibility › Read & Speak › Voices\n\nللحصول على صوت رجالي واضح، نزّل النسخة المحسّنة من صوت ماجد للعربية وDaniel للإنجليزية من:\nالإعدادات › تسهيلات الاستخدام › القراءة والتحدث › الأصوات")
        case "keepAwake": awake((a[1] as? NSNumber)?.boolValue ?? false)
        // The page plays one of the announcer's recordings: the screen stays on and the sound plays as spoken audio. Without this the iPhone app had no announcer at all.
        case "screen": awake(true)
        case "alerts": alerts(s[0], s[1], s[2])
        case "openSettings": if let u = URL(string: UIApplication.openNotificationSettingsURLString) { UIApplication.shared.open(u) }
        default: break
        }
    }

    private func tell(_ text: String) {
        let b = UIAlertController(title: "NarraPaper", message: text, preferredStyle: .alert)
        b.addAction(UIAlertAction(title: "OK", style: .default))
        present(b, animated: true)
    }

    // MARK: photos

    private func save(_ id: String, _ base64: String, _ name: String) {
        guard let d = Data(base64Encoded: base64) else { return answer(id, false, "no picture") }
        PHPhotoLibrary.requestAuthorization(for: .addOnly) { given in
            guard given == .authorized || given == .limited else { return self.answer(id, true, "permission") }
            let file = FileManager.default.temporaryDirectory.appendingPathComponent(name.filter { $0.isLetter || $0.isNumber || $0 == "-" } + ".jpg")
            do { try d.write(to: file) } catch { return self.answer(id, false, error.localizedDescription) }
            PHPhotoLibrary.shared().performChanges({ PHAssetChangeRequest.creationRequestForAssetFromImage(atFileURL: file) }) { ok, e in
                DispatchQueue.main.async { self.picture = file }
                self.answer(id, ok, ok ? "saved" : e?.localizedDescription ?? "")
            }
        }
    }

    private func share() {
        guard let p = picture else { return }
        let s = UIActivityViewController(activityItems: [p], applicationActivities: nil)
        s.popoverPresentationController?.sourceView = view
        s.popoverPresentationController?.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.maxY - 80, width: 1, height: 1)
        present(s, animated: true)
    }

    // MARK: reading aloud

    private func voices() -> String {
        json(AVSpeechSynthesisVoice.speechVoices().filter { $0.language.hasPrefix("ar") || $0.language.hasPrefix("en") }.map { v -> [String: Any] in
            ["name": v.identifier, "lang": v.language, "local": true, "quality": v.quality == .default ? 300 : 500]
        })
    }

    private func sendVoices() { js("window.NP_VOICES=\(quote(voices()));window.NP_TTS&&NP_TTS.voices()") }

    private func speak(_ id: String, _ text: String, _ lang: String, _ name: String, _ rate: Float) {
        voice.stopSpeaking(at: .immediate)
        guard let v = AVSpeechSynthesisVoice(identifier: name) ?? AVSpeechSynthesisVoice(language: lang) else { return event(id, "error") }
        let u = AVSpeechUtterance(string: text)
        u.voice = v
        // The phone's scale runs from 0 to 1 with 0.5 as normal, and grows much faster above it.
        u.rate = AVSpeechUtteranceDefaultSpeechRate * (rate > 1 ? 1 + (rate - 1) * 0.4 : rate)
        ids[ObjectIdentifier(u)] = id
        voice.speak(u)
    }

    /// The crackle of the old radio. It plays beside the voice, and an empty sound ends it.
    private func sound(_ name: String, _ data: String, _ loop: Bool) {
        sounds[name]?.stop()
        sounds[name] = nil
        guard let d = Data(base64Encoded: data), !d.isEmpty, let p = try? AVAudioPlayer(data: d) else { return }
        p.numberOfLoops = loop ? -1 : 0
        p.play()
        sounds[name] = p
    }

    private func event(_ id: String, _ type: String, _ at: Int = 0) { js("window.NP_TTS&&NP_TTS.on(\(quote(id)),'\(type)',\(at))") }
    private func event(_ u: AVSpeechUtterance, _ type: String, _ at: Int = 0, last: Bool = false) {
        DispatchQueue.main.async {
            guard let id = self.ids[ObjectIdentifier(u)] else { return }
            self.event(id, type, at)
            if last { self.ids[ObjectIdentifier(u)] = nil }
        }
    }

    func speechSynthesizer(_ s: AVSpeechSynthesizer, didStart u: AVSpeechUtterance) { event(u, "start") }
    func speechSynthesizer(_ s: AVSpeechSynthesizer, didFinish u: AVSpeechUtterance) { event(u, "end", last: true) }
    func speechSynthesizer(_ s: AVSpeechSynthesizer, didCancel u: AVSpeechUtterance) { event(u, "stop", last: true) }
    func speechSynthesizer(_ s: AVSpeechSynthesizer, willSpeakRangeOfSpeechString r: NSRange, utterance u: AVSpeechUtterance) { event(u, "word", r.location) }

    private func awake(_ on: Bool) {
        UIApplication.shared.isIdleTimerDisabled = on
        reading = on
        let a = AVAudioSession.sharedInstance()
        if on {
            try? a.setCategory(.playback, mode: .spokenAudio)
            try? a.setActive(true)
        } else {
            sounds["bed"]?.stop()
            // The clack of the key that stopped the voice is still sounding.
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { if !self.reading { try? a.setActive(false, options: .notifyOthersOnDeactivation) } }
        }
    }

    // MARK: breaking news

    private func alerts(_ id: String, _ mode: String, _ lang: String) {
        guard ["off", "iraq", "all", "world"].contains(mode) else { return }
        Task {
            let was = Alerts.mode != "off"
            var ok = mode == "off"
            if !ok { ok = await Alerts.allowed(ask: !id.isEmpty) }
            Alerts.set(ok ? mode : "off", lang)
            if id.isEmpty { return }
            if ok, mode != "off", !was { await Alerts.show("NarraPaper", lang == "ar" ? "تنبيهات الأخبار العاجلة مفعّلة، وستظهر هنا." : "Breaking news alerts are on. They will appear here.", nil, "on") }
            answer(id, true, ok ? "on" : "denied")
        }
    }
}

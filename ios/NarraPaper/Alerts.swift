import BackgroundTasks
import Foundation
import JavaScriptCore
import UserNotifications

/// Looks for breaking news when iOS gives the app time in the background, and shows it as a notification. The rule itself is in breaking.js.
enum Alerts {
    static let task = "app.narrapaper.check"
    private static var kept: UserDefaults { .standard }
    static var mode: String { kept.string(forKey: "mode") ?? "off" }

    static func set(_ mode: String, _ lang: String) {
        kept.set(mode, forKey: "mode")
        kept.set(lang, forKey: "lang")
        if mode == "off" { BGTaskScheduler.shared.cancel(taskRequestWithIdentifier: task) } else { schedule() }
    }

    /// iOS decides the real moment, from how often the app is used.
    static func schedule() {
        guard mode != "off" else { return }
        let r = BGAppRefreshTaskRequest(identifier: task)
        r.earliestBeginDate = Date(timeIntervalSinceNow: 15 * 60)
        try? BGTaskScheduler.shared.submit(r)
    }

    static func allowed(ask: Bool) async -> Bool {
        let c = UNUserNotificationCenter.current()
        var options: UNAuthorizationOptions = [.alert, .sound]
        #if DEBUG
        // Nobody can tap "Allow" in the automatic test, and a quiet permission needs no tap.
        if ProcessInfo.processInfo.environment["NP_TEST"] != nil { options.insert(.provisional) }
        #endif
        if ask { _ = try? await c.requestAuthorization(options: options) }
        let s = await c.notificationSettings().authorizationStatus
        return s == .authorized || s == .provisional
    }

    static func show(_ title: String, _ text: String, _ story: String?, _ id: String) async {
        let n = UNMutableNotificationContent()
        n.title = title
        n.body = text
        n.sound = .default
        if let story { n.userInfo = ["story": story] }
        do {
            try await UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: id, content: n, trigger: nil))
            print("NP_ALERTED \(title)")
        } catch { print("NP_CHECK failed: \(error)") }
        fflush(stdout)
    }

    static func check() async {
        let lang = kept.string(forKey: "lang") ?? "en"
        guard mode != "off", let f = Files.asset("feeds.json"), let d = try? Data(contentsOf: f), let feeds = try? JSONSerialization.jsonObject(with: d) as? [[String: Any]],
              let b = Files.asset("breaking.js"), let rule = try? String(contentsOf: b, encoding: .utf8) else { return }
        let mine = feeds.filter { $0["alert"] as? Bool == true && $0["lang"] as? String == lang }
        let texts = await withTaskGroup(of: (Int, String?).self) { g -> [Int: String] in
            for (i, x) in mine.enumerated() { let u = x["url"] as? String ?? ""; g.addTask { (i, try? await Net.text(u, most: 1_000_000)) } }
            var out: [Int: String] = [:]
            for await (i, t) in g { out[i] = t }
            return out
        }
        let pages = texts.map { ["feed": mine[$0.key], "text": $0.value] as [String: Any] }
        let now = Date().timeIntervalSince1970 * 1000
        var told = kept.array(forKey: "told") as? [[String: Any]] ?? []
        guard !pages.isEmpty, !Task.isCancelled, let js = JSContext() else { return }
        js.evaluateScript(rule)
        guard let r = js.objectForKeyedSubscript("NPBreaking")?.invokeMethod("check", withArguments: [pages, mode, lang, told, now])?.toDictionary() else {
            print("NP_CHECK failed: \(js.exception?.toString() ?? "no answer")")
            return
        }
        let a = r["alert"] as? [String: Any]
        print("NP_CHECK read \(r["read"] ?? 0) stories, alert: \(a?["h"] ?? "none")")
        fflush(stdout)
        guard var a, let h = a["h"] as? String, let id = a["id"] as? String, let from = a["source"] as? String else { return }
        told = told.suffix(40) + [["h": h, "at": now]]
        kept.set(told, forKey: "told")
        a["lang"] = lang
        let more = (a["outlets"] as? [Any])?.count ?? 1
        let story = (try? JSONSerialization.data(withJSONObject: a)).map { String(decoding: $0, as: UTF8.self) }
        await show((lang == "ar" ? "عاجل · " : "Breaking · ") + from + (more > 1 ? " +\(more - 1)" : ""), h, story, id)
    }
}

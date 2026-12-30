// A page in the system WebKit (the engine of Safari) without Safari: loads a URL off the screen, runs a script in the page, prints its result as JSON.
//   wkprobe URL script.js [--png file] [--size 1728x1000] [--timeout 30] [--cookie name=value] [--zoom 1.25] [--dpr 1]
// The script is the body of an async function: `await` and `return` work, the page's own top-level names are seen. No Dock icon, no focus taken,
// nothing kept on disk, and nothing but 127.0.0.1 is asked over the network.
import AppKit
import WebKit

func die(_ s: String) -> Never { FileHandle.standardError.write((s + "\n").data(using: .utf8)!); exit(1) }
var pos: [String] = [], opt: [String: String] = [:]
var args = Array(CommandLine.arguments.dropFirst())
while !args.isEmpty { let a = args.removeFirst(); if a.hasPrefix("--") { if args.isEmpty { die("no value for " + a) }; opt[a] = args.removeFirst() } else { pos.append(a) } }
if pos.count != 2 { die("wkprobe URL script.js [--png f] [--size WxH] [--timeout s] [--cookie n=v]") }
let url: URL = URL(string: pos[0]) ?? { die("not a URL: " + pos[0]) }()
let js: String = (try? String(contentsOfFile: pos[1], encoding: .utf8)) ?? { die("no script: " + pos[1]) }()
let wh = (opt["--size"] ?? "1728x1000").split(separator: "x").compactMap { Double($0) }
guard wh.count == 2 else { die("--size WxH") }

// the page believes its window is the active one (the caret and the selection of a field are drawn), while the owner's window keeps the keyboard
final class Win: NSWindow { override var canBecomeKey: Bool { true }; override var isKeyWindow: Bool { true }; override var isMainWindow: Bool { true }
  override var backingScaleFactor: CGFloat { opt["--dpr"].flatMap { Double($0) }.map { CGFloat($0) } ?? super.backingScaleFactor } }

final class Probe: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
  var win: NSWindow!, web: WKWebView!, polling = false
  func start() {
    let cfg = WKWebViewConfiguration(); cfg.websiteDataStore = .nonPersistent(); cfg.userContentController.add(self, name: "wk")
    let rect = NSRect(x: -20000, y: -20000, width: wh[0], height: wh[1])
    web = WKWebView(frame: NSRect(origin: .zero, size: rect.size), configuration: cfg); web.navigationDelegate = self
    web.pageZoom = CGFloat(Double(opt["--zoom"] ?? "1") ?? 1)   // Cmd+ and Cmd- of Safari
    // off the screen the window counts as covered, and WebKit would stop its frames
    let occ = NSSelectorFromString("_setWindowOcclusionDetectionEnabled:")
    if web.responds(to: occ) { typealias F = @convention(c) (AnyObject, Selector, Bool) -> Void; unsafeBitCast(web.method(for: occ), to: F.self)(web, occ, false) }
    win = Win(contentRect: rect, styleMask: [.borderless], backing: .buffered, defer: false); win.contentView = web; win.orderFrontRegardless(); win.makeFirstResponder(web)
    let rules = #"[{"trigger":{"url-filter":".*"},"action":{"type":"block"}},{"trigger":{"url-filter":"^[a-z]+://127\\.0\\.0\\.1"},"action":{"type":"ignore-previous-rules"}},{"trigger":{"url-filter":"^data:"},"action":{"type":"ignore-previous-rules"}},{"trigger":{"url-filter":"^blob:"},"action":{"type":"ignore-previous-rules"}},{"trigger":{"url-filter":"^about:"},"action":{"type":"ignore-previous-rules"}}]"#
    WKContentRuleListStore(url: URL(fileURLWithPath: NSTemporaryDirectory()).appendingPathComponent("wkprobe-rules"))!.compileContentRuleList(forIdentifier: "local", encodedContentRuleList: rules) { list, e in
      guard let list = list else { die("rules: \(String(describing: e))") }
      cfg.userContentController.add(list); self.web.configuration.userContentController.add(list)
      let go = { _ = self.web.load(URLRequest(url: url)) }
      guard let c = opt["--cookie"], let eq = c.firstIndex(of: "=") else { return go() }
      let ck = HTTPCookie(properties: [.name: String(c[..<eq]), .value: String(c[c.index(after: eq)...]), .domain: url.host!, .path: "/"])!
      self.web.configuration.websiteDataStore.httpCookieStore.setCookie(ck, completionHandler: go)
    }
  }
  // from the page: webkit.messageHandlers.wk.postMessage({ size: [w, h] }) or ({ zoom: 1.25 }), the window of the owner changed while the page is open
  func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
    guard let d = m.body as? [String: Any] else { return }
    if let z = d["zoom"] as? Double { web.pageZoom = CGFloat(z) }
    if let q = d["size"] as? [Double], q.count == 2 { win.setContentSize(NSSize(width: q[0], height: q[1])) }
  }
  // the page loading itself again cuts its own load short (cancelled, "frame load interrupted" 102): the next load goes on
  func failed(_ e: Error) { let c = (e as NSError).code; if c != NSURLErrorCancelled && c != 102 { die("load: \(e)") } }
  func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { failed(e) }
  func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { failed(e) }
  func webView(_ w: WKWebView, didFinish n: WKNavigation!) {
    // also after the page has loaded itself again (settings of the machine): the script starts anew
    // the result is kept by the page and asked for: WebKit drops the answer of a long awaited call when it collects garbage
    w.evaluateJavaScript("(async () => {\n" + js + "\n})().then(v => { window.__wk = JSON.stringify({ v: v === undefined ? null : v }); }, e => { window.__wk = JSON.stringify({ e: String(e) + ' ' + (e && e.stack) }); }); 0") { _, e in
      if let e = e { die("script: \((e as NSError).userInfo)") }
      if !self.polling { self.polling = true; self.poll() }
    }
  }
  func poll() {
    web.evaluateJavaScript("window.__wk || ''") { r, _ in
      guard let s = r as? String, !s.isEmpty else { return DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { self.poll() } }
      if s.hasPrefix("{\"e\":") { die("script: " + s) }
      print(s.dropFirst(5).dropLast()); fflush(stdout)
      guard let p = opt["--png"] else { exit(0) }
      let c = WKSnapshotConfiguration(), sel = NSSelectorFromString("_setIncludesSelectionHighlighting:")   // a snapshot leaves the selection out unless asked
      if c.responds(to: sel) { typealias F = @convention(c) (AnyObject, Selector, Bool) -> Void; unsafeBitCast(c.method(for: sel), to: F.self)(c, sel, true) }
      self.web.takeSnapshot(with: c) { img, e in
        guard let t = img?.tiffRepresentation, let png = NSBitmapImageRep(data: t)?.representation(using: .png, properties: [:]) else { die("snapshot: \(String(describing: e))") }
        do { try png.write(to: URL(fileURLWithPath: p)) } catch { die("\(error)") }; exit(0)
      }
    }
  }
}
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
let probe = Probe(); probe.start()
DispatchQueue.main.asyncAfter(deadline: .now() + (Double(opt["--timeout"] ?? "30") ?? 30)) { die("timeout") }
app.run()

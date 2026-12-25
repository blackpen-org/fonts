// Draw a page with Safari's engine: swiftc -o build/webkit tests/webkit.swift && build/webkit <url> <out.png> [width] [height]
import WebKit
class Delegate: NSObject, WKNavigationDelegate {
  func webView(_ view: WKWebView, didFinish _: WKNavigation!) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
      view.takeSnapshot(with: nil) { image, error in
        guard let tiff = image?.tiffRepresentation, let png = NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:])
        else { print("failed", error as Any); exit(1) }
        try! png.write(to: URL(fileURLWithPath: CommandLine.arguments[2])); exit(0)
      }
    }
  }
}
let size = CommandLine.arguments.dropFirst(3).compactMap { Double($0) }
let app = NSApplication.shared; app.setActivationPolicy(.prohibited)
let view = WKWebView(frame: NSRect(x: 0, y: 0, width: size.first ?? 640, height: size.last ?? 760)); let delegate = Delegate(); view.navigationDelegate = delegate
view.load(URLRequest(url: URL(string: CommandLine.arguments[1])!))
DispatchQueue.main.asyncAfter(deadline: .now() + 30) { print("timeout"); exit(2) }
app.run()

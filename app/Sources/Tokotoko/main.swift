import AppKit
import OSLog

/// Starts her and keeps her on the main screen when screens change.
@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    private var keeper: Keeper?
    private var menu: Menu?

    func applicationDidFinishLaunching(_ notification: Notification) {
        do {
            guard
                let resources = Bundle.main.resourceURL,
                let screen = NSScreen.screens.first, !screen.frame.isEmpty
            else {
                throw CocoaError(.fileNoSuchFile)
            }
            let companion = try Companion(frames: resources.appendingPathComponent("frames"), on: screen)
            let keeper = Keeper(companion: companion, settings: Settings())
            self.keeper = keeper
            menu = Menu(for: keeper)
        } catch {
            Logger(subsystem: "Tokotoko", category: "start").error("cannot start: \(error)")
            let alert = NSAlert(error: error)
            alert.messageText = "Tokotokoを始められませんでした"
            alert.runModal()
            NSApp.terminate(nil)
        }
    }

    func applicationDidChangeScreenParameters(_ notification: Notification) {
        keeper?.companion.settle()
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()

import AppKit
import OSLog

/// Puts everything together when the app starts, and keeps her on the main screen when screens change.
@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    private var companion: Companion?
    private var menu: Menu?

    func applicationDidFinishLaunching(_ notification: Notification) {
        do {
            guard let resources = Bundle.main.resourceURL, let screen = Senses.screen else {
                throw CocoaError(.fileNoSuchFile)
            }
            let companion = try Companion(frames: resources.appendingPathComponent("frames"), on: screen)
            let settings = Settings()
            let keeper = Keeper(for: companion, settings: settings)
            self.companion = companion
            menu = Menu(for: companion, kept: keeper, settings: settings)
        } catch {
            Logger(subsystem: "Tokotoko", category: "start").error("cannot start: \(error)")
            let alert = NSAlert(error: error)
            alert.messageText = "Tokotokoを始められませんでした"
            alert.runModal()
            NSApp.terminate(nil)
        }
    }

    func applicationDidChangeScreenParameters(_ notification: Notification) {
        companion?.settle()
    }
}

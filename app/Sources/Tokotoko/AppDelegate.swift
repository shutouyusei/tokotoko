import AppKit
import OSLog

/// Puts everything together when the app starts, and keeps her on the main screen when screens change.
@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    private var companion: Companion?
    private var menu: Menu?
    private var settingsWindow: SettingsWindow?

    func applicationDidFinishLaunching(_ notification: Notification) {
        do {
            guard let resources = Bundle.main.resourceURL, let screen = Senses.screen else {
                throw CocoaError(.fileNoSuchFile)
            }
            let companion = try Companion(frames: resources.appendingPathComponent("frames"), on: screen)
            let settings = Settings()
            let keeper = Keeper(for: companion, settings: settings)
            let window = SettingsWindow(settings: settings) { companion.portrait }
            self.companion = companion
            settingsWindow = window
            menu = Menu(for: companion, kept: keeper, settings: settings) { window.show() }
            NSApp.mainMenu = shortcuts()
            let isFirst = settings.isFirstStart()
            LoginItem().addOnce(as: settings)
            if isFirst {  // otherwise nothing would be seen until the first break
                companion.come(in: .hello)
                window.show()
            }
        } catch {
            Logger(subsystem: "Tokotoko", category: "start").error("cannot start: \(error)")
            let alert = NSAlert(error: error)
            alert.messageText = "Tokotoko could not start"
            alert.runModal()
            NSApp.terminate(nil)
        }
    }

    func applicationDidChangeScreenParameters(_ notification: Notification) {
        companion?.settle()
    }

    /// Opening the app once more shows the settings, also for those who do not find the menu bar item.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        settingsWindow?.show()
        return false
    }

    /// A main menu that is never seen: it makes the usual keys work in the settings window.
    private func shortcuts() -> NSMenu {
        let list = NSMenu()
        list.addItem(withTitle: "Close", action: #selector(NSWindow.performClose), keyEquivalent: "w")
        list.addItem(
            withTitle: "Quit Tokotoko", action: #selector(NSApplication.terminate), keyEquivalent: "q")
        let menu = NSMenu()
        menu.addItem(withTitle: "Tokotoko", action: nil, keyEquivalent: "").submenu = list
        return menu
    }
}

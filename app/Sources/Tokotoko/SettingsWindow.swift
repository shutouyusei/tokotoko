import AppKit
import SwiftUI

/// The window with the settings; it is there only while it is open.
@MainActor
final class SettingsWindow: NSObject, NSWindowDelegate {
    private let settings: Settings
    private let portrait: () -> CGImage?
    private var window: NSWindow?
    /// Who had the keys before the window opened.
    private var previous: NSRunningApplication?

    /// - Parameter portrait: Makes a picture of her when the window opens.
    init(settings: Settings, portrait: @escaping () -> CGImage?) {
        self.settings = settings
        self.portrait = portrait
    }

    /// Opens the window, or brings it to the front.
    func show() {
        if let front = NSWorkspace.shared.frontmostApplication, front != .current { previous = front }
        let window = window ?? make()
        self.window = window
        NSApp.activate(ignoringOtherApps: true)  // the app has no Dock icon, so nobody else brings it forward
        window.makeKeyAndOrderFront(nil)
    }

    func windowWillClose(_ notification: Notification) {
        window = nil
        // Without a window the app would go on taking the keys, and ⌘Q would end it.
        if NSApp.isActive, let previous {
            NSApp.yieldActivation(to: previous)
            previous.activate()
        }
        previous = nil
    }

    private func make() -> NSWindow {
        let tabs = NSTabViewController()
        tabs.tabStyle = .toolbar
        tabs.addTabViewItem(tab("Timer", "timer", TimerPane(settings: settings)))
        tabs.addTabViewItem(
            tab("Character", "figure.stand", CharacterPane(settings: settings, portrait: portrait())))
        tabs.addTabViewItem(tab("General", "gearshape", GeneralPane(settings: settings)))
        let window = NSWindow(contentViewController: tabs)
        window.styleMask = [.titled, .closable]
        window.toolbarStyle = .preference
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.center()
        return window
    }

    private func tab(_ title: String, _ symbol: String, _ pane: some View) -> NSTabViewItem {
        let controller = NSHostingController(rootView: pane)
        controller.sizingOptions = .preferredContentSize
        controller.title = title  // the window takes it over
        let item = NSTabViewItem(viewController: controller)
        item.label = title
        item.image = NSImage(systemSymbolName: symbol, accessibilityDescription: nil)
        return item
    }
}

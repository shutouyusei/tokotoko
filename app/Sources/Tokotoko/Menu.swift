import AppKit

/// The menu in the menu bar: what is wanted often. Everything else is in the settings window.
@MainActor
final class Menu: NSObject, NSMenuDelegate {
    private let companion: Companion
    private let keeper: Keeper
    private let settings: Settings
    private let openSettings: () -> Void
    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)

    init(
        for companion: Companion, kept keeper: Keeper, settings: Settings, openSettings: @escaping () -> Void
    ) {
        self.companion = companion
        self.keeper = keeper
        self.settings = settings
        self.openSettings = openSettings
        super.init()
        item.button?.image = NSImage(systemSymbolName: "figure.walk", accessibilityDescription: "Tokotoko")
        let menu = NSMenu()
        menu.autoenablesItems = false
        menu.delegate = self
        item.menu = menu
    }

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        if settings.presence == .timer { addTimer(to: menu) }
        if companion.isOut {
            add(companion.isSitting ? "歩かせる" : "座らせる", #selector(toggleSeat), to: menu)
            add("手を振る", #selector(wave), to: menu)
            add("のぞきに来る", #selector(peek), to: menu)
            menu.addItem(.separator())
        }
        addPresences(to: menu)
        add("設定…", #selector(showSettings), to: menu, key: ",")
        menu.addItem(.separator())
        menu.addItem(withTitle: "Tokotokoを終了", action: #selector(NSApplication.terminate), keyEquivalent: "q")
    }

    private func addTimer(to menu: NSMenu) {
        let isResting = keeper.rhythm.isResting
        let minutes = Int((keeper.rhythm.left / 60).rounded(.up))
        add(isResting ? "休憩中　あと\(minutes)分" : "次の休憩まで　あと\(minutes)分", nil, to: menu).isEnabled = false
        if isResting {
            add("作業に戻る", #selector(work), to: menu)
        } else {
            add("いま休憩する", #selector(rest), to: menu)
        }
        menu.addItem(.separator())
    }

    private func addPresences(to menu: NSMenu) {
        let list = NSMenu()
        for presence in Presence.allCases {
            let entry = add(presence.title, #selector(choosePresence), to: list)
            entry.representedObject = presence.rawValue
            entry.state = presence == settings.presence ? .on : .off
        }
        menu.addItem(withTitle: "出方", action: nil, keyEquivalent: "").submenu = list
    }

    @discardableResult
    private func add(_ title: String, _ action: Selector?, to menu: NSMenu, key: String = "") -> NSMenuItem {
        let entry = menu.addItem(withTitle: title, action: action, keyEquivalent: key)
        entry.target = self
        return entry
    }

    @objc private func work() { keeper.turnNow(toRest: false) }
    @objc private func rest() { keeper.turnNow(toRest: true) }
    @objc private func toggleSeat() { companion.toggleSeat() }
    @objc private func wave() { companion.wave() }
    @objc private func peek() { companion.peek() }
    @objc private func showSettings() { openSettings() }

    @objc private func choosePresence(_ sender: NSMenuItem) {
        guard let presence = (sender.representedObject as? String).flatMap(Presence.init) else { return }
        settings.presence = presence
    }
}

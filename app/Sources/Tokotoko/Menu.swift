import AppKit

/// The menu in the menu bar.
@MainActor
final class Menu: NSObject, NSMenuDelegate {
    private static let presences: [(String, Presence)] = [
        ("タイマー（休憩の時間に来る）", .timer), ("いつもいる", .always), ("オフ", .never),
    ]
    private static let works = [15.0, 25, 45, 60]
    private static let rests = [3.0, 5, 10, 15]
    private static let sizes = [("小", 0.75), ("中", 1.0), ("大", 1.3)]

    private let keeper: Keeper
    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)

    private var companion: Companion { keeper.companion }
    private var settings: Settings { keeper.settings }

    init(for keeper: Keeper) {
        self.keeper = keeper
        super.init()
        item.button?.image = NSImage(systemSymbolName: "figure.walk", accessibilityDescription: "Tokotoko")
        let menu = NSMenu()
        menu.delegate = self
        item.menu = menu
    }

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        menu.autoenablesItems = false
        if keeper.presence == .timer { addTimer(to: menu) }
        let isOut = companion.isOut
        add(companion.isSitting && isOut ? "歩かせる" : "座らせる", #selector(toggleSeat), to: menu, isOn: isOut)
        add("手を振る", #selector(wave), to: menu, isOn: isOut)
        add("のぞきに来る", #selector(peek), to: menu, isOn: isOut)
        menu.addItem(.separator())
        addChoices(
            "出方", Self.presences.map { ($0.0, $0.1 == keeper.presence) }, #selector(choosePresence), to: menu)
        addChoices(
            "作業の長さ", Self.works.map { ("\(Int($0))分", $0 == settings.work) }, #selector(chooseWork), to: menu)
        addChoices(
            "休憩の長さ", Self.rests.map { ("\(Int($0))分", $0 == settings.rest) }, #selector(chooseRest), to: menu)
        addChoices("大きさ", Self.sizes.map { ($0.0, $0.1 == settings.size) }, #selector(chooseSize), to: menu)
        menu.addItem(.separator())
        menu.addItem(withTitle: "Tokotokoを終了", action: #selector(NSApplication.terminate), keyEquivalent: "q")
    }

    private func addTimer(to menu: NSMenu) {
        let isResting = keeper.rhythm.isResting
        let minutes = Int((keeper.rhythm.left / 60).rounded(.up))
        add(isResting ? "休憩中　あと\(minutes)分" : "次の休憩まで　あと\(minutes)分", nil, to: menu, isOn: false)
        add(
            isResting ? "作業に戻る" : "いま休憩する", isResting ? #selector(work) : #selector(rest), to: menu,
            isOn: true)
        menu.addItem(.separator())
    }

    private func addChoices(
        _ title: String, _ choices: [(title: String, isChosen: Bool)], _ action: Selector, to menu: NSMenu
    ) {
        let list = NSMenu()
        list.autoenablesItems = false
        for (index, choice) in choices.enumerated() {
            let entry = add(choice.title, action, to: list, isOn: true)
            entry.tag = index
            entry.state = choice.isChosen ? .on : .off
        }
        menu.addItem(withTitle: title, action: nil, keyEquivalent: "").submenu = list
    }

    @discardableResult
    private func add(_ title: String, _ action: Selector?, to menu: NSMenu, isOn: Bool) -> NSMenuItem {
        let entry = menu.addItem(withTitle: title, action: action, keyEquivalent: "")
        entry.target = self
        entry.isEnabled = isOn
        return entry
    }

    @objc private func work() { keeper.turnNow(toRest: false) }
    @objc private func rest() { keeper.turnNow(toRest: true) }
    @objc private func toggleSeat() { companion.toggleSeat() }
    @objc private func wave() { companion.wave() }
    @objc private func peek() { companion.peek() }

    @objc private func choosePresence(_ sender: NSMenuItem) {
        keeper.presence = Self.presences[sender.tag].1
    }

    @objc private func chooseWork(_ sender: NSMenuItem) {
        settings.work = Self.works[sender.tag]
        keeper.changePlan()
    }

    @objc private func chooseRest(_ sender: NSMenuItem) {
        settings.rest = Self.rests[sender.tag]
        keeper.changePlan()
    }

    @objc private func chooseSize(_ sender: NSMenuItem) {
        settings.size = Self.sizes[sender.tag].1
        companion.size = settings.size
    }
}

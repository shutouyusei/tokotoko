import Foundation
import Observation

/// When she is there.
enum Presence: String, CaseIterable {
    /// She comes when it is time to rest.
    case timer
    case always
    case never

    var title: String {
        switch self {
        case .timer: "Timer"
        case .always: "Always"
        case .never: "Off"
        }
    }
}

/// What the user chose; it is kept between starts.
///
/// Whoever changes something only sets it here: `onChange` tells the keeper, who sees to the rest.
@MainActor
@Observable
final class Settings {
    private enum Key: String {
        case presence, work, rest, size, hasStarted, awaitsLogin
    }

    var presence: Presence { didSet { keep(presence.rawValue, as: .presence) } }
    /// Minutes of work before she comes.
    var work: Double { didSet { keep(work, as: .work) } }
    /// Minutes of rest before she goes.
    var rest: Double { didSet { keep(rest, as: .rest) } }
    /// How large she is drawn; 1 is the usual size.
    var size: Double { didSet { keep(size, as: .size) } }

    @ObservationIgnored var onChange: () -> Void = {}
    @ObservationIgnored private let store: UserDefaults

    init(store: UserDefaults = .standard) {
        func number(_ key: Key, or usual: Double) -> Double {
            let kept = store.double(forKey: key.rawValue)
            return kept > 0 ? kept : usual
        }
        self.store = store
        presence = store.string(forKey: Key.presence.rawValue).flatMap(Presence.init) ?? .timer
        work = number(.work, or: 25)
        rest = number(.rest, or: 5)
        size = number(.size, or: 1)
    }

    /// Whether the app has never been started here before; true only once.
    func isFirstStart() -> Bool {
        guard !store.bool(forKey: Key.hasStarted.rawValue) else { return false }
        store.set(true, forKey: Key.hasStarted.rawValue)
        awaitsLogin = true
        return true
    }

    /// Whether the app is still to be added to the login items of its own accord.
    var awaitsLogin: Bool {
        get { store.bool(forKey: Key.awaitsLogin.rawValue) }
        set { store.set(newValue, forKey: Key.awaitsLogin.rawValue) }
    }

    private func keep(_ value: Any, as key: Key) {
        store.set(value, forKey: key.rawValue)
        onChange()
    }
}

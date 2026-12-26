import Foundation

/// When she is there.
enum Presence: String, CaseIterable {
    /// She comes when it is time to rest.
    case timer
    case always
    case never
}

/// What the user chose; it is kept between starts.
@MainActor
final class Settings {
    private enum Key: String {
        case presence, work, rest, size
    }

    private let store: UserDefaults

    init(store: UserDefaults = .standard) {
        self.store = store
    }

    var presence: Presence {
        get { store.string(forKey: Key.presence.rawValue).flatMap(Presence.init) ?? .timer }
        set { store.set(newValue.rawValue, forKey: Key.presence.rawValue) }
    }

    /// Minutes of work before she comes.
    var work: Double {
        get { number(.work, or: 25) }
        set { store.set(newValue, forKey: Key.work.rawValue) }
    }

    /// Minutes of rest before she goes.
    var rest: Double {
        get { number(.rest, or: 5) }
        set { store.set(newValue, forKey: Key.rest.rawValue) }
    }

    /// How large she is drawn; 1 is the usual size.
    var size: Double {
        get { number(.size, or: 1) }
        set { store.set(newValue, forKey: Key.size.rawValue) }
    }

    private func number(_ key: Key, or usual: Double) -> Double {
        let kept = store.double(forKey: key.rawValue)
        return kept > 0 ? kept : usual
    }
}

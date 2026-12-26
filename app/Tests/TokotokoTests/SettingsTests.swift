import Foundation
import Testing

@testable import Tokotoko

/// Settings that no one has chosen anything in yet.
func emptyStore() -> UserDefaults {
    // As a path, it stays out of the folder with everyone's preferences.
    let file = FileManager.default.temporaryDirectory.appendingPathComponent("tokotoko-\(UUID().uuidString)")
    return UserDefaults(suiteName: file.path)!
}

@MainActor
struct SettingsTests {
    @Test func startsWithTheUsual() {
        let settings = Settings(store: emptyStore())
        #expect(settings.presence == .timer)
        #expect(settings.work == 25)
        #expect(settings.rest == 5)
        #expect(settings.size == 1)
    }

    @Test func remembersWhatWasChosen() {
        let store = emptyStore()
        let settings = Settings(store: store)
        settings.presence = .always
        settings.work = 45
        settings.rest = 10
        settings.size = 0.75
        let again = Settings(store: store)
        #expect(again.presence == .always)
        #expect(again.work == 45)
        #expect(again.rest == 10)
        #expect(again.size == 0.75)
    }

    @Test func passesOverWhatMakesNoSense() {
        let store = emptyStore()
        store.set("sometimes", forKey: "presence")
        store.set(-3, forKey: "work")
        store.set("long", forKey: "rest")
        let settings = Settings(store: store)
        #expect(settings.presence == .timer)
        #expect(settings.work == 25)
        #expect(settings.rest == 5)
    }

    @Test func startsForTheFirstTimeOnlyOnce() {
        let store = emptyStore()
        #expect(Settings(store: store).isFirstStart())
        #expect(!Settings(store: store).isFirstStart())
    }

    @Test func tellsWhenSomethingChanges() {
        let settings = Settings(store: emptyStore())
        var news = 0
        settings.onChange = { news += 1 }
        settings.work = 45
        settings.presence = .never
        #expect(news == 2)
    }
}

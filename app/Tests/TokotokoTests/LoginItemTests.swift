import Foundation
import Testing

@testable import Tokotoko

@MainActor
struct LoginItemTests {
    private final class Log {
        var count = 0
    }

    private let log = Log()
    private let store = emptyStore()

    /// Starts the app once, as the delegate does, and returns its settings.
    @discardableResult
    private func start(at path: String = "/Applications/Tokotoko.app", fails: Bool = false) -> Settings {
        let settings = Settings(store: store)
        _ = settings.isFirstStart()
        LoginItem(place: URL(fileURLWithPath: path)) { [log] in
            if fails { throw CocoaError(.featureUnsupported) }
            log.count += 1
        }.addOnce(as: settings)
        return settings
    }

    @Test func isAddedAtTheFirstStartOnly() {
        for _ in 0..<3 { start() }
        #expect(log.count == 1)
    }

    @Test func leavesThoseAloneWhoHadTheAppBefore() {
        store.set(true, forKey: "hasStarted")  // all that version 0.1 kept
        start()
        #expect(log.count == 0)
    }

    @Test func waitsUntilTheAppHasALastingPlace() {
        start(at: "/private/var/folders/x/T/AppTranslocation/1-2/d/Tokotoko.app")
        #expect(log.count == 0)
        start()
        #expect(log.count == 1)
    }

    @Test func triesAgainAfterAFault() {
        start(fails: true)
        start()
        #expect(log.count == 1)
    }

    @Test func doesNotOverruleTheUser() {
        start(fails: true).awaitsLogin = false  // as the switch in the settings does
        start()
        #expect(log.count == 0)
    }
}

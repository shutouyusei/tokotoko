import Foundation
import OSLog
import ServiceManagement

/// Has the app open at login from the first start on, unless the user decides otherwise.
@MainActor
struct LoginItem {
    private static let log = Logger(subsystem: "Tokotoko", category: "login")

    /// Where the app is.
    var place = Bundle.main.bundleURL
    var register: () throws -> Void = { try SMAppService.mainApp.register() }

    /// Adds the app to the login items if that is still to be done; after it has worked once, it is left to the user.
    func addOnce(as settings: Settings) {
        guard settings.awaitsLogin, !isPassing else { return }
        do {
            try register()
            settings.awaitsLogin = false
        } catch {
            Self.log.error("cannot open at login, trying again at the next start: \(error)")
        }
    }

    /// macOS runs an app that was not moved after its download from a place that is gone afterwards.
    private var isPassing: Bool {
        place.pathComponents.contains("AppTranslocation")
    }
}

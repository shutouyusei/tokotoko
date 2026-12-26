import AppKit
import Life

/// Decides when she comes and goes, as the settings say.
@MainActor
final class Keeper {
    /// Seconds between looks at the clock. Nothing else runs while she is away.
    private static let step = 5.0

    let companion: Companion
    let settings: Settings
    private(set) var rhythm: Rhythm
    private let clock = ContinuousClock()  // goes on while the computer sleeps
    private var last: ContinuousClock.Instant
    private var timer: Timer?
    /// Keeps the system from slowing the timer down while no window is open.
    private var activity: (any NSObjectProtocol)?

    init(companion: Companion, settings: Settings) {
        self.companion = companion
        self.settings = settings
        rhythm = Rhythm(plan: Self.plan(settings))
        last = clock.now
        companion.size = settings.size
        start()
    }

    var presence: Presence {
        get { settings.presence }
        set {
            guard newValue != settings.presence else { return }
            settings.presence = newValue
            start()
        }
    }

    /// Takes over the lengths of work and rest from the settings; the time spent so far still counts.
    func changePlan() {
        rhythm.plan = Self.plan(settings)
    }

    /// Rests now, or goes back to work now; does nothing if the time for it has come by itself.
    func turnNow(toRest wantsRest: Bool) {
        guard rhythm.isResting != wantsRest else { return }
        last = clock.now
        follow(rhythm.turn())
    }

    private static func plan(_ settings: Settings) -> Rhythm.Plan {
        Rhythm.Plan(work: settings.work * 60, rest: settings.rest * 60)
    }

    private func start() {
        timer?.invalidate()
        timer = nil
        activity.map(ProcessInfo.processInfo.endActivity)
        activity = nil
        switch settings.presence {
        case .timer:
            rhythm = Rhythm(plan: Self.plan(settings))
            last = clock.now
            companion.leave()
            activity = ProcessInfo.processInfo.beginActivity(
                options: .userInitiatedAllowingIdleSystemSleep, reason: "counts the time until the next rest")
            let timer = Timer(timeInterval: Self.step, repeats: true) { [weak self] _ in
                MainActor.assumeIsolated { self?.look() }
            }
            timer.tolerance = Self.step / 5
            RunLoop.main.add(timer, forMode: .common)
            self.timer = timer
        case .always:
            companion.come(in: .company)
        case .never:
            companion.vanish()
        }
    }

    private func look() {
        let now = clock.now
        let seconds = (now - last) / .seconds(1)
        last = now
        let isDark = CGDisplayIsAsleep(CGMainDisplayID()) != 0
        if let turn = rhythm.pass(seconds, isAway: isDark) { follow(turn) }
    }

    private func follow(_ turn: Rhythm.Turn) {
        switch turn {
        case .restBegins: companion.come(in: .call)
        case .restEnds: companion.leave()
        }
    }
}

import AppKit
import Life

/// Who the keeper calls and sends home.
@MainActor
protocol Visitor: AnyObject {
    /// How large she is drawn; 1 is the usual size.
    var size: Double { get set }
    /// Walks in; if she is there already she only changes her mood.
    func come(in mood: Mind.Mood)
    /// Waves and walks off.
    func leave()
    /// Is gone at once.
    func vanish()
}

/// Decides when she comes and goes, as the settings say.
@MainActor
final class Keeper {
    private(set) var rhythm: Rhythm
    private let visitor: any Visitor
    private let settings: Settings
    /// Seconds between looks at the clock. Nothing else runs while she is away.
    private let step: Double
    private let isDark: () -> Bool
    /// The setting that is being followed.
    private var presence: Presence?
    private let clock = ContinuousClock()  // goes on while the computer sleeps
    private var last: ContinuousClock.Instant
    private var timer: Timer?
    /// Keeps the system from slowing the timer down while no window is open.
    private var activity: (any NSObjectProtocol)?

    init(
        for visitor: any Visitor, settings: Settings, step: Double = 5,
        isDark: @escaping () -> Bool = { Senses.isDark }
    ) {
        self.visitor = visitor
        self.settings = settings
        self.step = step
        self.isDark = isDark
        rhythm = Rhythm(plan: Self.plan(settings))
        last = clock.now
        settings.onChange = { [weak self] in self?.obey() }
        obey()
    }

    /// Rests now, or goes back to work now; does nothing if the time for it has come by itself.
    func turnNow(toRest wantsRest: Bool) {
        guard presence == .timer, rhythm.isResting != wantsRest else { return }
        last = clock.now
        follow(rhythm.turn())
    }

    /// Lets time pass, and calls her or sends her home when a turn has come.
    func pass(_ seconds: Double, isDark: Bool) {
        if let turn = rhythm.pass(seconds, isAway: isDark) { follow(turn) }
    }

    /// Does what the settings say; what has not changed goes on undisturbed.
    private func obey() {
        if visitor.size != settings.size { visitor.size = settings.size }
        rhythm.plan = Self.plan(settings)  // the time spent so far still counts
        guard presence != settings.presence else { return }
        presence = settings.presence
        stopCounting()
        switch settings.presence {
        case .timer:
            startCounting()
            visitor.leave()
        case .always:
            visitor.come(in: .company)
        case .never:
            visitor.vanish()
        }
    }

    private static func plan(_ settings: Settings) -> Rhythm.Plan {
        Rhythm.Plan(work: settings.work * 60, rest: settings.rest * 60)
    }

    private func startCounting() {
        rhythm = Rhythm(plan: Self.plan(settings))
        last = clock.now
        activity = ProcessInfo.processInfo.beginActivity(
            options: .userInitiatedAllowingIdleSystemSleep, reason: "counts the time until the next rest")
        let timer = Timer(timeInterval: step, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { self?.look() }
        }
        timer.tolerance = step / 5
        RunLoop.main.add(timer, forMode: .common)
        self.timer = timer
    }

    private func stopCounting() {
        timer?.invalidate()
        activity.map(ProcessInfo.processInfo.endActivity)
        (timer, activity) = (nil, nil)
    }

    private func look() {
        let now = clock.now
        let seconds = (now - last) / .seconds(1)
        last = now
        pass(seconds, isDark: isDark())
    }

    private func follow(_ turn: Rhythm.Turn) {
        switch turn {
        case .restBegins: visitor.come(in: .call)
        case .restEnds: visitor.leave()
        }
    }
}

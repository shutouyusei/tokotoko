import Foundation
import Life
import Testing

@testable import Tokotoko

/// Remembers what was asked of her.
@MainActor
private final class Guest: Visitor {
    enum Order: Equatable {
        case come(Mind.Mood)
        case leave, vanish
    }

    var orders: [Order] = []
    var size = 1.0

    func come(in mood: Mind.Mood) { orders.append(.come(mood)) }
    func leave() { orders.append(.leave) }
    func vanish() { orders.append(.vanish) }
}

@MainActor
struct KeeperTests {
    private let guest = Guest()
    private let settings = Settings(store: emptyStore())

    private func keeper(when presence: Presence) -> Keeper {
        settings.presence = presence
        let keeper = Keeper(for: guest, settings: settings)
        guest.orders = []
        return keeper
    }

    private func pass(_ minutes: Double, with keeper: Keeper) {
        for _ in 0..<Int(minutes * 12) { keeper.pass(5, isDark: false) }
    }

    @Test func callsAndSendsHomeByTurns() {
        let keeper = keeper(when: .timer)
        pass(24, with: keeper)
        #expect(guest.orders.isEmpty)
        pass(1, with: keeper)
        #expect(guest.orders == [.come(.call)])
        pass(5, with: keeper)
        #expect(guest.orders == [.come(.call), .leave])
    }

    @Test func doesAtOnceWhatIsChosen() {
        let keeper = keeper(when: .timer)
        settings.presence = .always
        settings.presence = .never
        settings.presence = .timer
        #expect(guest.orders == [.come(.company), .vanish, .leave])
        withExtendedLifetime(keeper) {}
    }

    @Test func startsCountingAnewWhenTheTimerIsChosen() {
        let keeper = keeper(when: .timer)
        pass(20, with: keeper)
        settings.presence = .always
        settings.presence = .timer
        #expect(keeper.rhythm.left == 25 * 60)
    }

    @Test func keepsTheTimeSpentWhenOnlyTheLengthChanges() {
        let keeper = keeper(when: .timer)
        pass(20, with: keeper)
        settings.work = 60
        #expect(keeper.rhythm.left == 40 * 60)
        #expect(guest.orders.isEmpty)
    }

    @Test func followsAnotherLengthOfTheRestThatIsRunning() {
        let keeper = keeper(when: .timer)
        pass(27, with: keeper)
        settings.rest = 10
        #expect(keeper.rhythm.left == 8 * 60)
        #expect(guest.orders == [.come(.call)])
    }

    @Test func startsWithTheSizeThatWasKept() {
        settings.size = 1.3
        _ = keeper(when: .timer)
        #expect(guest.size == 1.3)
    }

    @Test func looksAtTheClockOnlyWhileItCounts() {
        settings.work = 0.05 / 60
        settings.rest = 0.05 / 60
        let keeper = Keeper(for: guest, settings: settings, step: 0.01, isDark: { false })
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 1))
        #expect(guest.orders.starts(with: [.leave, .come(.call), .leave, .come(.call)]))
        settings.presence = .never
        guest.orders = []
        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.3))
        #expect(guest.orders.isEmpty)
        withExtendedLifetime(keeper) {}
    }

    @Test func passesTheSizeOn() {
        let keeper = keeper(when: .always)
        settings.size = 1.3
        #expect(guest.size == 1.3)
        #expect(guest.orders.isEmpty)
        withExtendedLifetime(keeper) {}
    }

    @Test func turnsOnlyToTheOtherPhase() {
        let keeper = keeper(when: .timer)
        keeper.turnNow(toRest: false)
        #expect(guest.orders.isEmpty)
        keeper.turnNow(toRest: true)
        keeper.turnNow(toRest: true)
        #expect(guest.orders == [.come(.call)])
        keeper.turnNow(toRest: false)
        #expect(guest.orders == [.come(.call), .leave])
    }

    @Test(arguments: [Presence.always, .never]) func doesNotTurnWithoutTheTimer(presence: Presence) {
        keeper(when: presence).turnNow(toRest: true)
        #expect(guest.orders.isEmpty)
    }
}

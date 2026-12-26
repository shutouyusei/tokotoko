import Testing

@testable import Life

struct RhythmTests {
    private var rhythm = Rhythm(plan: Rhythm.Plan(work: 25 * 60, rest: 5 * 60))

    /// Lets minutes pass in steps of five seconds; returns the turns and the minutes they came at.
    private mutating func pass(_ minutes: Double, isAway: Bool = false) -> [(turn: Rhythm.Turn, at: Double)] {
        var turns: [(Rhythm.Turn, Double)] = []
        for step in 1...Int(minutes * 12) {
            if let turn = rhythm.pass(5, isAway: isAway) { turns.append((turn, Double(step) / 12)) }
        }
        return turns
    }

    @Test mutating func takesTurns() {
        let turns = pass(90)
        #expect(turns.map(\.at) == [25, 30, 55, 60, 85, 90])
        #expect(
            turns.map(\.turn) == [.restBegins, .restEnds, .restBegins, .restEnds, .restBegins, .restEnds])
    }

    @Test mutating func startsAnewAfterALongAbsence() {
        _ = pass(20)
        #expect(pass(6, isAway: true).isEmpty)
        #expect(rhythm.left == 25 * 60)
        #expect(pass(30).first?.at == 25)
    }

    @Test mutating func goesOnAfterAShortAbsence() {
        _ = pass(20)
        #expect(pass(2, isAway: true).isEmpty)
        #expect(pass(10).first?.at == 5)
    }

    @Test mutating func addsUpTheDarkAndTheSleepAfterIt() {
        _ = pass(20)
        _ = pass(2, isAway: true)
        #expect(rhythm.pass(4 * 60, isAway: false) == nil)
        #expect(rhythm.left == 25 * 60)
    }

    @Test mutating func doesNotCountAShortSleepAsWork() {
        _ = pass(20)
        #expect(rhythm.pass(4 * 60, isAway: false) == nil)
        #expect(rhythm.left == 5 * 60)
    }

    @Test mutating func startsAnewWhenTheComputerSlept() {
        _ = pass(20)
        #expect(rhythm.pass(3600, isAway: false) == nil)
        #expect(rhythm.left == 25 * 60)
    }

    @Test mutating func endsTheRestWhileNobodyIsThere() {
        _ = pass(25)
        #expect(rhythm.isResting)
        #expect(rhythm.pass(3600, isAway: false) == .restEnds)
    }

    @Test mutating func turnsWhenAsked() {
        _ = pass(3)
        #expect(rhythm.turn() == .restBegins)
        #expect(rhythm.left == 5 * 60)
        #expect(rhythm.turn() == .restEnds)
        #expect(rhythm.left == 25 * 60)
    }

    @Test mutating func followsAChangedPlan() {
        _ = pass(20)
        rhythm.plan.work = 15 * 60
        #expect(rhythm.left == 0)
        #expect(rhythm.pass(5, isAway: false) == .restBegins)
    }
}

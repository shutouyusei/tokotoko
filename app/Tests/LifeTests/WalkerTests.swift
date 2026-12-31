import CoreGraphics
import Testing

@testable import Life

/// Motions with the lengths and the speed of the real ones.
func sampleClips() throws -> Clips {
    func still(_ frames: Int, loop: Bool = false) -> Clip {
        Clip(loop: loop, ahead: Array(repeating: 0, count: frames))
    }
    func moving(_ frames: Int, _ ground: Double, loop: Bool = false) -> Clip {
        Clip(loop: loop, ahead: Array(repeating: ground / Double(frames), count: frames))
    }
    return try Clips([
        "idle": still(120, loop: true), "seated": still(120, loop: true),
        "walk": moving(24, 0.862, loop: true),
        "walk_start": moving(10, 0.147), "walk_stop": moving(15, 0.286), "sit_down": still(55),
        "stand_up": still(55),
        "dangle": still(48, loop: true), "land": still(31),
        "peek": still(121), "wave": still(91),
        "knock": still(103), "beckon": still(97),
    ])
}

let sampleGround = Ground(screen: CGSize(width: 1470, height: 956), top: 33, bottom: 80)

struct WalkerTests {
    private let ground = sampleGround
    private var walker: Walker

    init() throws {
        walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
    }

    /// Runs until she is free or sits, and returns the motions on the way.
    private mutating func run(frames: Int = 3000) -> [Motion] {
        var seen = [walker.motion]
        for _ in 0..<frames {
            walker.tick(on: ground)
            if seen.last != walker.motion { seen.append(walker.motion) }
            if walker.isFree || walker.motion == .seated { break }
        }
        return seen
    }

    @Test(arguments: [Place(x: 6, z: 20), Place(x: -5, z: 10), Place(x: 0.5, z: 28)])
    mutating func walksToAGoalAndFacesTheFront(goal: Place) {
        walker.ask(nil, at: goal)
        #expect(run() == [.walkStart, .walk, .walkStop, .idle])
        #expect(walker.place.distance(to: goal) < 1)
        #expect(walker.turn == 0)
    }

    @Test(arguments: 0..<24) mutating func neverTurnsWithAJerk(hour: Int) {
        let angle = Double(hour) * .pi / 12
        walker.move(to: Place(x: 0, z: 20))
        walker.ask(nil, at: Place(x: 7 * sin(angle), z: 20 + 7 * cos(angle)))
        var most = 0.0
        for _ in 0..<1200 {
            let turn = walker.turn
            walker.tick(on: ground)
            most = max(most, abs((walker.turn - turn).remainder(dividingBy: 360)))
        }
        #expect(walker.isFree)
        #expect(most < 20)
    }

    @Test mutating func walksSlowerIntoTheSlopeThanOnTheFloor() {
        #expect(ground.gain(at: ground.front - 1) == 1)
        #expect((0.5..<0.95).contains(ground.gain(at: ground.front + 1)))
    }

    @Test(arguments: [(Walker.Act.peek, Motion.peek), (.knock, .knock), (.beckon, .beckon)])
    mutating func callsForAttentionWhenSheArrives(act: Walker.Act, motion: Motion) {
        walker.ask(act, at: Place(x: 0, z: ground.peek))
        #expect(walker.nudge == act)
        #expect(run() == [.walkStart, .walk, .walkStop, motion, .idle])
        #expect(walker.place.distance(to: Place(x: 0, z: ground.peek)) < 1.5)
    }

    @Test(arguments: Walker.Act.nudges)
    mutating func doesNotCallFromADistanceAfterTurningBack(act: Walker.Act) {
        walker.ask(act, at: Place(x: 0, z: ground.peek))
        for _ in 0..<40 { walker.tick(on: ground) }
        walker.ask(nil, at: Place(x: 6, z: 20))
        walker.hold(at: Place(x: 1, z: 12))
        walker.release()
        for _ in 0..<60 {
            walker.tick(on: ground)
            #expect(!walker.isNudging)
        }
    }

    @Test mutating func sitsAfterTheStepSheIsIn() {
        walker.ask(nil, at: Place(x: 8, z: 25))
        for _ in 0..<60 { walker.tick(on: ground) }
        walker.ask(.sit)
        for _ in 0..<150 where walker.motion != .seated {
            #expect(walker.willSit)
            walker.tick(on: ground)
        }
        #expect(walker.motion == .seated)
        #expect(walker.isSitting)
        let place = walker.place
        for _ in 0..<9000 { walker.tick(on: ground) }
        #expect(walker.place == place)
        #expect(walker.motion == .seated)
    }

    @Test mutating func standsUpBeforeSheWalks() {
        walker.ask(.sit)
        _ = run()
        walker.ask(nil, at: Place(x: 5, z: 18))
        #expect(run().prefix(2) == [.standUp, .walkStart])
    }

    @Test mutating func standsUpWhenAskedForNothing() {
        walker.ask(.sit)
        _ = run()
        walker.ask(nil)
        #expect(!walker.willSit)
        #expect(run() == [.standUp, .idle])
    }

    @Test mutating func staysInTheHandAndGoesOnFromThere() {
        walker.ask(nil, at: Place(x: 8, z: 25))
        for _ in 0..<60 { walker.tick(on: ground) }
        let hand = Place(x: -3, z: 12)
        walker.hold(at: hand)
        for _ in 0..<300 { walker.tick(on: ground) }
        #expect(walker.place == hand)
        #expect(walker.motion == .dangle)
        #expect(!walker.isFree)
        walker.release()
        #expect(run() == [.dangle, .land, .idle])
        #expect(walker.isFree)
        #expect(walker.place == hand)
    }

    @Test mutating func sitsDownAgainAfterTheHand() {
        walker.ask(.sit)
        _ = run()
        let hand = Place(x: 2, z: 11)
        walker.hold(at: hand)
        for _ in 0..<200 { walker.tick(on: ground) }
        #expect(walker.willSit)
        #expect(!walker.isSitting)
        walker.release()
        #expect(run() == [.dangle, .land, .idle, .sitDown, .seated] || walker.motion == .seated)
        #expect(walker.motion == .seated)
        #expect(walker.place == hand)
    }

    @Test(arguments: [0, 3, 30, 56]) mutating func sitsDownWhenLetGoIfAskedBefore(frames: Int) {
        walker.ask(nil, at: Place(x: 8, z: 25))
        for _ in 0..<40 { walker.tick(on: ground) }
        walker.ask(.sit)
        for _ in 0..<frames { walker.tick(on: ground) }
        walker.hold(at: Place(x: 1, z: 12))
        for _ in 0..<200 { walker.tick(on: ground) }
        #expect(walker.willSit)
        #expect(walker.motion == .dangle)
        walker.release()
        for _ in 0..<100 where walker.motion != .seated { walker.tick(on: ground) }
        #expect(walker.motion == .seated)
    }

    @Test mutating func wavesAfterADragButDoesNotCallForAttention() {
        let cases = [(Walker.Act.wave, Motion.wave)] + Walker.Act.nudges.map { ($0, .idle) }
        for (act, motion) in cases {
            walker.ask(act, at: Place(x: 4, z: 20))
            for _ in 0..<40 { walker.tick(on: ground) }
            walker.hold(at: Place(x: 1, z: 12))
            walker.release()
            #expect(run().contains(.wave) == (motion == .wave))
            #expect(walker.isFree)
        }
    }

    @Test mutating func staysPutInTheHandWhateverSheDoes() {
        let hand = Place(x: 1, z: 12)
        for act in [Walker.Act.wave, .sit, .peek] {
            walker.ask(act)
            for _ in 0..<20 { walker.tick(on: ground) }
            walker.hold(at: hand)
            for _ in 0..<400 { walker.tick(on: ground) }
            #expect(walker.place == hand)
            walker.release()
            walker.ask(nil)
            _ = run()
            #expect(walker.isFree)
        }
    }

    @Test(arguments: 0..<30) mutating func danglesAtOnceWhateverSheDoes(moment: Int) {
        for act in [Walker.Act.wave, .sit, .peek] {
            walker.ask(act, at: Place(x: 2, z: 16))
            for _ in 0..<moment * 10 { walker.tick(on: ground) }
            walker.hold(at: Place(x: 1, z: 12), lift: 0.3)
            #expect(walker.motion == .dangle)
            #expect(walker.turn == 0)
            walker.release()
            walker.ask(nil)
            _ = run()
        }
    }

    @Test mutating func fallsFasterAndFasterAndCanBeCaughtAgain() {
        walker.hold(at: Place(x: 1, z: 12), lift: 0.35)
        walker.tick(on: ground)
        #expect(walker.lift == 0.35)
        walker.release()
        var falls: [Double] = []
        while walker.motion == .dangle, falls.count < 60 {
            let lift = walker.lift
            walker.tick(on: ground)
            falls.append(lift - walker.lift)
        }
        #expect((4...10).contains(falls.count))
        #expect(zip(falls.dropLast(), falls.dropLast().dropFirst()).allSatisfy { $0 < $1 })
        #expect(walker.motion == .land)
        #expect(walker.lift == 0)
        for _ in 0..<5 { walker.tick(on: ground) }
        walker.hold(at: Place(x: 1, z: 12), lift: 0.35)
        #expect(walker.motion == .dangle)
    }

    @Test mutating func standsAfterTheHandIfSheIsAskedTo() {
        walker.ask(.sit)
        _ = run()
        walker.hold(at: Place(x: 1, z: 12))
        walker.ask(nil)
        #expect(!walker.willSit)
        walker.release()
        #expect(run().last == .idle)
        #expect(walker.isFree)
    }

    @Test(arguments: 0..<60) mutating func sitsWithinReachWhenAskedOnTheWayToPeek(moment: Int) {
        walker.ask(.peek, at: Place(x: 0, z: ground.peek))
        for _ in 0..<moment * 10 { walker.tick(on: ground) }
        walker.sit(on: ground)
        for _ in 0..<1500 where walker.motion != .seated { walker.tick(on: ground) }
        #expect(walker.motion == .seated)
        #expect(walker.place.z > ground.front - 1.5)
    }

    @Test mutating func knowsThatItWasGoingToPeek() {
        #expect(walker.nudge == nil)
        walker.ask(.peek, at: Place(x: 0, z: ground.peek))
        for _ in 0..<60 { walker.tick(on: ground) }
        walker.move(to: Place(x: 0, z: 14))
        #expect(walker.nudge == .peek)
        walker.ask(.peek, at: Place(x: 0, z: ground.peek))
        #expect(run().contains(.peek))
        #expect(walker.nudge == nil)
        #expect(walker.place.distance(to: Place(x: 0, z: ground.peek)) < 1.5)
    }

    @Test(arguments: [true, false]) mutating func sitsWhereSheCanBeSeen(isLeft: Bool) {
        walker.move(to: ground.wings(onTheLeft: isLeft))
        walker.sit(on: ground)
        for _ in 0..<1500 where walker.motion != .seated { walker.tick(on: ground) }
        #expect(walker.motion == .seated)
        #expect(!ground.isOffScreen(walker.place))
        #expect(abs(ground.point(of: walker.place).x - 735) < 735 + 40)
    }

    @Test mutating func forgetsItsGoalWhenTheScreenChanges() {
        walker.ask(nil, at: Place(x: 30, z: 25))
        for _ in 0..<60 { walker.tick(on: ground) }
        walker.move(to: Place(x: 0, z: 14))
        _ = run()
        #expect(walker.place.distance(to: Place(x: 0, z: 14)) < 3)
    }

    @Test func refusesACharacterWithoutAMotion() {
        #expect(throws: Clips.Fault.self) { try Clips(["idle": Clip(loop: true, ahead: [0])]) }
    }
}

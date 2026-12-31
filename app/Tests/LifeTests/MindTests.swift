import CoreGraphics
import Testing

@testable import Life

struct MindTests {
    private let ground = sampleGround
    private let work = Surroundings(quiet: 0, pointer: CGPoint(x: 700, y: 300))

    @Test func keepsFarAndClearOfThePointerDuringWork() {
        let mind = Mind()
        let start = ground.place(at: CGPoint(x: 1200, y: 800))
        var clear = 0
        for _ in 0..<200 {
            let place = mind.somewhere(from: start, on: ground, awayFrom: work.pointer)
            #expect(ground.point(of: place).y <= (ground.backLine + ground.frontLine) / 2 + 0.1)
            if Mind.room(from: start, to: place, around: work.pointer, on: ground) > 150 { clear += 1 }
        }
        #expect(clear > 190)
    }

    @Test func peeksOnceInEveryPause() throws {
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        var peeks = 0
        func live(_ seconds: Int, quiet: Double) {
            for _ in 0..<seconds * 30 {
                let was = walker.isNudging
                mind.tick(&walker, on: ground, among: Surroundings(quiet: quiet, pointer: .zero))
                walker.tick(on: ground)
                if walker.isNudging, !was { peeks += 1 }
            }
        }
        live(60, quiet: 0)
        #expect(peeks == 0)
        live(300, quiet: 200)
        #expect(peeks == 1)
        live(60, quiet: 0)
        #expect(walker.place.z > ground.front)
        live(120, quiet: 200)
        #expect(peeks == 2)
    }

    @Test(arguments: 1...12) func turnsBackWhenWorkGoesOn(seconds: Int) throws {
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 20), clips: try sampleClips())
        for frame in 0..<60 * 30 {
            let quiet = frame < seconds * 15 ? 200.0 : 0
            mind.tick(&walker, on: ground, among: Surroundings(quiet: quiet, pointer: work.pointer))
            walker.tick(on: ground)
            #expect(!walker.isNudging)
        }
        #expect(walker.place.z > ground.front)
    }

    @Test func doesNotStayCloseAfterPeeking() throws {
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        walker.ask(.peek, at: Mind.closeUp(on: ground))
        var close = 0
        for _ in 0..<60 * 30 {
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            if walker.motion == .idle, walker.place.z < ground.front - 1.5 { close += 1 }
        }
        #expect(close < 5)
    }

    @Test(arguments: 1...30) func isCuteWithinFiveMinutesAndStaysOnTheScreen(life: Int) throws {
        let news = Surroundings(quiet: life.isMultiple(of: 2) ? 0 : 200, pointer: work.pointer)
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        var (waves, strays) = (0, 0)
        for _ in 0..<5 * 60 * 30 {
            let was = walker.motion
            mind.tick(&walker, on: ground, among: news)
            walker.tick(on: ground)
            if walker.motion == .wave, was != .wave { waves += 1 }
            let x = ground.point(of: walker.place).x
            if !(0...1470).contains(x) { strays += 1 }
        }
        #expect(strays == 0)
        #expect((1...5).contains(waves))
    }

    @Test func leavesHerSeated() throws {
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        walker.ask(.sit)
        for _ in 0..<5 * 60 * 30 {
            mind.tick(&walker, on: ground, among: Surroundings(quiet: 200, pointer: .zero))
            walker.tick(on: ground)
        }
        #expect(walker.motion == .seated)
        #expect(walker.place == Place(x: 0, z: 14))
    }

    /// Lets her call for a rest and returns the seconds at which she is close up and asks for it.
    private func call(minutes: Int, quiet: Double, onTheLeft isLeft: Bool) throws -> [Double] {
        var mind = Mind(mood: .call)
        var walker = Walker(at: ground.wings(onTheLeft: isLeft), clips: try sampleClips())
        #expect(ground.isOffScreen(walker.place))
        var peeks: [Double] = []
        for frame in 0..<minutes * 60 * 30 {
            let was = walker.isNudging
            mind.tick(&walker, on: ground, among: Surroundings(quiet: quiet, pointer: work.pointer))
            walker.tick(on: ground)
            if walker.isNudging, !was { peeks.append(Double(frame) / 30) }
        }
        return peeks
    }

    @Test(arguments: [true, false]) func callsAgainAndAgainWhileSomeoneWorks(isLeft: Bool) throws {
        let peeks = try call(minutes: 5, quiet: 1, onTheLeft: isLeft)
        #expect((3...5).contains(peeks.count))
        #expect(try #require(peeks.first) < 25)
        #expect(zip(peeks, peeks.dropFirst()).allSatisfy { $1 - $0 >= 60 })
    }

    @Test func callsOnceWhenSomeoneRests() throws {
        #expect(try call(minutes: 5, quiet: 30, onTheLeft: true).count == 1)
    }

    @Test func callsInEveryWayAndNeverTheSameTwiceInARow() throws {
        var mind = Mind(mood: .call)
        var walker = Walker(at: ground.wings(onTheLeft: true), clips: try sampleClips())
        var ways: [Motion] = []
        for _ in 0..<40 * 60 * 30 {
            let was = walker.isNudging
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            if walker.isNudging, !was { ways.append(walker.motion) }
        }
        #expect(ways.count > 20)
        #expect(Set(ways) == [.peek, .knock, .beckon])
        #expect(zip(ways, ways.dropFirst()).allSatisfy { $0 != $1 })
    }

    @Test func countsOnlyWhatWasSeen() throws {
        for _ in 0..<20 {
            var mind = Mind(mood: .call, lastNudge: .peek)
            var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
            for _ in 0..<10 {
                mind.tick(&walker, on: ground, among: work)
                walker.tick(on: ground)
            }
            #expect(walker.nudge != nil)
            #expect(mind.lastNudge == .peek)  // she is still on her way
        }
    }

    @Test func remembersHowSheCalledOnHerLastVisit() throws {
        var last: Walker.Act?
        for _ in 0..<30 {
            var mind = Mind(mood: .call, lastNudge: last)
            var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
            while !walker.isNudging {
                mind.tick(&walker, on: ground, among: work)
                walker.tick(on: ground)
            }
            mind.tick(&walker, on: ground, among: work)
            #expect(mind.lastNudge == walker.nudging)
            #expect(mind.lastNudge != last)
            last = mind.lastNudge
        }
    }

    @Test(arguments: 0..<40) func saysGoodbyeWhateverSheDoes(moment: Int) throws {
        var mind = Mind(mood: .call)
        var walker = Walker(at: ground.wings(onTheLeft: false), clips: try sampleClips())
        for _ in 0..<moment * 45 {
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
        }
        if moment.isMultiple(of: 4) { walker.sit(on: ground) }
        mind.turn(to: .farewell, &walker)
        var (frames, drags) = (0, 0)
        var motions = [walker.motion]
        while !ground.isOffScreen(walker.place) || frames < 3, frames < 90 * 30 {
            if moment.isMultiple(of: 5), frames == 180 {
                walker.hold(at: ground.inside(walker.place))
                walker.release()
                drags += 1
            }
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            if motions.last != walker.motion { motions.append(walker.motion) }
            frames += 1
        }
        #expect(frames < 45 * 30)
        #expect(drags == (moment.isMultiple(of: 5) && moment > 4 ? 1 : 0) || moment < 5)
        #expect(motions.count { $0 == .wave } == 1 || moment < 3)
    }

    @Test(arguments: 1...20) func comesBackWhenCalledOnTheWayOut(seconds: Int) throws {
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        mind.turn(to: .farewell, &walker)
        func live(_ frames: Int, until isDone: () -> Bool) -> Int {
            for frame in 0..<frames {
                if isDone() { return frame }
                mind.tick(&walker, on: ground, among: work)
                walker.tick(on: ground)
            }
            return frames
        }
        _ = live(seconds * 15) { ground.isOffScreen(walker.place) }
        mind.turn(to: .call, &walker)
        #expect(live(60 * 30) { walker.isNudging } < 28 * 30)
    }

    @Test(arguments: [true, false]) func doesNotWaitWhereNobodySeesHer(isLeft: Bool) throws {
        var mind = Mind()
        var walker = Walker(at: ground.wings(onTheLeft: isLeft), clips: try sampleClips())
        for frame in 0..<8 * 30 {
            if frame == 15 { walker.move(to: walker.place) }  // as when her size changes: she forgets her goal
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
        }
        #expect(!ground.isOffScreen(walker.place))
    }

    @Test(arguments: [true, false]) func introducesHerself(isLeft: Bool) throws {
        var mind = Mind(mood: .hello)
        var walker = Walker(at: ground.wings(onTheLeft: isLeft), clips: try sampleClips())
        var waves: [(second: Double, x: Double)] = []
        var frame = 0
        while mind.mood == .hello || !ground.isOffScreen(walker.place), frame < 120 * 30 {
            let was = walker.motion
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            if walker.motion == .wave, was != .wave {
                waves.append((Double(frame) / 30, ground.point(of: walker.place).x))
            }
            #expect(!walker.isNudging)
            frame += 1
        }
        let first = try #require(waves.first)
        #expect(first.second < 15)
        #expect(isLeft ? (100...450).contains(first.x) : (1020...1370).contains(first.x))
        #expect(waves.count >= 2)
        #expect((60 * 30...105 * 30).contains(frame))
    }

    @Test(arguments: 1...10) func wavesInViewEvenWhenHerSizeChangesOnTheWay(second: Int) throws {
        var mind = Mind(mood: .hello)
        var walker = Walker(at: ground.wings(onTheLeft: true), clips: try sampleClips())
        var frame = 0
        while walker.motion != .wave, frame < 30 * 30 {
            if frame == second * 30 { walker.move(to: walker.place) }  // she forgets her goal
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            frame += 1
        }
        #expect(walker.motion == .wave)
        #expect((100...450).contains(ground.point(of: walker.place).x))
    }

    @Test func goesHomeAfterHelloEvenWhenSeated() throws {
        var mind = Mind(mood: .hello)
        var walker = Walker(at: ground.wings(onTheLeft: true), clips: try sampleClips())
        for frame in 0..<120 * 30 {
            if frame == 20 * 30 { walker.sit(on: ground) }
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            if frame == 55 * 30 { #expect(walker.motion == .seated) }
        }
        #expect(mind.mood == .farewell)
        #expect(ground.isOffScreen(walker.place))
    }

    @Test func leavesEvenWhenSeatedOnTheWayOut() throws {
        var mind = Mind()
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        mind.turn(to: .farewell, &walker)
        var frames = 0
        while !ground.isOffScreen(walker.place), frames < 60 * 30 {
            if frames == 150 { walker.sit(on: ground) }
            mind.tick(&walker, on: ground, among: work)
            walker.tick(on: ground)
            frames += 1
        }
        #expect(ground.isOffScreen(walker.place))
    }
}

import CoreGraphics
import Testing

@testable import Life

struct HandTests {
    private let ground = sampleGround

    /// Where a part of her body is on the screen.
    private func spot(_ part: Double, _ side: Double, of walker: Walker) -> CGPoint {
        let (feet, scale) = (ground.point(of: walker.place), ground.scale(at: walker.place.z))
        return CGPoint(x: feet.x + side * scale, y: feet.y - (part + walker.lift) * scale)
    }

    @Test(arguments: [0.2, 0.9, 1.6, 2.4], [11.0, 16, 24])
    func keepsHoldOfTheSamePart(part: Double, depth: Double) throws {
        var walker = Walker(at: Place(x: 1, z: depth), clips: try sampleClips())
        let start = spot(part, 0.2, of: walker)
        var hand = Hand(on: walker, at: start, ground: ground)
        var last = Picture.box(at: walker.place, lift: walker.lift, on: ground)
        for frame in 0..<40 {
            hand.point = CGPoint(x: start.x - Double(frame) * 5, y: start.y - Double(frame))
            hand.carry(&walker, on: ground)
            walker.tick(on: ground)
            let now = spot(part, 0.2, of: walker)
            #expect(hypot(now.x - hand.point.x, now.y - hand.point.y) < 6)
            let box = Picture.box(at: walker.place, lift: walker.lift, on: ground)
            #expect(abs(box.height / last.height - 1) < 0.12)  // she does not jump towards the screen
            last = box
        }
        #expect(abs(walker.lift - 0.35) < 0.001)
    }

    @Test func doesNotLeaveTheHandAtTheLowerEdge() throws {
        var walker = Walker(at: Place(x: 0, z: ground.front), clips: try sampleClips())
        let start = spot(1.5, 0, of: walker)
        var hand = Hand(on: walker, at: start, ground: ground)
        for _ in 0..<20 { hand.carry(&walker, on: ground) }
        #expect(abs(spot(1.5, 0, of: walker).y - start.y) < 1)
        hand.point.y += 200  // below the ground
        hand.carry(&walker, on: ground)
        #expect(walker.lift == 0)
        #expect(abs(walker.place.z - ground.front) < 0.001)
    }

    @Test func forgetsWhatSheWasAskedForBeforeSomethingElse() throws {
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        walker.ask(.sit, at: Place(x: 8, z: 25))
        for _ in 0..<40 { walker.tick(on: ground) }
        walker.ask(nil, at: Place(x: -8, z: 20))
        walker.hold(at: walker.place)
        walker.release()
        for _ in 0..<200 {
            walker.tick(on: ground)
            #expect(walker.motion != .sitDown)
        }
        #expect(walker.isFree)
    }

    @Test func catchesHerInTheAir() throws {
        var walker = Walker(at: Place(x: 0, z: 14), clips: try sampleClips())
        walker.hold(at: walker.place, lift: 0.35)
        walker.release()
        for _ in 0..<3 { walker.tick(on: ground) }
        let (lift, start) = (walker.lift, spot(1.5, 0, of: walker))
        var hand = Hand(on: walker, at: start, ground: ground)
        hand.carry(&walker, on: ground)
        #expect(walker.lift >= lift)
        #expect(abs(spot(1.5, 0, of: walker).y - start.y) < 1)
    }
}

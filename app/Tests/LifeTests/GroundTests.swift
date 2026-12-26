import CoreGraphics
import Testing

@testable import Life

struct GroundTests {
    private let ground = Ground(screen: CGSize(width: 1470, height: 956), top: 33, bottom: 80)

    private func tall(_ place: Place) -> Double {
        Ground.herHeight * ground.scale(at: place.z)
    }

    @Test func reachesFromTheDockToTheMenuBar() {
        let front = Place(x: 0, z: ground.front)
        let back = Place(x: 0, z: ground.back)
        #expect(abs(ground.point(of: front).y - 870) < 0.01)
        #expect(abs(tall(front) - 340) < 1)
        #expect(abs(tall(back) - 110) < 1)
        #expect(ground.point(of: back).y - tall(back) > 33)
    }

    @Test(arguments: [200.0, 400, 600, 860]) func findsThePlaceUnderAPoint(y: Double) {
        let point = CGPoint(x: 300, y: y)
        let found = ground.point(of: ground.place(at: point))
        #expect(hypot(found.x - point.x, found.y - point.y) < 0.01)
    }

    @Test(arguments: [0.5, 2.4]) func keepsTheHeldPartUnderThePointer(part: Double) {
        let point = CGPoint(x: 900, y: 420)
        let place = ground.place(holding: part, at: point)
        let feet = ground.point(of: place)
        #expect(abs(feet.y - part * ground.scale(at: place.z) - point.y) < 0.01)
    }

    @Test func movesPointsOffTheGroundOntoIt() {
        #expect(abs(ground.place(at: CGPoint(x: 0, y: 0)).z - ground.back) < 0.001)
        #expect(abs(ground.place(at: CGPoint(x: 0, y: 956)).z - ground.front) < 0.001)
    }

    /// She bends down to peek: her face is then at about 0.62 of her height.
    @Test(arguments: [0.0, 80]) func showsHerFaceWhenShePeeks(dock: Double) {
        let ground = Ground(screen: CGSize(width: 1470, height: 956), top: 33, bottom: dock)
        let feet = ground.point(of: Place(x: 0, z: ground.peek)).y
        let tall = Ground.herHeight * ground.scale(at: ground.peek)
        #expect(feet > 956)
        #expect((400...800).contains(feet - 0.62 * tall))
    }

    @Test func bringsPlacesBackOntoTheScreen() {
        for place in [Place(x: 90, z: 12), Place(x: -90, z: 40), Place(x: 0, z: 3)] {
            let inside = ground.inside(place)
            #expect((-0.01...1470.01).contains(ground.point(of: inside).x))
            #expect((ground.front...ground.back).contains(inside.z))
        }
        let place = Place(x: 2, z: 15)
        #expect(ground.inside(place).distance(to: place) < 0.001)
    }

    @Test func shrinksSteadilyOnTheWayBack() {
        let depths = stride(from: ground.peek, through: ground.back, by: 0.5)
        let lines = depths.map { ground.point(of: Place(x: 0, z: $0)).y }
        #expect(zip(lines, lines.dropFirst()).allSatisfy { $0 > $1 })
    }

    @Test func keepsHerWhereSheWasWhenTheScreenChanges() {
        let small = Ground(screen: CGSize(width: 1000, height: 700), top: 24, bottom: 0, size: 0.75)
        let feet = CGPoint(x: 1470 * 0.25, y: 956 * 0.6)
        let moved = small.point(of: small.place(matching: ground.place(at: feet), on: ground))
        #expect(abs(moved.x - 250) < 0.5)
        #expect(abs(moved.y - 420) < 0.5)
    }

    @Test(arguments: [0.6, 1.4]) func leavesHerCloseUpWhenHerSizeChanges(size: Double) {
        let other = Ground(screen: ground.screen, top: 33, bottom: 0, size: size)
        let place = Place(x: 0.3, z: ground.peek)
        #expect(other.place(matching: place, on: ground) == place)
        #expect(other.isCloseUp(place))
    }

    @Test func tellsWhenSheIsInTheWay() {
        #expect(ground.isCloseUp(Place(x: 0, z: ground.peek)))
        #expect(!ground.isCloseUp(Place(x: 0, z: ground.front)))
    }
}

import CoreGraphics

/// What she knows about the person at the screen.
public struct Surroundings: Sendable {
    /// Seconds since a key or the mouse was last used.
    public var quiet: Double
    /// The pointer, down from the upper left corner of the screen.
    public var pointer: CGPoint

    public init(quiet: Double, pointer: CGPoint) {
        self.quiet = quiet
        self.pointer = pointer
    }
}

/// Her will: where to walk, when to be cute, and when to go.
public struct Mind: Sendable {
    /// Why she is there.
    public enum Mood: Sendable {
        /// She keeps company: out of the way of work, and close up once in every longer pause.
        case company
        /// She calls for a rest: close up at once, and again as long as someone goes on working.
        case call
        /// She introduces herself: she waves in full view, stays for a little, and goes home.
        case hello
        /// She waves and walks off the screen.
        case farewell
    }

    /// Seconds between things she does.
    public struct Habits: Sendable {
        public var rest = 4.0...12.0
        public var cute = 60.0...180.0
        /// Hands that lie still for so long are taken for a pause; reading takes a while, too.
        public var pause = 120.0
        /// While she calls, whoever used their hands so lately still works, and is called again after a while.
        public var busy = 10.0
        public var again = 60.0
        /// How long she stays when she introduces herself.
        public var visit = 60.0

        public init() {}
    }

    /// Room kept free at the sides, in her units: what she needs to stop there and to turn round.
    private static let margin = 1.8
    /// While someone works she keeps so far from the pointer.
    private static let shy = 220.0
    /// Shortest and longest walk, in her units.
    private static let walk = 3.0...15.0
    private static let tries = 60
    /// Where she introduces herself, as parts of the screen's width and of her ground: near, and beside its middle.
    private static let podium = (side: 0.2, depth: 0.85)
    /// So close to it, in her units, she has arrived.
    private static let nearby = 1.5

    public private(set) var mood: Mood
    private let habits: Habits
    /// Seconds she still stands about before she walks on.
    private var rest = 0.0
    /// Seconds since she last called for attention, or set off to.
    private var sinceNudge = 0.0
    /// How she did it; the next time she does something else.
    public private(set) var lastNudge: Walker.Act?
    private var cute: Double
    private var hasNudged = false
    /// She is on her way to the screen of her own accord.
    private var isComing = false
    private var hasGreeted = false
    /// Seconds since she came to introduce herself.
    private var stayed = 0.0

    /// - Parameter lastNudge: How she called for attention on her last visit.
    public init(mood: Mood = .company, habits: Habits = Habits(), lastNudge: Walker.Act? = nil) {
        self.lastNudge = lastNudge
        self.mood = mood
        self.habits = habits
        cute = Double.random(in: habits.cute)
    }

    /// Changes her mood; to say goodbye she stands up, waves and leaves.
    public mutating func turn(to mood: Mood, _ walker: inout Walker) {
        guard mood != self.mood else { return }
        if self.mood == .farewell {
            walker.ask(nil)  // she stops on her way out
            rest = 0
        }
        self.mood = mood
        (hasNudged, isComing) = (false, false)
        if mood == .farewell { walker.ask(.wave) }
    }

    /// Thinks for one frame and asks her for something when the time has come.
    public mutating func tick(
        _ walker: inout Walker, on ground: Ground, among surroundings: Surroundings
    ) {
        cute -= 1 / Clips.rate
        sinceNudge = walker.isNudging ? 0 : sinceNudge + 1 / Clips.rate
        lastNudge = walker.nudging ?? lastNudge
        switch mood {
        case .company:
            let pauses = surroundings.quiet >= habits.pause
            if !pauses { goBackToTheDistance(walker: &walker, on: ground, among: surroundings) }
            spendTime(
                walker: &walker, on: ground, pointer: pauses ? nil : surroundings.pointer,
                nudges: pauses && !hasNudged)
        case .call:
            let isBusy = surroundings.quiet < habits.busy
            spendTime(
                walker: &walker, on: ground, pointer: nil,
                nudges: !hasNudged || isBusy && sinceNudge >= habits.again)
        case .hello:
            stayed += 1 / Clips.rate
            if stayed >= habits.visit { return turn(to: .farewell, &walker) }
            if hasGreeted {
                spendTime(walker: &walker, on: ground, pointer: surroundings.pointer, nudges: false)
            } else if walker.isFree {
                let podium = Self.podium(onTheLeft: walker.place.x < 0, of: ground)
                if walker.place.distance(to: podium) < Self.nearby {
                    (hasGreeted, rest) = (true, habits.rest.lowerBound)
                    walker.ask(.wave)
                } else {
                    walker.ask(nil, at: podium)
                }
            }
        case .farewell:
            // Whoever seats her now still sees her off.
            guard walker.isFree || walker.motion == .seated && !walker.isHeld else { return }
            walker.ask(nil, at: ground.wings(onTheLeft: walker.place.x < 0))
        }
    }

    /// Work goes on: she turns round if she was coming.
    private mutating func goBackToTheDistance(
        walker: inout Walker, on ground: Ground, among surroundings: Surroundings
    ) {
        if isComing, !walker.isFree, !walker.isHeld, !walker.willSit, !walker.isNudging {
            walker.ask(nil, at: somewhere(from: walker.place, on: ground, awayFrom: surroundings.pointer))
        }
        (hasNudged, isComing) = (false, false)
    }

    /// Calls for attention, waves or walks about when she has nothing to do.
    ///
    /// - Parameter pointer: What to keep away from while someone works.
    private mutating func spendTime(
        walker: inout Walker, on ground: Ground, pointer: CGPoint?, nudges: Bool
    ) {
        guard walker.isFree, !walker.willSit else { return }
        rest -= 1 / Clips.rate
        if nudges {
            (hasNudged, isComing, sinceNudge) = (true, true, 0)
            let nudge = Walker.Act.nudges.filter { $0 != lastNudge }.randomElement() ?? .peek
            walker.ask(nudge, at: Self.closeUp(on: ground))
        } else if cute <= 0, !ground.isCloseUp(walker.place) {
            cute = Double.random(in: habits.cute)
            walker.ask(.wave)
        } else if rest <= 0 || ground.isCloseUp(walker.place) || ground.isOffScreen(walker.place) {
            rest = Double.random(in: habits.rest)
            walker.ask(nil, at: somewhere(from: walker.place, on: ground, awayFrom: pointer))
        }
    }

    /// Where she introduces herself; windows that open in the middle of the screen stay clear.
    private static func podium(onTheLeft isLeft: Bool, of ground: Ground) -> Place {
        let line = ground.backLine + (ground.frontLine - ground.backLine) * podium.depth
        return ground.place(
            at: CGPoint(x: ground.screen.width * (isLeft ? podium.side : 1 - podium.side), y: line))
    }

    /// Right in front of the screen.
    public static func closeUp(on ground: Ground) -> Place {
        Place(x: Double.random(in: -0.4...0.4), z: ground.peek)
    }

    /// A place to walk to: anywhere, or far away and clear of the pointer when there is one to avoid.
    func somewhere(from start: Place, on ground: Ground, awayFrom pointer: CGPoint?) -> Place {
        let middle = (ground.backLine + ground.frontLine) / 2
        let lines = ground.backLine...(pointer == nil ? ground.frontLine : middle)
        var best = (place: start, room: -Double.infinity)
        for _ in 0..<Self.tries {
            let depth = ground.place(at: CGPoint(x: 0, y: Double.random(in: lines))).z
            let side = max(0, ground.screen.width / 2 / ground.scale(at: depth) - Self.margin)
            let place = Place(x: Double.random(in: -side...side), z: depth)
            let far = place.distance(to: start)
            guard far > Self.walk.lowerBound else { continue }
            var room = pointer.map { Self.room(from: start, to: place, around: $0, on: ground) } ?? .infinity
            if room > Self.shy, Self.walk.contains(far) { return place }
            if far > Self.walk.upperBound { room -= Self.shy }
            if room > best.room { best = (place, room) }
        }
        return best.place
    }

    /// Smallest distance between a point and her body on the way, in points; the start does not count.
    static func room(from: Place, to: Place, around point: CGPoint, on ground: Ground) -> Double {
        let steps = 12
        return (3...steps).map { step in
            let share = Double(step) / Double(steps)
            let place = Place(x: from.x + (to.x - from.x) * share, z: from.z + (to.z - from.z) * share)
            let feet = ground.point(of: place)
            let tall = Ground.herHeight * ground.scale(at: place.z)
            let nearest = min(max(point.y, feet.y - tall), feet.y)
            return hypot(feet.x - point.x, nearest - point.y)
        }.min() ?? .infinity
    }
}

import Foundation

/// Her body: where she is, which motion she is in, and how one motion leads to the next.
public struct Walker: Sendable {
    /// What she can be asked to do at the end of a walk or where she stands.
    public enum Act: Sendable {
        case wave, peek, knock, beckon, sit

        /// What she does right in front of the screen to be noticed.
        public static let nudges = [Act.peek, .knock, .beckon]
    }

    private struct Request {
        var act: Act?
        var goal: Place?
    }

    /// Degrees she can turn in one frame.
    private static let turning = 7.0
    /// She faces the front well enough to stop.
    private static let facing = 20.0
    /// Distance from the goal at which she stops: at once, and at the end of a step.
    private static let arrival = 0.55
    private static let lastStep = 0.72
    /// How much faster she falls with every frame, in her units.
    private static let gravity = 0.02
    /// Ground she covers towards the screen while she turns round to face it.
    private static let turnabout = 1.05

    public private(set) var place: Place
    /// Degrees from facing the screen; the walk is drawn from this side.
    public private(set) var turn = 0.0
    public private(set) var motion = Motion.idle
    public private(set) var frame = 0
    public private(set) var isSitting = false
    public private(set) var isHeld = false
    /// How far she is above the ground, in her units.
    public private(set) var lift = 0.0
    /// How far she has fallen in the last frame.
    private var fall = 0.0

    private let clips: Clips
    private var goal: Place?
    private var after: Act?
    private var next: Request?

    public init(at place: Place, clips: Clips) {
        self.place = place
        self.clips = clips
    }

    /// She stands about and nothing is asked of her.
    public var isFree: Bool {
        motion == .idle && next == nil && !isHeld
    }

    /// She sits, or is about to.
    public var willSit: Bool {
        if let next { return next.act == .sit }
        return isSitting ? motion != .standUp : motion == .sitDown || after == .sit
    }

    /// Asks her to go somewhere and do something there. She finishes the step or motion she is in.
    ///
    /// With neither she stands up if she sits, and stops if she walks.
    public mutating func ask(_ act: Act?, at goal: Place? = nil) {
        next = Request(act: act, goal: goal)
        if motion == .idle || motion == .seated { follow() }
    }

    /// How she is going to call for attention, as long as she has not begun to.
    public var nudge: Act? {
        (next == nil ? after : next?.act).flatMap { Act.nudges.contains($0) ? $0 : nil }
    }

    /// How she calls for attention now, if she does.
    public var nudging: Act? {
        switch motion {
        case .peek: .peek
        case .knock: .knock
        case .beckon: .beckon
        default: nil
        }
    }

    /// She is in front of the screen and calls for attention.
    public var isNudging: Bool {
        nudging != nil
    }

    /// She is in front of the ground, or on her way there.
    public func isClose(on ground: Ground) -> Bool {
        min(place.z, goal?.z ?? .infinity, next?.goal?.z ?? .infinity) < ground.front - 0.5
    }

    /// Asks her to sit down where she can be seen and reached; from elsewhere she goes there first.
    public mutating func sit(on ground: Ground) {
        ask(.sit, at: isClose(on: ground) || ground.isOffScreen(place) ? ground.inside(place) : nil)
    }

    /// Puts her somewhere else when the screen changes; goals on the old screen no longer count.
    public mutating func move(to place: Place) {
        self.place = place
        goal = nil
        next?.goal = nil
    }

    /// Lifts her to a place above the ground, where she dangles and paddles her feet.
    ///
    /// Once she has landed she sits down again if she sat, and does what she was asked for, but does not peek.
    public mutating func hold(at place: Place, lift: Double = 0) {
        isHeld = true
        (self.place, self.lift, fall) = (place, lift, 0)
        if motion != .dangle {
            let sits = willSit
            if next != nil { after = nil }  // she was asked for something else since
            let act = next?.act ?? after
            next = act.map(Act.nudges.contains) ?? true ? nil : Request(act: act)
            (goal, after, turn) = (nil, nil, 0)
            if sits { next = Request(act: .sit) }
            isSitting = false
            begin(.dangle)
        }
    }

    /// Lets go of her: she falls, and lands on her feet.
    public mutating func release() {
        isHeld = false
    }

    /// Moves her on by one frame.
    public mutating func tick(on ground: Ground) {
        guard !isHeld, motion == .dangle else { return go(on: ground) }
        fall += Self.gravity
        lift = max(0, lift - fall)
        if lift == 0 { begin(.land) } else { step() }
    }

    /// Goes on with the motion she is in.
    private mutating func go(on ground: Ground) {
        step()
        guard !isHeld else { return }
        let ahead = clips[motion].ahead[frame]
        let angle = turn * .pi / 180
        place.x -= sin(angle) * ahead
        place.z -= cos(angle) * ahead * ground.gain(at: place.z)
    }

    private mutating func begin(_ motion: Motion) {
        self.motion = motion
        frame = 0
    }

    private mutating func step() {
        if motion == .walk { steer() }
        frame += 1
        guard frame >= clips[motion].ahead.count else { return }
        switch motion {
        case .walkStart:
            begin(.walk)
        case .walk:
            finishStride()
        case .walkStop:
            begin(.idle)
            if let act = after, next == nil { next = Request(act: act) }
            after = nil
            follow()
        case .sitDown:
            isSitting = true
            begin(.seated)
            follow()
        case .standUp:
            isSitting = false
            begin(.idle)
            follow()
        case .land:
            begin(.idle)
            follow()
        case .dangle:
            frame = 0
        case .idle, .seated:
            frame = 0
            follow()
        case .wave, .peek, .knock, .beckon:
            begin(.idle)
            follow()
        }
    }

    /// Turns towards the goal, or to the front when there is none.
    private mutating func steer() {
        if let goal, place.distance(to: goal) < Self.arrival { self.goal = nil }
        let wanted = goal.map { heading(to: $0) * 180 / .pi } ?? 0
        let off = (wanted - turn).remainder(dividingBy: 360)
        turn = (turn + max(-Self.turning, min(Self.turning, off))).remainder(dividingBy: 360)
    }

    /// The direction of a place from here, in radians from facing the screen.
    private func heading(to other: Place) -> Double {
        atan2(place.x - other.x, place.z - other.z)
    }

    /// Where to walk to end up at a place: behind it, the more she has to turn round there.
    private func aim(at goal: Place) -> Place {
        Place(x: goal.x, z: goal.z + Self.turnabout * abs(sin(heading(to: goal) / 2)))
    }

    /// Both feet have made a step: go on, change the goal, or stop.
    private mutating func finishStride() {
        if let request = next {
            goal = request.goal.map(aim)
            after = request.act
            next = nil
        }
        let faces = abs(turn) < Self.facing
        if faces, let goal, place.distance(to: goal) < Self.lastStep { self.goal = nil }
        if faces, goal == nil {
            turn = 0
            begin(.walkStop)
        } else {
            frame = 0
        }
    }

    /// Starts what was asked of her.
    private mutating func follow() {
        guard !isHeld, let request = next else { return }
        if isSitting {
            if request.act == .sit, request.goal == nil { next = nil } else { begin(.standUp) }
            return
        }
        next = nil
        if let goal = request.goal {
            self.goal = aim(at: goal)
            after = request.act
            begin(.walkStart)
            return
        }
        switch request.act {
        case .wave: begin(.wave)
        case .peek: begin(.peek)
        case .knock: begin(.knock)
        case .beckon: begin(.beckon)
        case .sit: begin(.sitDown)
        case nil: break
        }
    }
}

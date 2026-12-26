import AppKit
import Life

/// Lets her live on the main screen: runs the clock, tells her what goes on, and draws her.
@MainActor
final class Companion: NSObject, StageDelegate {
    private static let ahead = 4

    private let store: FrameStore
    private let clips: Clips
    private let figure = Figure()
    private var mind = Mind()
    private var ground: Ground
    private var walker: Walker
    private var stage: Stage?
    private var clock: CADisplayLink?
    private var last: CFTimeInterval?
    private var owed = 0.0
    /// Height above her feet where she is held, and how far to the side.
    private var grip = (part: 0.0, side: 0.0)

    /// How large she is drawn; 1 is the usual size.
    var size = 1.0 { didSet { settle() } }

    init(frames: URL, on screen: NSScreen) throws {
        clips = try Clips(json: Data(contentsOf: frames.appendingPathComponent("clips.json")))
        store = FrameStore(folder: frames)
        ground = Self.ground(on: screen, size: 1)
        walker = Walker(at: ground.wings(onTheLeft: true), clips: clips)
        super.init()
    }

    /// Whether she is on the stage. While she is not, there is no window and no clock.
    var isOut: Bool { stage != nil }

    var isSitting: Bool { walker.willSit }

    func toggleSeat() {
        if walker.willSit { walker.ask(nil) } else { walker.sit(on: ground) }
    }

    func wave() {
        walker.ask(.wave)
    }

    func peek() {
        walker.ask(.peek, at: Mind.closeUp(on: ground))
    }

    // MARK: - coming and going

    /// Walks in from the side; if she is there already she only changes her mood.
    func come(in mood: Mind.Mood) {
        if isOut {
            mind.turn(to: mood, &walker)
        } else {
            mind = Mind(mood: mood)
            walker = Walker(at: ground.wings(onTheLeft: Bool.random()), clips: clips)
            raiseStage()
        }
    }

    /// Waves and walks off.
    func leave() {
        if isOut { mind.turn(to: .farewell, &walker) }
    }

    /// Is gone at once.
    func vanish() {
        clock?.invalidate()
        stage?.close()
        (clock, stage) = (nil, nil)
        figure.clear()
        store.clear()
    }

    /// Fits her to the main screen; she keeps her place on it.
    func settle() {
        guard let screen = NSScreen.screens.first, !screen.frame.isEmpty else { return }
        let feet = ground.point(of: walker.place)
        let old = ground.screen
        ground = Self.ground(on: screen, size: size)
        walker.move(
            to: ground.place(
                at: CGPoint(
                    x: feet.x * ground.screen.width / old.width, y: feet.y * ground.screen.height / old.height
                )))
        if walker.willPeek { peek() }  // moving her took her goal away
        if isOut { raiseStage() }
    }

    private func raiseStage() {
        guard let screen = NSScreen.screens.first, !screen.frame.isEmpty else { return }
        clock?.invalidate()
        stage?.close()
        let stage = Stage(on: screen, figure: figure.layer, delegate: self)
        self.stage = stage
        draw()
        stage.orderFrontRegardless()
        let clock = screen.displayLink(target: self, selector: #selector(beat))
        let rate = Float(Clips.rate)
        clock.preferredFrameRateRange = CAFrameRateRange(minimum: rate, maximum: rate, preferred: rate)
        clock.add(to: .main, forMode: .common)
        self.clock = clock
        (last, owed) = (nil, 0)
    }

    // MARK: - the mouse

    func grab(at point: CGPoint) {
        let feet = ground.point(of: walker.place)
        let scale = ground.scale(at: walker.place.z)
        let spot = down(point)
        grip = ((feet.y - spot.y) / scale, (spot.x - feet.x) / scale)
    }

    func drag(to point: CGPoint) {
        var place = ground.place(holding: grip.part, at: down(point))
        place.x -= grip.side
        walker.hold(at: ground.inside(place))
    }

    func letGo() {
        walker.release()
    }

    func doubleClick() {
        toggleSeat()
    }

    // MARK: - the clock

    @objc private func beat(_ link: CADisplayLink) {
        owed = min(3, owed + (link.timestamp - (last ?? link.timestamp)) * Clips.rate)
        last = link.timestamp
        let mouse = pointer()
        let news = Surroundings(quiet: Self.quiet(), pointer: down(mouse))
        guard owed > 0.5 else { return }
        // The release can go astray, as when the screen changes during a drag.
        if walker.isHeld, NSEvent.pressedMouseButtons & 1 == 0 { walker.release() }
        while owed > 0.5 {
            owed -= 1
            mind.tick(&walker, on: ground, among: news)
            walker.tick(on: ground)
        }
        if mind.mood == .farewell, ground.isOffScreen(walker.place) { return vanish() }
        draw()
        // Close up she covers a lot of the screen: let clicks through then.
        let isNear = walker.place.z < ground.front - 1.5
        stage?.ignoresMouseEvents = !walker.isHeld && (isNear || !figure.covers(mouse))
    }

    private func draw() {
        let height = Figure.height(at: walker.place, on: ground) * (stage?.backingScaleFactor ?? 2)
        guard let frame = store.frame(Picture(of: walker), height: height) else { return }
        figure.show(frame, at: walker.place, on: ground)
        let count = clips[walker.motion].ahead.count
        store.prepare(
            (1...Self.ahead).map {
                Picture(motion: walker.motion, turn: walker.turn, frame: (walker.frame + $0) % count)
            }, height: height)
    }

    // MARK: - the screen

    private static func ground(on screen: NSScreen, size: Double) -> Ground {
        let (all, free) = (screen.frame, screen.visibleFrame)
        return Ground(
            screen: all.size, top: all.maxY - free.maxY, bottom: free.minY - all.minY, size: size
        )
    }

    /// Seconds since a key or the mouse was last used.
    private static func quiet() -> Double {
        let kinds: [CGEventType] = [
            .mouseMoved, .leftMouseDown, .leftMouseDragged, .rightMouseDown, .scrollWheel, .keyDown,
        ]
        return kinds.map { CGEventSource.secondsSinceLastEventType(.combinedSessionState, eventType: $0) }
            .min() ?? 0
    }

    /// The pointer, up from the lower left corner of the stage.
    private func pointer() -> CGPoint {
        let origin = stage?.frame.origin ?? .zero
        return CGPoint(x: NSEvent.mouseLocation.x - origin.x, y: NSEvent.mouseLocation.y - origin.y)
    }

    /// The same point, down from the upper left corner.
    private func down(_ point: CGPoint) -> CGPoint {
        CGPoint(x: point.x, y: ground.screen.height - point.y)
    }
}

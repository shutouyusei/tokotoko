import AppKit
import Frames
import Life

/// Lets her live on the main screen: runs the clock, tells her what goes on, and draws her.
@MainActor
final class Companion: NSObject, Visitor {
    /// Pictures made ready ahead of time.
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
    /// Frames of her motion that are due.
    private var owed = 0.0
    /// Height above her feet where she is held, and how far to the side.
    private var grip = (part: 0.0, side: 0.0)

    var size = 1.0 { didSet { refit() } }

    init(frames: URL, on screen: NSScreen) throws {
        clips = try Clips(json: Data(contentsOf: frames.appendingPathComponent("clips.json")))
        store = FrameStore(folder: frames)
        ground = Ground(on: screen, size: size)
        walker = Walker(at: ground.wings(onTheLeft: true), clips: clips)
        super.init()
    }

    /// Whether she is on the stage. While she is not, there is no window and no clock.
    var isOut: Bool { stage != nil }

    var isSitting: Bool { walker.willSit }

    /// A picture of her standing.
    var portrait: CGImage? {
        store.read(Picture(motion: .idle, turn: 0, frame: 0), as: .large)?.image()
    }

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

    func come(in mood: Mind.Mood) {
        if isOut {
            mind.turn(to: mood, &walker)
        } else {
            mind = Mind(mood: mood, lastNudge: mind.lastNudge)
            walker = Walker(at: ground.wings(onTheLeft: Bool.random()), clips: clips)
            raiseStage()
        }
    }

    func leave() {
        if isOut { mind.turn(to: .farewell, &walker) }
    }

    func vanish() {
        clock?.invalidate()
        stage?.close()
        (clock, stage) = (nil, nil)
        figure.clear()
        store.clear()
    }

    /// Fits everything to the main screen after it has changed.
    func settle() {
        refit()
        if isOut { raiseStage() }
    }

    /// Fits the ground to the screen and to her size; she keeps her place on the screen.
    private func refit() {
        guard let screen = Senses.screen else { return }
        let old = ground
        ground = Ground(on: screen, size: size)
        walker.move(to: ground.place(matching: walker.place, on: old))
        // Moving her took her goal away.
        if let nudge = walker.nudge { walker.ask(nudge, at: Mind.closeUp(on: ground)) }
    }

    private func raiseStage() {
        guard let screen = Senses.screen else { return }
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

    // MARK: - the clock

    @objc private func beat(_ link: CADisplayLink) {
        owed = min(3, owed + (link.timestamp - (last ?? link.timestamp)) * Clips.rate)
        last = link.timestamp
        guard owed > 0.5 else { return }
        let mouse = pointer()
        let news = Surroundings(quiet: Senses.quiet, pointer: down(mouse))
        // The release can go astray, as when the screen changes during a drag.
        if walker.isHeld, NSEvent.pressedMouseButtons & 1 == 0 { walker.release() }
        while owed > 0.5 {
            owed -= 1
            mind.tick(&walker, on: ground, among: news)
            walker.tick(on: ground)
        }
        if mind.mood == .farewell, ground.isOffScreen(walker.place) { return vanish() }
        draw()
        let isInTheWay = ground.isCloseUp(walker.place)  // clicks go through her then
        stage?.ignoresMouseEvents = !walker.isHeld && (isInTheWay || !figure.covers(mouse))
    }

    private func draw() {
        let height = Picture.box(at: walker.place, on: ground).height * (stage?.backingScaleFactor ?? 2)
        guard let frame = store.frame(Picture(of: walker), height: height) else { return }
        figure.show(frame, at: walker.place, on: ground)
        let count = clips[walker.motion].ahead.count
        store.prepare(
            (1...Self.ahead).map {
                Picture(motion: walker.motion, turn: walker.turn, frame: (walker.frame + $0) % count)
            }, height: height)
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

extension Companion: StageDelegate {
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
}

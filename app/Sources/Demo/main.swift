import AppKit
import Life

/// Takes the pictures for the films of the README. She moves just as in the app; only the desktop is drawn.
/// Usage: Demo FRAMES DESKTOP.png OUT   (FRAMES as made by model/frames.py; docs/media/make.sh does it all)

enum Fault: Error { case usage }

guard CommandLine.arguments.count == 4, let desktop = NSImage(contentsOfFile: CommandLine.arguments[2]) else {
    throw Fault.usage
}
let frames = URL(fileURLWithPath: CommandLine.arguments[1])
let out = URL(fileURLWithPath: CommandLine.arguments[3])
let clips = try Clips(json: Data(contentsOf: frames.appendingPathComponent("clips.json")))
let ground = Ground(screen: Film.screen, top: 33, bottom: 0)
let work = Surroundings(quiet: 0, pointer: CGPoint(x: 700, y: 600))

try visit()
try pickUp()

/// She calls for a rest, and goes home after it.
@MainActor
func visit() throws {
    let film = try Film("visit", frames: frames, desktop: desktop, in: out)
    var letters = 330
    for frame in 0..<48 where frame.isMultiple(of: Film.every) {
        letters += frame % 3 == 0 ? 3 : 1
        try film.shoot(
            nil, on: ground, letters: letters, clock: frame < 36 ? "10:24" : "10:25",
            caption: "You have been working for 25 minutes.")
    }
    let depth = 11.5
    let side = Film.screen.width / 2 / ground.scale(at: depth) + 0.35
    var her = Walker(at: Place(x: side, z: depth), clips: clips)
    var mind = Mind(mood: .call)
    var hasPeeked = false
    for frame in 0..<900 {
        mind.tick(&her, on: ground, among: work)
        her.tick(on: ground)
        if her.motion == .peek { hasPeeked = true } else if hasPeeked { break }
        guard frame.isMultiple(of: Film.every) else { continue }
        if !hasPeeked, frame < 150 { letters += frame % 3 == 0 ? 3 : 1 }
        try film.shoot(
            her, on: ground, letters: letters, clock: "10:25",
            caption: hasPeeked
                ? "Time to stand up!" : frame < 30 ? "You have been working for 25 minutes." : "She walks in…"
        )
    }
    her = Walker(at: Place(x: 3.2, z: 10.5), clips: clips)
    mind = Mind()
    mind.turn(to: .farewell, &her)
    let last = 270
    for frame in 0..<last {
        mind.tick(&her, on: ground, among: work)
        her.tick(on: ground)
        guard frame.isMultiple(of: Film.every) else { continue }
        let dim = max(0, 1 - Double(frame) / 8, 1 - Double(last - frame) / 12)
        try film.shoot(
            her, on: ground, letters: letters, clock: "10:30",
            caption: her.motion == .wave
                ? "Five minutes later: back to work, bye-bye!" : "She goes home until next time.",
            dim: dim)
    }
}

/// She is picked up, put on a window, and sits down there.
@MainActor
func pickUp() throws {
    let film = try Film("pick-up", frames: frames, desktop: desktop, in: out)
    var her = Walker(at: Place(x: 1.0, z: 10.5), clips: clips)
    let start = ground.point(of: her.place)
    let grip = 1.55  // her chest, in her units above her feet
    let chest = CGPoint(x: start.x, y: start.y - grip * ground.scale(at: her.place.z))
    let away = CGPoint(x: 600, y: 560)
    let edge = CGPoint(x: 1225, y: 393)
    let last = 360
    var hand: Hand?
    for frame in 0..<last {
        var pointer = Film.Pointer(at: away)
        switch frame {
        case 0..<24: pointer.at = between(away, chest, Double(frame) / 24)
        case 24..<30: pointer = Film.Pointer(at: chest, isDown: true)
        case 30..<90:
            pointer = Film.Pointer(at: between(chest, edge, Double(frame - 30) / 60), isDown: true)
            if hand == nil { hand = Hand(on: her, at: chest, ground: ground) }
            hand?.point = pointer.at
            hand?.carry(&her, on: ground)
        case 90..<134:
            if frame == 90 { her.release() }
            pointer.at = edge
        case 134..<148:
            if frame == 142 { her.sit(on: ground) }
            pointer = Film.Pointer(at: edge, isDown: frame < 137 || 140..<143 ~= frame)
        default:
            pointer.at = between(edge, CGPoint(x: 880, y: 800), Double(frame - 148) / 40)
        }
        her.tick(on: ground)
        guard frame.isMultiple(of: Film.every) else { continue }
        try film.shoot(
            her, on: ground, letters: 420, clock: "10:27",
            caption: frame < 134 ? "Pick her up and put her anywhere." : "Double-click, and she sits down.",
            pointer: pointer, dim: max(0, 1 - Double(last - frame) / 10))
    }
}

/// A point on the way, slow at both ends.
func between(_ from: CGPoint, _ to: CGPoint, _ share: Double) -> CGPoint {
    let part = min(max(share, 0), 1)
    let eased = part * part * (3 - 2 * part)
    return CGPoint(x: from.x + (to.x - from.x) * eased, y: from.y + (to.y - from.y) * eased)
}

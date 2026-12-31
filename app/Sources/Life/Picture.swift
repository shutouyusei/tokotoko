import CoreGraphics
import Foundation

/// One picture of her: a motion, the side it is seen from, and the frame.
public struct Picture: Hashable, Sendable {
    /// Pictures are three wide and four high; these place her in them, as parts of their height.
    private static let unit = 260.0 / 800
    private static let soles = 0.9267
    private static let shape = 600.0 / 800

    public let motion: Motion
    private let side: Int
    private let frame: Int

    /// The picture that shows a walker now.
    public init(of walker: Walker) {
        self.init(motion: walker.motion, turn: walker.turn, frame: walker.frame)
    }

    /// - Parameter turn: Degrees from facing the screen; only the walk is drawn from all sides.
    public init(motion: Motion, turn: Double, frame: Int) {
        self.motion = motion
        self.frame = frame
        let step = 360 / Double(Clips.directions)
        side = motion == .walk ? (Int((turn / step).rounded()) + Clips.directions) % Clips.directions : 0
    }

    /// All pictures that a character needs.
    public static func all(of clips: Clips) -> [Picture] {
        Motion.allCases.flatMap { motion in
            let sides = motion == .walk ? Clips.directions : 1
            return (0..<sides).flatMap { side in
                clips[motion].ahead.indices.map { frame in
                    Picture(motion: motion, turn: Double(side) * 360 / Double(Clips.directions), frame: frame)
                }
            }
        }
    }

    /// Where a picture of her goes on the screen, down from the upper left corner.
    ///
    /// - Parameter lift: How far she is above the ground, in her units.
    public static func box(at place: Place, lift: Double = 0, on ground: Ground) -> CGRect {
        var feet = ground.point(of: place)
        feet.y -= lift * ground.scale(at: place.z)
        let height = ground.scale(at: place.z) / unit
        return CGRect(
            x: feet.x - height * shape / 2, y: feet.y - height * soles, width: height * shape, height: height)
    }

    /// Where her shadow goes: it is darkest in the middle and fades towards the edge of this oval.
    public static func shadow(at place: Place, on ground: Ground) -> CGRect {
        let scale = ground.scale(at: place.z)
        return CGRect(origin: ground.point(of: place), size: .zero).insetBy(
            dx: -0.55 * scale, dy: -0.17 * scale)
    }

    /// Its file below the folder with the frames, without extension, for example `walk/22.5_003`.
    public var file: String {
        let degrees = Double(side) * 360 / Double(Clips.directions)
        let name = degrees == degrees.rounded() ? String(Int(degrees)) : String(degrees)
        return "\(motion.rawValue)/\(name)_\(String(format: "%03d", frame))"
    }
}

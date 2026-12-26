import Foundation

/// One picture of her: a motion, the side it is seen from, and the frame.
public struct Picture: Hashable, Sendable {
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

    /// Its file below the folder with the frames, without extension, for example `walk/22.5_003`.
    public var file: String {
        let degrees = Double(side) * 360 / Double(Clips.directions)
        let name = degrees == degrees.rounded() ? String(Int(degrees)) : String(degrees)
        return "\(motion.rawValue)/\(name)_\(String(format: "%03d", frame))"
    }
}

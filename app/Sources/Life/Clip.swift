import Foundation

/// The motions, by the names the model gives them.
public enum Motion: String, CaseIterable, Sendable {
    case idle, walk, seated, peek, wave
    /// Two more ways to call for a rest, right in front of the screen.
    case knock, beckon
    case walkStart = "walk_start"
    case walkStop = "walk_stop"
    case sitDown = "sit_down"
    case standUp = "stand_up"
    /// In the air, in someone's hand, and back on her feet.
    case dangle, land

    /// Whether she does it only right in front of the screen, where she is always drawn large.
    public var isCloseUp: Bool {
        Walker.Act.nudges.contains { $0.motion == self }
    }
}

/// One motion: what the model says about its frames.
public struct Clip: Decodable, Equatable, Sendable {
    /// Whether it runs on from its last frame to its first.
    public let loop: Bool
    /// Ground covered since the frame before, in her units.
    public let ahead: [Double]

    public init(loop: Bool, ahead: [Double]) {
        self.loop = loop
        self.ahead = ahead
    }
}

/// All motions of a character.
public struct Clips: Sendable {
    /// Frames per second.
    public static let rate = 30.0
    /// Number of directions the walk is drawn from.
    public static let directions = 16

    public enum Fault: Error, Equatable {
        case missing(Motion)
    }

    private let all: [Motion: Clip]

    /// - Throws: `Fault.missing` when a motion is not there or has no frames.
    public init(_ named: [String: Clip]) throws {
        var all: [Motion: Clip] = [:]
        for motion in Motion.allCases {
            guard let clip = named[motion.rawValue], !clip.ahead.isEmpty else {
                throw Fault.missing(motion)
            }
            all[motion] = clip
        }
        self.all = all
    }

    public init(json: Data) throws {
        try self.init(JSONDecoder().decode([String: Clip].self, from: json))
    }

    public subscript(motion: Motion) -> Clip {
        all[motion]!  // every motion is there: see init
    }
}

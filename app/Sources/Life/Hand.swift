import CoreGraphics

/// A hand that has taken hold of her, and lifts her off the ground.
public struct Hand: Sendable {
    /// How high she is lifted, in her units, and in how many frames.
    private static let most = 0.35
    private static let frames = 6.0

    /// Height above her soles where she is held, and how far to the side, in her units.
    private let part: Double
    private let side: Double
    /// How high she is to be now.
    private var reach: Double
    /// Where the hand is, down from the upper left corner of the screen.
    public var point: CGPoint

    /// Takes hold of her at a point on the screen, as she stands or falls.
    public init(on walker: Walker, at point: CGPoint, ground: Ground) {
        let feet = ground.point(of: walker.place)
        let scale = ground.scale(at: walker.place.z)
        part = (feet.y - point.y) / scale - walker.lift
        side = (point.x - feet.x) / scale
        reach = walker.lift
        self.point = point
    }

    /// Moves her with the hand, for one frame. She stays under it, so near the lower edge she is lifted less.
    public mutating func carry(_ walker: inout Walker, on ground: Ground) {
        reach = min(Self.most, reach + Self.most / Self.frames)
        var place = ground.place(holding: part + reach, at: point)
        place.x -= side
        place = ground.inside(place)
        let above = (ground.point(of: place).y - point.y) / ground.scale(at: place.z)
        walker.hold(at: place, lift: min(max(above - part, 0), Self.most))
    }
}

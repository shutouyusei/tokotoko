import CoreGraphics

/// A place on the ground in her units: `x` to the right, `z` away from the screen.
public struct Place: Equatable, Sendable {
    public var x: Double
    public var z: Double

    public init(x: Double, z: Double) {
        self.x = x
        self.z = z
    }

    public func distance(to other: Place) -> Double {
        hypot(other.x - x, other.z - z)
    }
}

/// The ground behind the screen: a level floor in front, and a slope that climbs away behind it.
///
/// The camera stands at the height of her eyes. On the level floor she can come close and her face
/// stays in the picture; the slope lifts her feet, so that she can walk up to the top of the screen.
/// Points on the screen run down from its upper left corner.
public struct Ground: Equatable, Sendable {
    /// Her height from the soles to the top of the hair, in her units.
    public static let herHeight = 2.79
    /// Height of her eyes as a part of her height.
    private static let eyes = 0.8
    /// Shares of the height of the screen: the camera's focal length and how tall she looks.
    private static let focalShare = 1.234
    private static let frontShare = 0.356
    private static let backShare = 0.115
    private static let peekShare = 1.05
    /// Kept free below her feet even without a Dock, so that her face is high enough when she peeks.
    private static let sillShare = 0.08
    /// How far in front of the ground she counts as close up, in her units.
    private static let closeness = 1.5
    /// Half of her width with her arms out, in her units.
    private static let wing = 1.0

    public let screen: CGSize
    /// Where her feet are when she stands nearest and farthest, short of peeking.
    public let frontLine: Double
    public let backLine: Double
    public let front: Double
    public let back: Double
    /// How near she comes to peek.
    public let peek: Double

    private let focal: Double
    private let level: Double
    private let height: Double
    private let climb: Double

    /// - Parameters:
    ///   - screen: Size of the screen in points.
    ///   - top: Height of the menu bar.
    ///   - bottom: Height of the Dock, or 0.
    ///   - size: How large she is drawn; 1 is the usual size.
    public init(screen: CGSize, top: Double, bottom: Double, size: Double = 1) {
        let tall = screen.height
        let (near, far) = (tall * Self.frontShare * size, tall * Self.backShare * size)
        self.screen = screen
        focal = tall * Self.focalShare
        front = focal * Self.herHeight / near
        back = focal * Self.herHeight / far
        peek = focal * Self.herHeight / (tall * Self.peekShare)
        frontLine = tall - max(bottom, tall * Self.sillShare) - 6
        backLine = top + far * 1.25
        level = frontLine - near * Self.eyes
        height = Self.eyes * Self.herHeight
        climb = (height - (backLine - level) * back / focal) / (back - front)
    }

    /// Points on the screen for one of her units at this depth.
    public func scale(at depth: Double) -> Double {
        focal / depth
    }

    /// The point on the screen where her feet are.
    public func point(of place: Place) -> CGPoint {
        CGPoint(
            x: screen.width / 2 + place.x * scale(at: place.z),
            y: level + drop(at: place.z) * scale(at: place.z)
        )
    }

    /// The place whose feet are at this point; the point is moved onto the ground if it is off it.
    public func place(at point: CGPoint) -> Place {
        place(holding: 0, at: point)
    }

    /// The place that puts a part of her body under a point.
    ///
    /// - Parameters:
    ///   - part: Height of that part above her feet, in her units.
    ///   - point: Where it is to be on the screen.
    public func place(holding part: Double, at point: CGPoint) -> Place {
        var (near, far) = (front, back)
        for _ in 0..<40 {
            let middle = (near + far) / 2
            let y = level + (drop(at: middle) - part) * scale(at: middle)
            if y > point.y { near = middle } else { far = middle }
        }
        let depth = (near + far) / 2
        return Place(x: (point.x - screen.width / 2) / scale(at: depth), z: depth)
    }

    /// The nearest place that is on the ground and on the screen.
    public func inside(_ place: Place) -> Place {
        let depth = min(max(place.z, front), back)
        let x = (point(of: place).x - screen.width / 2) / scale(at: depth)
        let side = screen.width / 2 / scale(at: depth)
        return Place(x: min(max(x, -side), side), z: depth)
    }

    /// The place that looks the same as one on another ground, as when the screen or her size has changed.
    /// In front of the ground nothing depends on either.
    public func place(matching place: Place, on other: Ground) -> Place {
        if other.isCloseUp(place) { return place }
        let feet = other.point(of: place)
        return self.place(
            at: CGPoint(
                x: feet.x * screen.width / other.screen.width, y: feet.y * screen.height / other.screen.height
            ))
    }

    /// Whether she stands in front of the ground, where she covers a lot of the screen.
    public func isCloseUp(_ place: Place) -> Bool {
        place.z < front - Self.closeness
    }

    /// A place just off the screen, halfway back.
    public func wings(onTheLeft isLeft: Bool) -> Place {
        let depth = (front + back) / 2
        let x = screen.width / 2 / scale(at: depth) + Self.wing
        return Place(x: isLeft ? -x : x, z: depth)
    }

    /// Whether she cannot be seen at a place because it is beside the screen.
    public func isOffScreen(_ place: Place) -> Bool {
        (abs(place.x) - Self.wing) * scale(at: place.z) >= screen.width / 2
    }

    /// How much depth she gains per unit walked; less on the slope.
    public func gain(at depth: Double) -> Double {
        depth > front ? 1 / hypot(1, climb) : 1
    }

    /// How far below the camera the ground is.
    private func drop(at depth: Double) -> Double {
        height - climb * max(0, depth - front)
    }
}

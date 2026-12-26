import AppKit
import Frames
import Life

/// Her picture and her shadow on the screen.
@MainActor
final class Figure {
    /// Pictures are three wide and four high; these place her in them, as parts of their height.
    private static let unit = 260.0 / 800
    private static let soles = 0.9267
    private static let shape = 600.0 / 800
    /// Fainter parts of the picture do not count as her body.
    private static let solid = 0.16

    let layer = CALayer()
    private let body = CALayer()
    private var frame: Frame?
    private let shadow = CAGradientLayer()

    init() {
        shadow.type = .radial
        shadow.colors = [0.34, 0.26, 0].map { CGColor(gray: 0, alpha: $0) }
        shadow.locations = [0, 0.5, 1]
        shadow.startPoint = CGPoint(x: 0.5, y: 0.5)
        shadow.endPoint = CGPoint(x: 1, y: 1)
        layer.addSublayer(shadow)
        layer.addSublayer(body)
    }

    /// How tall her picture is at a place, in points.
    static func height(at place: Place, on ground: Ground) -> Double {
        ground.scale(at: place.z) / unit
    }

    /// Shows her at a place.
    func show(_ frame: Frame, at place: Place, on ground: Ground) {
        let feet = ground.point(of: place)
        let scale = ground.scale(at: place.z)
        let floor = ground.screen.height - feet.y  // layers count from the bottom
        let tall = Self.height(at: place, on: ground)
        self.frame = frame
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        body.contents = frame.surface
        body.frame = CGRect(
            x: feet.x - tall * Self.shape / 2, y: floor - tall * (1 - Self.soles),
            width: tall * Self.shape, height: tall
        )
        shadow.frame = CGRect(x: feet.x, y: floor, width: 0, height: 0)
            .insetBy(dx: -0.55 * scale, dy: -0.17 * scale)
        CATransaction.commit()
    }

    /// Lets go of the picture.
    func clear() {
        frame = nil
        body.contents = nil
    }

    /// Whether a point, up from the lower left corner, is on her body.
    func covers(_ point: CGPoint) -> Bool {
        guard let frame, body.frame.contains(point) else { return false }
        let x = (point.x - body.frame.minX) / body.frame.width
        let y = (body.frame.maxY - point.y) / body.frame.height
        return frame.opacity(x: x, y: y) > Self.solid
    }
}

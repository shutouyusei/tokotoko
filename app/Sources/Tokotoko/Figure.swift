import AppKit
import Frames
import Life

/// Her picture and her shadow on the screen.
@MainActor
final class Figure {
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

    /// Shows her where she is; her shadow stays on the ground.
    func show(_ frame: Frame, of walker: Walker, on ground: Ground) {
        let place = walker.place
        self.frame = frame
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        body.contents = frame.surface
        body.frame = up(Picture.box(at: place, lift: walker.lift, on: ground), on: ground)
        shadow.frame = up(Picture.shadow(at: place, on: ground), on: ground)
        CATransaction.commit()
    }

    /// The same box, up from the lower left corner as layers count.
    private func up(_ box: CGRect, on ground: Ground) -> CGRect {
        CGRect(x: box.minX, y: ground.screen.height - box.maxY, width: box.width, height: box.height)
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

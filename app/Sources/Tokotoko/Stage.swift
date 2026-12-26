import AppKit

/// What the mouse does to her; points run up from the lower left corner of the screen.
@MainActor
protocol StageDelegate: AnyObject {
    func grab(at point: CGPoint)
    func drag(to point: CGPoint)
    func letGo()
    func doubleClick()
}

/// A clear sheet over the whole screen that she is drawn on. Clicks pass through it except on her.
final class Stage: NSPanel {
    init(on screen: NSScreen, figure: CALayer, delegate: StageDelegate) {
        super.init(
            contentRect: screen.frame, styleMask: [.borderless, .nonactivatingPanel],
            backing: .buffered, defer: false
        )
        isOpaque = false
        backgroundColor = .clear
        hasShadow = false
        hidesOnDeactivate = false
        ignoresMouseEvents = true
        level = NSWindow.Level(rawValue: Int(CGWindowLevelForKey(.dockWindow)) + 1)
        collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle]
        contentView = StageView(figure: figure, delegate: delegate)
        setFrame(screen.frame, display: true)
    }
}

/// Holds her layers and passes the mouse on.
private final class StageView: NSView {
    /// Points the mouse must move before a press counts as a drag.
    private static let slack = 3.0

    private weak var delegate: StageDelegate?
    private var pressed: CGPoint?
    private var isDragging = false

    init(figure: CALayer, delegate: StageDelegate) {
        self.delegate = delegate
        super.init(frame: .zero)
        layer = CALayer()
        wantsLayer = true
        layer?.addSublayer(figure)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("not made from a file") }

    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    override func mouseDown(with event: NSEvent) {
        if event.clickCount == 2 {
            delegate?.doubleClick()
        } else {
            pressed = event.locationInWindow
        }
    }

    override func mouseDragged(with event: NSEvent) {
        guard let pressed else { return }
        let point = event.locationInWindow
        if !isDragging {
            guard hypot(point.x - pressed.x, point.y - pressed.y) > Self.slack else { return }
            isDragging = true
            delegate?.grab(at: pressed)
        }
        delegate?.drag(to: point)
    }

    override func mouseUp(with event: NSEvent) {
        if isDragging { delegate?.letGo() }
        (pressed, isDragging) = (nil, false)
    }
}

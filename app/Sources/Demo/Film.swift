import AppKit
import Life

/// Draws a film picture by picture: the desktop in a dark frame, with a line of text below it.
@MainActor
final class Film {
    /// Every so many frames of her motion make one picture.
    static let every = 2
    static let screen = CGSize(width: 1470, height: 956)
    private static let edge = 34.0
    private static let chin = 112.0
    private static let size = CGSize(width: screen.width + 2 * edge, height: screen.height + edge + chin)

    /// The mouse pointer and whether its button is down.
    struct Pointer {
        var at: CGPoint
        var isDown = false
    }

    private let frames: URL
    private let desktop: NSImage
    private let folder: URL
    private var count = 0

    init(_ name: String, frames: URL, desktop: NSImage, in folder: URL) throws {
        self.frames = frames
        self.desktop = desktop
        self.folder = folder.appendingPathComponent(name)
        try FileManager.default.createDirectory(at: self.folder, withIntermediateDirectories: true)
    }

    /// Takes one picture.
    ///
    /// - Parameters:
    ///   - her: Her, if she is there.
    ///   - letters: How much has been written in the window.
    ///   - clock: The time in the menu bar.
    ///   - dim: How far the picture has faded, from 0 to 1.
    func shoot(
        _ her: Walker?, on ground: Ground, letters: Int, clock: String, caption: String,
        pointer: Pointer? = nil, dim: Double = 0
    ) throws {
        let bitmap = NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: Int(Self.size.width), pixelsHigh: Int(Self.size.height),
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        let context = NSGraphicsContext(bitmapImageRep: bitmap)!.cgContext
        context.translateBy(x: 0, y: Self.size.height)
        context.scaleBy(x: 1, y: -1)
        NSGraphicsContext.current = NSGraphicsContext(cgContext: context, flipped: true)
        NSColor(srgbRed: 0.13, green: 0.16, blue: 0.25, alpha: 1).setFill()
        NSRect(origin: .zero, size: Self.size).fill()
        write(
            caption, at: CGPoint(x: Self.size.width / 2, y: Self.size.height - Self.chin / 2), size: 40,
            color: .white, isCentred: true)
        context.translateBy(x: Self.edge, y: Self.edge)
        NSBezierPath(roundedRect: NSRect(origin: .zero, size: Self.screen), xRadius: 12, yRadius: 12)
            .addClip()
        draw(desktop, in: NSRect(origin: .zero, size: Self.screen))
        write(
            clock, at: CGPoint(x: Self.screen.width - 60, y: 17), size: 15, color: Self.ink, isCentred: true)
        writeStory(letters)
        if let her { try draw(her, on: ground, in: context) }
        if let pointer { draw(pointer) }
        NSColor(srgbRed: 0.13, green: 0.16, blue: 0.25, alpha: dim).setFill()
        NSRect(origin: .zero, size: Self.screen).fill(using: .sourceOver)
        let name = String(format: "%04d.png", count)
        count += 1
        try bitmap.representation(using: .png, properties: [:])!.write(
            to: folder.appendingPathComponent(name))
    }

    // MARK: - parts of the picture

    private static let ink = NSColor(srgbRed: 0.17, green: 0.22, blue: 0.33, alpha: 1)

    private func draw(_ image: NSImage, in box: CGRect) {
        image.draw(
            in: box, from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true,
            hints: [.interpolation: NSNumber(value: NSImageInterpolation.high.rawValue)])
    }

    private func draw(_ her: Walker, on ground: Ground, in context: CGContext) throws {
        let file = frames.appendingPathComponent(Picture(of: her).file).appendingPathExtension("png")
        guard let picture = NSImage(contentsOf: file) else { throw CocoaError(.fileNoSuchFile) }
        let shadow = Picture.shadow(at: her.place, on: ground)
        let shades = [0.34, 0.26, 0].map { CGColor(gray: 0, alpha: $0) } as CFArray
        let gradient = CGGradient(colorsSpace: nil, colors: shades, locations: [0, 0.5, 1])!
        context.saveGState()
        context.translateBy(x: shadow.midX, y: shadow.midY)
        context.scaleBy(x: shadow.width / 2, y: shadow.height / 2)
        context.drawRadialGradient(
            gradient, startCenter: .zero, startRadius: 0, endCenter: .zero, endRadius: 1, options: [])
        context.restoreGState()
        draw(picture, in: Picture.box(at: her.place, lift: her.lift, on: ground))
    }

    private func draw(_ pointer: Pointer) {
        let arrow = NSBezierPath()
        let corners = [(0, 0), (0, 31), (7.5, 24.5), (12.5, 36), (18, 33.5), (13, 22.5), (23, 22)]
        for (index, corner) in corners.enumerated() {
            let point = CGPoint(x: pointer.at.x + corner.0 * 1.25, y: pointer.at.y + corner.1 * 1.25)
            if index == 0 { arrow.move(to: point) } else { arrow.line(to: point) }
        }
        arrow.close()
        if pointer.isDown {
            NSColor(srgbRed: 1, green: 0.78, blue: 0.3, alpha: 0.55).setFill()
            NSBezierPath(ovalIn: NSRect(x: pointer.at.x - 24, y: pointer.at.y - 24, width: 48, height: 48))
                .fill()
        }
        NSColor.white.setStroke()
        arrow.lineWidth = 5
        arrow.lineJoinStyle = .round
        arrow.stroke()
        Self.ink.setFill()
        arrow.fill()
    }

    /// Fills the window with words, as bars, and puts the cursor behind the last one.
    private func writeStory(_ letters: Int) {
        let words = [7, 4, 9, 3, 6, 8, 5, 10, 4, 7, 3, 8, 6, 5, 9]
        var (x, y, left, index) = (124.0, 196.0, letters, 0)
        while left > 0 {
            let word = words[index % words.count]
            if x + Double(word) * 9 > 768 || index % 23 == 22 { (x, y) = (124, y + 34) }
            let shown = min(left, word)
            NSColor(srgbRed: 0.78, green: 0.83, blue: 0.94, alpha: 1).setFill()
            let bar = NSRect(x: x, y: y, width: Double(shown) * 9, height: 13)
            NSBezierPath(roundedRect: bar, xRadius: 6.5, yRadius: 6.5).fill()
            (x, left, index) = (x + Double(shown) * 9 + 11, left - shown, index + 1)
        }
        Self.ink.setFill()
        NSRect(x: x - 5, y: y - 5, width: 2.5, height: 23).fill()
    }

    private func write(_ text: String, at point: CGPoint, size: Double, color: NSColor, isCentred: Bool) {
        let font = NSFont(name: "Avenir Next Demi Bold", size: size) ?? .boldSystemFont(ofSize: size)
        let line = NSAttributedString(string: text, attributes: [.font: font, .foregroundColor: color])
        let box = line.size()
        line.draw(at: CGPoint(x: isCentred ? point.x - box.width / 2 : point.x, y: point.y - box.height / 2))
    }
}

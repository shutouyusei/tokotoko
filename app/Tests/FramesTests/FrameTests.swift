import CoreGraphics
import Foundation
import Testing

@testable import Frames

struct FrameTests {
    /// A clear picture whose upper left quarter is solid red.
    private func sample(width: Int, height: Int) -> CGImage {
        let context = CGContext(
            data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: 0,
            space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        context.setFillColor(CGColor(srgbRed: 1, green: 0, blue: 0, alpha: 1))
        context.fill(CGRect(x: 0, y: height / 2, width: width / 2, height: height / 2))
        return context.makeImage()!
    }

    @Test(arguments: [(FrameSize.small, 300, 400), (.large, 600, 800)])
    func comesBackAsItWasPacked(size: FrameSize, width: Int, height: Int) throws {
        let packed = try #require(try Frame.pack(sample(width: 600, height: 800), as: size))
        let frame = try #require(Frame(packed: packed))
        #expect(frame.surface.width == width)
        #expect(frame.surface.height == height)
        #expect(frame.opacity(x: 0.25, y: 0.25) == 1)
        for (x, y) in [(0.75, 0.25), (0.25, 0.75), (0.75, 0.75), (1, 0), (-0.5, 0.2), (0.2, 7)] {
            #expect(frame.opacity(x: x, y: y) == 0)
        }
        let first = UnsafeRawBufferPointer(start: frame.surface.baseAddress, count: 4)
        #expect(Array(first) == [0, 0, 255, 255])
    }

    @Test func becomesAnImageWithTheSamePixels() throws {
        let packed = try #require(try Frame.pack(sample(width: 602, height: 800), as: .large))
        let frame = try #require(Frame(packed: packed))
        let image = try #require(frame.image())
        #expect(try Frame.pack(image, as: .large) == packed)
    }

    @Test func refusesBrokenData() throws {
        let packed = try #require(try Frame.pack(sample(width: 60, height: 80), as: .large))
        #expect(Frame(packed: Data()) == nil)
        #expect(Frame(packed: packed.prefix(8)) == nil)
        #expect(Frame(packed: packed.prefix(packed.count / 2)) == nil)
        #expect(Frame(packed: Data(repeating: 255, count: 500)) == nil)
    }

    @Test func choosesTheSmallestSharpSize() {
        #expect(FrameSize(for: 250) == .small)
        #expect(FrameSize(for: 400) == .small)
        #expect(FrameSize(for: 401) == .large)
    }
}

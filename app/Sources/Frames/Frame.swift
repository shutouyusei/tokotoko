import Compression
import CoreGraphics
import Foundation
import IOSurface

/// The sizes in which a picture can be kept.
public enum FrameSize: String, CaseIterable, Sendable {
    /// 400 pixels high.
    case small
    /// As high as it was rendered.
    case large

    public static let smallHeight = 400

    /// The sizes in which a picture is there; one that is only seen close up is never drawn small.
    public static func kept(isCloseUp: Bool) -> [FrameSize] {
        isCloseUp ? [.large] : allCases
    }

    /// The size that is sharp enough for a height in pixels.
    public init(for height: Double, isCloseUp: Bool = false) {
        self = !isCloseUp && height <= Double(Self.smallHeight) ? .small : .large
    }
}

/// A picture unpacked in memory.
///
/// Packed, it is its width and height as 32-bit little-endian numbers and its pixels compressed with
/// LZFSE. That takes more room than WebP, but a tenth of the time to unpack, which counts at 30
/// pictures a second.
public final class Frame: @unchecked Sendable {  // nothing changes once it is made
    private static let header = 8
    private static let layout = CGBitmapInfo(
        rawValue: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)
    private static let format = 0x4247_5241  // "BGRA"
    /// Position of alpha among the four bytes of a pixel.
    private static let alpha = 3
    /// No picture is larger than this on a side; a larger one means the file is broken.
    private static let most = 8192

    /// The pixels, where the graphics processor can read them: showing them takes no copy.
    public let surface: IOSurface

    /// - Returns: `nil` when the data are not a packed picture.
    public init?(packed: Data) {
        guard packed.count > Self.header else { return nil }
        func number(at offset: Int) -> Int {
            packed.dropFirst(offset).prefix(4).reversed().reduce(0) { $0 << 8 | Int($1) }
        }
        let (width, height) = (number(at: 0), number(at: 4))
        guard 1...Self.most ~= width, 1...Self.most ~= height else { return nil }
        let row = width * 4
        let pixels = UnsafeMutablePointer<UInt8>.allocate(capacity: row * height)
        defer { pixels.deallocate() }
        let count = packed.dropFirst(Self.header).withUnsafeBytes { source in
            compression_decode_buffer(
                pixels, row * height,
                source.bindMemory(to: UInt8.self).baseAddress!, source.count, nil, COMPRESSION_LZFSE)
        }
        guard count == row * height,
            let surface = IOSurface(properties: [
                .width: width, .height: height, .bytesPerElement: 4, .pixelFormat: Self.format,
            ])
        else { return nil }
        if let space = CGColorSpace(name: CGColorSpace.sRGB)?.copyPropertyList() {
            IOSurfaceSetValue(surface, kIOSurfaceColorSpace, space)
        }
        surface.lock(options: [], seed: nil)
        for line in 0..<height {
            memcpy(surface.baseAddress + line * surface.bytesPerRow, pixels + line * row, row)
        }
        surface.unlock(options: [], seed: nil)
        self.surface = surface
    }

    /// Packs a picture, made smaller if need be.
    ///
    /// - Returns: `nil` when there is no memory for it.
    public static func pack(_ picture: CGImage, as size: FrameSize) throws -> Data? {
        let height = size == .small ? min(FrameSize.smallHeight, picture.height) : picture.height
        let width = Int((Double(picture.width * height) / Double(picture.height)).rounded())
        guard
            let space = CGColorSpace(name: CGColorSpace.sRGB),
            let context = CGContext(
                data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4,
                space: space, bitmapInfo: layout.rawValue)
        else { return nil }
        context.interpolationQuality = .high
        context.draw(picture, in: CGRect(x: 0, y: 0, width: width, height: height))
        guard let data = context.data else { return nil }
        even(out: data.assumingMemoryBound(to: UInt8.self), width: width, height: height)
        var packed = Data()
        for number in [width, height] {
            withUnsafeBytes(of: UInt32(number).littleEndian) { packed.append(contentsOf: $0) }
        }
        let pixels = NSData(bytes: data, length: width * height * 4)
        packed.append(try pixels.compressed(using: .lzfse) as Data)
        return packed
    }

    /// Gives a pixel the colour of the one before it or above it where they differ by one step of 255 at most.
    /// Nobody sees that, but equal pixels pack better. It is always the first colour that counts, so nothing adds up.
    private static func even(out pixels: UnsafeMutablePointer<UInt8>, width: Int, height: Int) {
        let row = width * 4
        for offset in stride(from: 0, to: row * height, by: 4) where pixels[offset + alpha] > 0 {
            let before = offset % row > 0 ? offset - 4 : nil
            let above = offset >= row ? offset - row : nil
            for other in [before, above].compactMap({ $0 }) {
                let isNear = (0..<alpha).allSatisfy {
                    abs(Int(pixels[other + $0]) - Int(pixels[offset + $0])) <= 1
                }
                guard isNear, pixels[other + alpha] == pixels[offset + alpha] else { continue }
                for part in 0..<alpha { pixels[offset + part] = pixels[other + part] }
                break
            }
        }
    }

    /// A copy of the picture for places that cannot show a surface.
    public func image() -> CGImage? {
        surface.lock(options: .readOnly, seed: nil)
        let pixels = Data(bytes: surface.baseAddress, count: surface.bytesPerRow * surface.height)
        surface.unlock(options: .readOnly, seed: nil)
        guard
            let space = CGColorSpace(name: CGColorSpace.sRGB),
            let provider = CGDataProvider(data: pixels as CFData)
        else { return nil }
        return CGImage(
            width: surface.width, height: surface.height, bitsPerComponent: 8, bitsPerPixel: 32,
            bytesPerRow: surface.bytesPerRow, space: space, bitmapInfo: Self.layout, provider: provider,
            decode: nil, shouldInterpolate: true, intent: .defaultIntent)
    }

    /// How solid the picture is at a point; both run from 0 to 1, down from the upper left corner.
    public func opacity(x: Double, y: Double) -> Double {
        let (column, line) = (Int(x * Double(surface.width)), Int(y * Double(surface.height)))
        guard 0..<surface.width ~= column, 0..<surface.height ~= line else { return 0 }
        surface.lock(options: .readOnly, seed: nil)
        defer { surface.unlock(options: .readOnly, seed: nil) }
        let offset = line * surface.bytesPerRow + column * 4 + Self.alpha
        return Double(surface.baseAddress.load(fromByteOffset: offset, as: UInt8.self)) / 255
    }
}

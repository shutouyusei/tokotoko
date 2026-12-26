import Foundation
import Frames
import ImageIO

/// Packs rendered pictures for the app.
/// Usage: PackFrames FROM TO PICTURE...   (pictures as paths below FROM, for example walk/0_000.webp)

enum Fault: Error {
    case usage
    case unreadable(String)
}

let arguments = CommandLine.arguments
guard arguments.count > 3 else { throw Fault.usage }
let (from, to) = (URL(fileURLWithPath: arguments[1]), URL(fileURLWithPath: arguments[2]))
for name in arguments[3...] {
    let source = CGImageSourceCreateWithURL(from.appendingPathComponent(name) as CFURL, nil)
    guard let picture = source.flatMap({ CGImageSourceCreateImageAtIndex($0, 0, nil) }) else {
        throw Fault.unreadable(name)
    }
    let place = to.appendingPathComponent(name).deletingPathExtension()
    try FileManager.default.createDirectory(
        at: place.deletingLastPathComponent(), withIntermediateDirectories: true)
    for size in FrameSize.allCases {
        guard let packed = try Frame.pack(picture, as: size) else { throw Fault.unreadable(name) }
        try packed.write(to: place.appendingPathExtension(size.rawValue))
    }
}

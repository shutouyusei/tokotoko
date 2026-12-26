import Foundation
import Frames
import ImageIO

/// Packs what `model/frames.py` has made for the app.
/// Usage: PackFrames FROM TO   (FROM holds clips.json and the pictures as MOTION/DIRECTION_FRAME.png)

enum Fault: Error {
    case usage
    case noPictures(in: String)
    case unreadable(String)
}

let files = FileManager.default
guard CommandLine.arguments.count == 3 else { throw Fault.usage }
let (from, to) = (
    URL(fileURLWithPath: CommandLine.arguments[1]), URL(fileURLWithPath: CommandLine.arguments[2])
)
try files.createDirectory(at: to, withIntermediateDirectories: true)
try files.copyItem(at: from.appendingPathComponent("clips.json"), to: to.appendingPathComponent("clips.json"))

let pictures = try files.subpathsOfDirectory(atPath: from.path).filter { $0.hasSuffix(".png") }
guard !pictures.isEmpty else { throw Fault.noPictures(in: from.path) }
for name in pictures {
    let source = CGImageSourceCreateWithURL(from.appendingPathComponent(name) as CFURL, nil)
    guard let picture = source.flatMap({ CGImageSourceCreateImageAtIndex($0, 0, nil) }) else {
        throw Fault.unreadable(name)
    }
    let place = to.appendingPathComponent(name).deletingPathExtension()
    try files.createDirectory(at: place.deletingLastPathComponent(), withIntermediateDirectories: true)
    for size in FrameSize.allCases {
        guard let packed = try Frame.pack(picture, as: size) else { throw Fault.unreadable(name) }
        try packed.write(to: place.appendingPathExtension(size.rawValue))
    }
}

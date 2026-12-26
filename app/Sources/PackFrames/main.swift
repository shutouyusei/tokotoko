import Foundation
import Frames
import ImageIO
import Life

/// Packs what `model/frames.py` has made for the app: every picture that clips.json calls for, and nothing else.
/// Usage: PackFrames FROM TO   (FROM holds clips.json and the pictures as MOTION/DIRECTION_FRAME.png)

enum Fault: Error {
    case usage
    case missing(String)
    case unpackable(String)
}

let files = FileManager.default
guard CommandLine.arguments.count == 3 else { throw Fault.usage }
let (from, to) = (
    URL(fileURLWithPath: CommandLine.arguments[1]), URL(fileURLWithPath: CommandLine.arguments[2])
)
let list = try Data(contentsOf: from.appendingPathComponent("clips.json"))
for picture in Picture.all(of: try Clips(json: list)) {
    let png = from.appendingPathComponent(picture.file).appendingPathExtension("png")
    let source = CGImageSourceCreateWithURL(png as CFURL, nil)
    guard let image = source.flatMap({ CGImageSourceCreateImageAtIndex($0, 0, nil) }) else {
        throw Fault.missing(png.path)
    }
    let place = to.appendingPathComponent(picture.file)
    try files.createDirectory(at: place.deletingLastPathComponent(), withIntermediateDirectories: true)
    for size in FrameSize.allCases {
        guard let packed = try Frame.pack(image, as: size) else { throw Fault.unpackable(png.path) }
        try packed.write(to: place.appendingPathExtension(size.rawValue))
    }
}
try list.write(to: to.appendingPathComponent("clips.json"))

import Foundation
import Frames
import Life
import os

/// Reads the pictures, ahead of time where it can.
final class FrameStore: Sendable {
    private struct Key: Hashable {
        let picture: Picture
        let size: FrameSize
    }

    /// Pictures kept; the ones made ready first go first.
    private static let room = 12

    private let folder: URL
    private let ready = OSAllocatedUnfairLock(initialState: [(key: Key, frame: Frame)]())
    private let queue = DispatchQueue(label: "frames", qos: .userInitiated)

    init(folder: URL) {
        self.folder = folder
    }

    /// The picture for a height in pixels, read now if it was not made ready before.
    func frame(_ picture: Picture, height: Double) -> Frame? {
        let key = Key(picture: picture, size: FrameSize(for: height, isCloseUp: picture.motion.isCloseUp))
        if let frame = ready.withLock({ $0.first { $0.key == key }?.frame }) { return frame }
        guard let frame = read(picture, as: key.size) else { return nil }
        ready.withLock { ready in
            ready.append((key, frame))
            ready.removeFirst(max(0, ready.count - Self.room))
        }
        return frame
    }

    /// Reads a picture without keeping it.
    func read(_ picture: Picture, as size: FrameSize) -> Frame? {
        let file = folder.appendingPathComponent(picture.file).appendingPathExtension(size.rawValue)
        return (try? Data(contentsOf: file)).flatMap(Frame.init(packed:))
    }

    /// Forgets all pictures, also those that are still being made ready.
    func clear() {
        queue.async { self.ready.withLock { $0.removeAll() } }
    }

    /// Reads pictures ahead of time without holding up the caller.
    func prepare(_ pictures: [Picture], height: Double) {
        queue.async { for picture in pictures { _ = self.frame(picture, height: height) } }
    }
}

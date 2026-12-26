import CoreGraphics
import Testing

@testable import Life

struct PictureTests {
    @Test func namesTheFilesAsTheModelDoes() {
        #expect(Picture(motion: .walk, turn: 0, frame: 0).file == "walk/0_000")
        #expect(Picture(motion: .walk, turn: 23, frame: 7).file == "walk/22.5_007")
        #expect(Picture(motion: .walk, turn: -22.5, frame: 23).file == "walk/337.5_023")
        #expect(Picture(motion: .walk, turn: 179, frame: 1).file == "walk/180_001")
        #expect(Picture(motion: .sitDown, turn: 90, frame: 12).file == "sit_down/0_012")
    }

    @Test func standsOnHerPlace() {
        let ground = Ground(screen: CGSize(width: 1470, height: 956), top: 33, bottom: 0)
        for place in [Place(x: 0, z: 6), Place(x: 1.5, z: 10), Place(x: -3, z: 16)] {
            let feet = ground.point(of: place)
            let box = Picture.box(at: place, on: ground)
            let shadow = Picture.shadow(at: place, on: ground)
            #expect(abs(box.midX - feet.x) < 1e-9)
            #expect(box.minY < feet.y && feet.y < box.maxY)
            #expect(abs(box.width / box.height - 0.75) < 1e-9)
            #expect(abs(shadow.midX - feet.x) < 1e-9 && abs(shadow.midY - feet.y) < 1e-9)
        }
        let near = Picture.box(at: Place(x: 0, z: 6), on: ground)
        let far = Picture.box(at: Place(x: 0, z: 16), on: ground)
        #expect(near.height > far.height)
    }

    @Test func listsEveryPictureOnce() throws {
        let clips = try sampleClips()
        let all = Picture.all(of: clips)
        let frames = Motion.allCases.map { clips[$0].ahead.count * ($0 == .walk ? 16 : 1) }
        #expect(all.count == frames.reduce(0, +))
        #expect(Set(all.map(\.file)).count == all.count)
    }
}

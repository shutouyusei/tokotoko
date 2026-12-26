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

    @Test func listsEveryPictureOnce() throws {
        let clips = try sampleClips()
        let all = Picture.all(of: clips)
        let frames = Motion.allCases.map { clips[$0].ahead.count * ($0 == .walk ? 16 : 1) }
        #expect(all.count == frames.reduce(0, +))
        #expect(Set(all.map(\.file)).count == all.count)
    }
}

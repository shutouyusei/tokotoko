// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "Tokotoko",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Life"),
        .target(name: "Frames"),
        .executableTarget(name: "Tokotoko", dependencies: ["Life", "Frames"]),
        .executableTarget(name: "PackFrames", dependencies: ["Frames"]),
        .testTarget(name: "LifeTests", dependencies: ["Life"]),
        .testTarget(name: "FramesTests", dependencies: ["Frames"]),
        .testTarget(name: "TokotokoTests", dependencies: ["Tokotoko"]),
    ]
)

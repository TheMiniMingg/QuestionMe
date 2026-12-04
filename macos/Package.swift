// swift-tools-version:5.9
// The QuestionMe Mac app: a window over the `questionme` command line. See README.md.
import PackageDescription

let package = Package(
    name: "QuestionMe",
    platforms: [.macOS(.v13)],
    products: [
        .executable(name: "QuestionMe", targets: ["QuestionMe"]),
    ],
    targets: [
        // Everything that needs no window: running the command line, reading its report,
        // installing it, the app's words in English and Chinese. Tested with `swift test`.
        .target(name: "QuestionMeCore", path: "Sources/QuestionMeCore"),
        .executableTarget(
            name: "QuestionMe",
            dependencies: ["QuestionMeCore"],
            path: "Sources/QuestionMe"
        ),
        .testTarget(
            name: "QuestionMeCoreTests",
            dependencies: ["QuestionMeCore"],
            path: "Tests/QuestionMeCoreTests"
        ),
    ]
)

// swift-tools-version: 6.2

import PackageDescription

let package = Package(
    name: "MaiaEmbedded",
    platforms: [
        .iOS(.v26),
        .macOS(.v26),
    ],
    products: [
        .library(name: "MaiaEmbedded", targets: ["MaiaEmbedded"]),
        .library(name: "MaiaUCI", targets: ["MaiaUCI"]),
        .library(name: "MaiaBenchmarkSupport", targets: ["MaiaBenchmarkSupport"]),
        .executable(name: "maia-benchmark", targets: ["MaiaBenchmarkCLI"]),
        .executable(name: "maia-uci", targets: ["MaiaCLI"]),
        .executable(name: "maia-smoke", targets: ["MaiaSmoke"]),
        .executable(name: "maia-soak", targets: ["MaiaSoak"]),
    ],
    dependencies: [
        .package(url: "https://github.com/Trickfest/SwiftChessTools.git", from: "1.4.0"),
    ],
    targets: [
        // The release archive assembles the native slices from Microsoft's pinned NuGet package.
        .binaryTarget(
            name: "onnxruntime",
            url: "https://github.com/Trickfest/ONNXRuntimeAppleArtifacts/releases/download/v1.24.2/onnxruntime-1.24.2-nuget-apple.zip",
            checksum: "99d4d32b79e4c951a45e322e3c4c5eb08171d9b0199b68dd5c0d4c11a9e32c1d"
        ),
        .target(
            name: "OnnxRuntimeBindings",
            dependencies: ["onnxruntime"],
            path: "ThirdParty/ONNXRuntime/objectivec",
            // Keep private C++ headers out of Objective-C symbol extraction for DocC.
            exclude: [
                "cxx_api.h", "cxx_utils.h", "error_utils.h", "ort_enums_internal.h",
                "ort_env_internal.h", "ort_session_internal.h", "ort_value_internal.h",
            ],
            cxxSettings: [.define("SPM_BUILD")],
            linkerSettings: [
                // The NuGet iOS slices are static and need these system frameworks.
                .linkedFramework("Foundation", .when(platforms: [.iOS])),
                .linkedFramework("CoreFoundation", .when(platforms: [.iOS])),
                .linkedFramework("CoreML", .when(platforms: [.iOS])),
            ]
        ),
        .target(name: "MaiaEmbedded", dependencies: [
            .product(name: "ChessCore", package: "SwiftChessTools"),
            "OnnxRuntimeBindings",
        ]),
        .target(name: "MaiaUCI", dependencies: ["MaiaEmbedded"]),
        .target(name: "MaiaBenchmarkSupport", dependencies: ["MaiaEmbedded", "MaiaUCI", .product(name: "ChessCore", package: "SwiftChessTools")], resources: [.copy("Resources/reference.json")]),
        .executableTarget(name: "MaiaBenchmarkCLI", dependencies: ["MaiaBenchmarkSupport"]),
        .executableTarget(name: "MaiaCLI", dependencies: ["MaiaUCI"]),
        .executableTarget(name: "MaiaSmoke", dependencies: ["MaiaUCI", "MaiaBenchmarkSupport"]),
        .executableTarget(name: "MaiaSoak", dependencies: ["MaiaUCI", "MaiaBenchmarkSupport"]),
        .testTarget(name: "MaiaUCITests", dependencies: ["MaiaUCI", "MaiaEmbedded"]),
        .testTarget(name: "MaiaEmbeddedTests", dependencies: ["MaiaEmbedded", "MaiaBenchmarkSupport"]),
    ],
    cxxLanguageStandard: .cxx17
)

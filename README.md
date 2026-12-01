# MaiaEmbedded

MaiaEmbedded runs Maia-3 79M in-process from an iOS, iPadOS or macOS app. A
native Swift API returns human-move probabilities and selects moves; `MaiaUCI`
wraps the same core for clients that already speak UCI.

Maia predicts human play at requested Lichess rating levels. Its
probabilities and human-game outcomes have different meanings from searched
engine evaluations. Releases contain source; consumers build the package locally.

## Before you start

- **License:** AGPL-3.0-only package/model, with MIT dependencies and preserved
  upstream notices. See [Licensing](#licensing).
- **Requirements:** Xcode 26+ with Swift 6.2+ and an Apple silicon Mac.
  Targets are iOS/iPadOS 26+, arm64 iOS simulators, and macOS 26+ on arm64.
- **Model:** explicitly provision the pinned 316 MB FP32 ONNX export. The
  library accepts a caller-owned local URL and never downloads during inference.
- **Memory:** the October 2026 physical-device measurements peaked around
  754–756 MiB on the tested mobile devices. See the runtime source and
  measurement conditions in [Benchmarks](Docs/Benchmarks.md).

## Installation

### Add MaiaEmbedded to an app

In Xcode, choose **File > Add Package Dependencies** and enter
`https://github.com/Trickfest/MaiaEmbedded.git`. Select version 2.2.0 or later in
the 2.x release line and add `MaiaEmbedded` for direct calls or `MaiaUCI` for an
in-process UCI adapter. Set the macOS app's build architecture to `arm64`.
A Swift package manifest can specify the same URL:

```swift
dependencies: [
    .package(url: "https://github.com/Trickfest/MaiaEmbedded.git", from: "2.2.0"),
],
targets: [.target(name: "MyApp", dependencies: [
    .product(name: "MaiaEmbedded", package: "MaiaEmbedded"),
    .product(name: "MaiaUCI", package: "MaiaEmbedded"),
])]
```

SwiftPM downloads the pinned ONNX Runtime 1.24.2 XCFramework from the public
[runtime artifact release](https://github.com/Trickfest/ONNXRuntimeAppleArtifacts/releases/tag/v1.24.2)
and verifies its SHA-256 against `Package.swift`. The archive is assembled from
Microsoft's official NuGet package. SwiftPM compiles the vendored Objective-C
bindings from source, and the app loads the separately downloaded model from a
local file. See [Provenance](Docs/Provenance.md) for the source and licenses.

### Build from a checkout

```sh
git clone --branch v2.2.0 --depth 1 https://github.com/Trickfest/MaiaEmbedded.git
cd MaiaEmbedded
swift build
```

The checkout also works as a local Swift package when developing MaiaEmbedded
alongside an app. Package builds and asset-independent tests resolve the same
runtime as URL-based consumers. Supply the model when running real inference.

### Upgrade an existing integration

Update the version requirement to include 2.2.0 and resolve the package graph
again. This adds rating comparison and a shared-session UCI initializer. Existing
predictions and UCI play remain compatible. Continue using the same verified
model download and the `MaiaEmbedded` and `MaiaUCI` products.

If upgrading from a 2.0 local checkout, switch to the Git URL shown above or
check out the new tag. SwiftPM now provisions the runtime during package
resolution, so remove the earlier runtime provisioning build step.

## Quick start with Swift Package Manager

### Predict and select through Swift

```swift
import MaiaEmbedded

let session = MaiaSession(configuration: .init(modelURL: localModelURL))
try await session.prepare()
let request = MaiaRequest(
    initialFEN: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    moves: ["e2e4"], useHistory: true, selfRating: 1400, opponentRating: 1800)
let prediction = try await session.predict(request)
for move in prediction.rankedMoves.prefix(5) {
    print(move, prediction.probabilities[move]!)
}
let selection = try MaiaSampler.select(from: prediction, options: .init(seed: 42))
print(selection.move as Any)
await session.unload()
```

Applications should observe the throwing task, present errors and unload
on success **and** failure. See [Examples](Docs/Examples.md) for that pattern and
[Architecture](Docs/Architecture.md) for all input, sampling and outcome contracts.

When sampling a series of moves, retain a `MaiaSeededGenerator` and pass it to
`MaiaSampler.select(from:options:using:)`. A fixed `options.seed` restarts the
random stream on each direct select call.

### Compare ratings for one position

Use `session.compare(_:ratings:)` with a prepared session and one or more
`MaiaRatingPair` values. The session replays the line and encodes the board
once, then returns a full legal-move prediction for each pair in input order.
Keep the opponent's rating fixed to compare how the side to move is predicted
to play at different Lichess levels. See [the comparison example](Docs/Examples.md#compare-move-likelihoods-across-ratings).

### Send UCI commands

```swift
import MaiaEmbedded
import MaiaUCI

let engine = MaiaEngine(configuration: .init(model: .init(modelURL: localModelURL))) {
    line in print(line) // Forward to the host's ordered protocol handling.
}
try engine.start()
engine.sendCommand("uci")
```

Keep the engine alive and drive the sequence from its output callback: after
`uciok`, send `isready`; after `readyok`, send a `position` command followed by
`go`. Observe the resulting `bestmove` before changing position. When the feature
closes, `await engine.shutdown()` to drain callbacks and release native resources.
`start()` opens the protocol; it does not load the model. The callback runs off
the main actor and should return promptly. A complete example with a response
deadline and cleanup on failure is in [Examples](Docs/Examples.md).

## Runtime assets

```sh
Scripts/download-model.sh
```

Run the helper from a clone of this repository. It verifies byte count/SHA-256
and installs the ignored file under
`Resources/Models`. Bundle that file in an app or place a verified copy in
app-owned storage. The runtime independently verifies it before loading. Keep
it stable until unload. Only the pinned 79M export is supported; changing a
model requires a new compatibility/correctness qualification.

[Provenance](Docs/Provenance.md) records source, checkpoint, export, runtime and
reference-tool identities. See [Updating Maia](Docs/UpdatingMaia.md) before
changing any of them.

## Lifecycle and threading

`MaiaSession` is an actor that serializes model ownership and inference away
from the UI actor. Use one prepared session for successive positions and rating comparisons.
`prepare()` is idempotent, and `unload()` permits preparation again. Cancellation
is checked before and after native work; it cannot forcibly interrupt a kernel.
Direct clients own their screen/request generation checks.

`MaiaEngine` owns ordered command and callback queues. Its `stop()` closes the
current protocol generation and schedules cleanup; `shutdown()` also awaits
cleanup and callback drainage. It is restartable. It does not redirect process
standard streams and does not share the other wrappers' single-stream-owner
restriction. Independent sessions each retain a large model. Use
`MaiaEngine(session:lineHandler:)` to share the host's direct API session with
UCI play. The host awaits adapter shutdown and any outstanding direct calls
before unloading the shared session. See [UCI lifecycle](Docs/UCI.md#lifecycle).

## Reference app

`Examples/MaiaBenchmark` is the iPhone/iPad/Mac reference harness: direct API,
two-rating probabilities, UCI checks and measured inference benchmarks. It is
not a complete chess trainer. [SwiftChessDemo](https://github.com/Trickfest/SwiftChessDemo)
demonstrates Maia beside Stockfish and Arasan. Follow the Demo's setup instructions for its app-owned model.

## Testing and troubleshooting

```sh
Scripts/validate.sh
swift run maia-smoke --output .build/package.json
swift run maia-soak --iterations 200
swift run maia-uci --model Resources/Models/maia3-79m.onnx
```

Download the model before running this gate. SwiftPM handles the runtime
download and checksum verification. The gate covers Debug, Release and Thread
Sanitizer tests, actual-model reference/API/UCI checks, CLI protocol, soak,
benchmark and unsigned platform builds. [Benchmarks](Docs/Benchmarks.md) reports
latency and memory measured on physical Apple hardware. [Testing](Docs/Testing.md) explains how to run checks
and reproduce measurements;
[Troubleshooting](Docs/Troubleshooting.md) covers assets, lifecycle and scores.
GitHub-hosted validation is optional; no workflow is required or automatically run.

## Maintenance and provenance

- [Architecture](Docs/Architecture.md): modules, inputs, outcomes, sampling and ownership
- [Examples](Docs/Examples.md): direct/UCI lifecycle and command-line tools
- [UCI](Docs/UCI.md): options and supported protocol
- [Testing](Docs/Testing.md): local and device validation
- [Provenance](Docs/Provenance.md), [Updating Maia](Docs/UpdatingMaia.md): upstream/assets
- [Benchmarks](Docs/Benchmarks.md): physical hardware, latency, memory and methodology

## Licensing

Project-owned source is **AGPL-3.0-only**, as are the adapted upstream Maia code
and separately provisioned model. See [LICENSE](LICENSE),
[third-party notices](THIRD_PARTY_NOTICES.md) and [Provenance](Docs/Provenance.md).
ONNX Runtime and SwiftChessTools retain their MIT licenses. This is independent
work, not an official CSSLab or Mobile Maia release. Preserve the source/model
licenses and their corresponding-source obligations when distributing derived
packages or applications.

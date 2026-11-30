# Troubleshooting

| Symptom | Action |
| --- | --- |
| Model missing / example build cannot copy it | Run `Scripts/download-model.sh`; use its resulting local URL or bundle copy. |
| Incompatible size/hash/schema | Restore the pinned export. Renaming another Maia model does not make it compatible. |
| Package cannot find ChessCore | Resolve the public SwiftChessTools dependency; remove unintended local overrides and retry package resolution. |
| SwiftPM cannot download the ONNX Runtime archive | Confirm that GitHub Release assets are reachable from the build environment. Resolve again after connectivity is restored. |
| Runtime download stalls at a macOS Keychain prompt | Respond to the prompt or run `swift build --disable-keychain --disable-netrc` for anonymous resolution of public dependencies. In an automated Xcode CLI build, `-packageAuthorizationProvider netrc` selects the netrc provider in place of Keychain. |
| SwiftPM reports a runtime checksum mismatch | Retry with [fresh package caches](Testing.md#package-tests). If the error persists, report the version and the URL SwiftPM tried to download so the asset can be verified against the manifest. |
| SwiftPM asks for a local `onnxruntime.xcframework` or tries Microsoft's original Swift package | Check the resolved MaiaEmbedded version and follow the [upgrade steps](../README.md#upgrade-an-existing-integration). |
| Rebuilding the runtime archive fails verification | Follow the [artifact build instructions](https://github.com/Trickfest/ONNXRuntimeAppleArtifacts/tree/v1.24.2#reproduce-the-archive). |
| A macOS build requests `x86_64` | Set your host application's macOS Architectures to `arm64`. The NuGet runtime's macOS slice targets Apple silicon. |
| notLoaded | Await `prepare()` before direct predict/select. UCI clients await readyok. |
| isready never completes | Check MaiaEmbedded error lines and startup timeout; no readyok is sent after failed preparation. |
| go movetime/depth gives immediate result | Maia runs one inference. These controls do not add search or calibrate Elo. |
| Moves repeat | Temperature 0 is deterministic; repeating a direct-call seed restarts sampling. Retain a generator for a sequence. |
| No cp evaluation / one-move PV | Expected default. Maia emits human-move probabilities. OutcomeScores is opt-in and has different semantics. |
| Cancel does not instantly free memory | Native kernels finish before cancellation/unload. Await shutdown and avoid overlapping loaded models. Allocators may retain pages. |
| New screen receives an old result | Keep a request/generation identity in the UI and reject replaced operations. UCI also invalidates internal request identities. |
| Simulator device is unavailable | Use `xcrun simctl list devices available` and pass an installed destination/UDID. |
| Physical signing/lock/trust prompt | Configure local signing, connect and unlock the device, and complete its trust prompt. |

Do not compare host simulator timings to actual mobile performance. Keep logs,
weights, DerivedData, signing files and device identifiers out of commits.

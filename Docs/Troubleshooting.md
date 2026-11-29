# Troubleshooting

| Symptom | Action |
| --- | --- |
| Model missing / example build cannot copy it | Run `Scripts/download-model.sh`; use its resulting local URL or bundle copy. |
| Incompatible size/hash/schema | Restore the pinned export. Renaming another Maia model does not make it compatible. |
| Package cannot find ChessCore | Resolve the public SwiftChessTools dependency; remove unintended local overrides and retry package resolution. |
| SwiftPM cannot find `onnxruntime.xcframework` | Run `python3 Scripts/provision-onnx-runtime.py` from the local MaiaEmbedded checkout before resolving Swift packages. Repeat it if you cleared `.build`. |
| Runtime receipt or framework validation fails | Move `.build/onnx-runtime/onnxruntime.xcframework` aside and run the provisioner again. This also upgrades a framework left over from the early provisioning prototype. |
| Cached NuGet archive fails verification | Move the reported file out of `.build/onnx-runtime/downloads/` and rerun the provisioner to fetch a verified copy. An existing copy can also be supplied with `--archive`. |
| Xcode still tries to resolve Microsoft's Swift package | Replace the MaiaEmbedded 1.x remote reference with the provisioned 2.0 checkout and resolve packages again. Follow the [migration steps](../README.md#migrate-from-1x). |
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

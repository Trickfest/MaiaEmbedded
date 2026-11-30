# Provenance and model assets

## Source and model identities

The exact source/checkpoint/export identities, byte counts and SHA-256 values
are recorded in [the model manifest](../Resources/Models/maia3-79m.json).

- **CSSLab Maia-3 source:** revision `1e13597c42d4858b7cfd7cfdae01e297263364b2`
  of https://github.com/CSSLab/maia3. Its tokenizer, history padding, move
  vocabulary and Black mirroring define the adapted Swift encoding. Preserve
  [its AGPL license](../ThirdParty/Maia3/LICENSE).
- **Original 79M checkpoint:** revision `a107d6ceb7b298cb04ae1da4edffe2939858b894`
  of https://huggingface.co/UofTCSSLab/Maia3-79M, file `maia3-79m.pt`,
  315,651,851 bytes. AGPL-3.0 upstream checkpoint.
- **ONNX conversion:** `assets/models/maia3-79m.onnx` from Mobile Maia revision
  `5f6743eed5491d2e8413fe0dfd1f8ef612d0aa84`. This FP32 export was made with
  PyTorch 2.2.2, opset 17, IR 8, and contains 316,034,244 bytes. The conversion
  retains Maia's license. See that revision's MODEL_PROVENANCE.md and
  `tool/export_maia3_onnx.py` for original export reproduction. We download the
  pinned export rather than asserting our newer reference toolchain recreates
  byte-identical ONNX files.
- **Apple runtime:** [Microsoft.ML.OnnxRuntime 1.24.2 on NuGet](https://www.nuget.org/packages/Microsoft.ML.OnnxRuntime/1.24.2).
  The original archive is 124,756,536 bytes with SHA-256
  `782564d3d68e87269ea1812cc94710ad06fe014faf093f01a6f89d0bd58719d3`.
  NuGet identifies upstream runtime source revision
  [`058787ceead760166e3c50a0a4cba8a833a6f53f`](https://archive.softwareheritage.org/browse/revision/058787ceead760166e3c50a0a4cba8a833a6f53f/).
  The provisioner preserves the iOS device and simulator libraries and
  wraps the macOS arm64 dynamic library in a framework with a framework-relative
  install name and local ad hoc signature. The assembled XCFramework is
  published as a [versioned ZIP](https://github.com/Trickfest/ONNXRuntimeAppleArtifacts/releases/tag/v1.24.2)
  separate from the MaiaEmbedded source. SwiftPM validates the 39,897,353-byte
  ZIP using the SHA-256 pinned in `Package.swift`. The inference bindings are
  copied from Microsoft's SwiftPM 1.24.2 revision
  `b7fb7f7dea8a2469e6335d95a61b8f36d0dc83b2`,
  the wrapper revision used in 1.x builds and the October 2026 benchmarks.
  Those builds obtained the native library from the original Microsoft SwiftPM
  distribution. See the [vendor record](../ThirdParty/ONNXRuntime/README.md) and
  [MIT license](../ThirdParty/ONNXRuntime/LICENSE).
- **ChessCore:** the public SwiftChessTools package, minimum version 1.4.0,
  under its MIT license. No sources are copied or changed. Record its resolved
  commit when comparing measurements or updating the dependency.

## Independent output verification

`Tools/generate_reference.py` imports the pinned upstream code and loads the
original checkpoint through upstream's weights-only PyTorch loading. It emits
20 deterministic position/rating/history cases with input byte hashes, legal
move sets, terminal flags, raw legal move/value logits and probabilities.
It also compares every ONNX output head against the original PyTorch model.
The reference-generation environment uses Python 3.13, PyTorch 2.9.1, numpy 2.2.6, Python
ONNX Runtime 1.24.2 and python-chess 1.999; all installed versions are locked in
`Tools/requirements-reference.txt`. It runs on the Mac only, never inside an app.
The generated JSON records tool versions and measured cross-runtime error.
This verifies the conversion's inference outputs; it is not a training-quality
or playing-strength study.

## Asset management

SwiftPM downloads the runtime ZIP and verifies its manifest checksum during
package resolution. The archive includes Microsoft's license, third-party
notices and the provisioning receipt. The
[artifact reproduction instructions](https://github.com/Trickfest/ONNXRuntimeAppleArtifacts/tree/v1.24.2#reproduce-the-archive)
show how to reproduce and verify the archive from NuGet. The Python provisioner
caches the `.nupkg` under `.build/onnx-runtime/downloads/` during reproduction
and verifies the same identity when supplied a local copy with `--archive`.

Downloaded models/checkpoints live in ignored local paths. Model provisioning
uses temporary files followed by byte-count/SHA-256 verification and atomic
replacement. The runtime verifies the model again before opening it. No model
is fetched during inference. The example app bundles the verified local export;
its build therefore requires `Scripts/download-model.sh` first. Never commit
weights, signing credentials, personal team IDs or device identifiers.

This is independent work, not an official Maia/CSSLab or Mobile Maia release.

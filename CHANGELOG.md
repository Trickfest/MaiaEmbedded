# Changelog

## Unreleased

## 2.2.0 - 2026-11-30

- Compare the same position and recorded history at multiple rating pairs in one
  Swift call. The session prepares the position once and returns the full legal
  move distributions in input order.
- Share a host-owned Maia session between UCI play and direct prediction so apps
  can compare ratings while keeping one loaded model.

## 2.1.0 - 2026-11-30

- Restore Git URL installation. SwiftPM downloads and verifies the versioned
  ONNX Runtime 1.24.2 XCFramework assembled from Microsoft's official NuGet
  package. Developers and Swift Package Index builds can resolve the package
  from a clean checkout.
- Keep the Maia-3 79M model as a separately provisioned asset and retain the
  existing inference and UCI APIs. The runtime archive is published separately
  from MaiaEmbedded's source releases.

## 2.0.0 - 2026-11-29

- Build MaiaEmbedded with ONNX Runtime 1.24.2 native libraries provisioned from
  Microsoft's official NuGet archive and the pinned Objective-C inference
  bindings compiled from source.
- Integrate using a provisioned public checkout as a local Swift package. Run
  the runtime provisioner before package resolution. The setup change requires
  a major release. The Swift APIs and Maia-3 79M model remain compatible.
- Support iOS/iPadOS, arm64 iOS Simulator, and macOS on Apple silicon. Keep the
  runtime framework and model separate from source releases.

## 1.1.0 - 2026-10-27

- Rewrite public guides around package installation, API use, testing and model
  provenance; remove obsolete implementation/release sign-off records.
- Publish physical-hardware benchmark summaries with CPU/memory specifications,
  preserving numeric measurements and removing simulator results.
- Expand Quick Help documentation for the direct API, UCI adapter and benchmark
  helpers, including lifecycle, cancellation, sampling and measurement units.
- Add a DocC guide for benchmark support and improve the runnable API examples.
  Runtime behavior and existing public API signatures are unchanged.

## 1.0.0 - 2026-10-27

- Introduce native Maia-3 79M FP32 inference with pinned ONNX Runtime and public
  SwiftChessTools dependencies for iOS, iPadOS and macOS.
- Provide the actor-owned MaiaSession API, typed requests/errors, legal human-move
  probabilities, outcome access, history, temperature/TopP selection and seeded RNGs.
- Provide a restartable in-process UCI adapter and maia-uci desktop executable
  over the same inference core.
- Include explicit model provisioning and checksum checks, independent PyTorch
  reference fixtures, package tests, CLI smoke/soak tools and a native benchmark app.
- Include architecture, examples, testing, troubleshooting, provenance and DocC
  documentation with Swift Package Index configuration.

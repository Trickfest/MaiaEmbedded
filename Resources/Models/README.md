# Local model resources

`maia3-79m.json` identifies the exact source, checkpoint, conversion and runtime
version. The Swift package revision identifies the source of the vendored
Objective-C bindings. See [Provenance](../../Docs/Provenance.md) for the pinned
NuGet archive and provisioning workflow.
`Scripts/download-model.sh` downloads the 316 MB ONNX file into this directory
and verifies its byte count and SHA-256. Weights remain ignored by Git.

The reference app bundles this local file. Run the helper and provision the
runtime before its Xcode build. Inference runs offline.

# Third-party integration

`Maia3/LICENSE` preserves the pinned upstream AGPL notice for the adapted
encoding/vocabulary and separately provisioned checkpoint/export.
`ONNXRuntime/objectivec/` contains the pinned Microsoft binding sources.
`ONNXRuntime/LICENSE` preserves their MIT license. The native runtime is
provisioned separately from Microsoft's NuGet distribution.
ChessCore remains a public versioned dependency with its own LICENSE and NOTICE.md.
See [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) and
[Provenance](../Docs/Provenance.md) for exact identities and responsibilities.
No nested Git repositories, model weights or runtime binaries are vendored here.

// SPDX-License-Identifier: AGPL-3.0-only
import Foundation
import Testing
import MaiaEmbedded
import MaiaBenchmarkSupport

@Test func malformedRequestsUseTypedErrors() throws {
    do {
        try MaiaRequest(initialFEN: "not a position").validate()
        Issue.record("Expected invalid request")
    } catch MaiaError.invalidRequest { }
}

/// Asset-dependent checks are opt-in; all encoding/sampling/protocol tests work
/// from a fresh checkout without a downloaded model or a Python runtime.
@Test(.enabled(if: ProcessInfo.processInfo.environment["MAIA_MODEL_PATH"] != nil))
func realSessionReuseUnloadAndIndependentInstances() async throws {
    let path = try #require(ProcessInfo.processInfo.environment["MAIA_MODEL_PATH"])
    let config = MaiaConfiguration(modelURL: URL(fileURLWithPath: path))
    let first = MaiaSession(configuration: config)
    let second = MaiaSession(configuration: config)
    try await first.prepare()
    try await first.prepare() // Idempotent.
    let corpus = try ReferenceCorpus.load()
    let fixture = try #require(corpus.cases.first { !$0.terminal && $0.useHistory && $0.moves.count % 2 == 1 })
    let request = fixture.request
    let original = try await first.predict(request)
    #expect(Set(original.probabilities.keys) == Set(fixture.legalMoves))
    #expect(abs(original.probabilities.values.reduce(0,+) - 1) < 1e-10)
    let move = try await first.selectMove(request, options: .init(temperature: 0))
    #expect(move.move == original.topMove)

    let pair = MaiaRatingPair(selfRating: request.selfRating, opponentRating: request.opponentRating)
    let alternative = MaiaRatingPair(selfRating: 600, opponentRating: 2600)
    var alternativeRequest = request
    alternativeRequest.selfRating = alternative.selfRating
    alternativeRequest.opponentRating = alternative.opponentRating
    let alternativePrediction = try await first.predict(alternativeRequest)
    #expect(original.probabilities != alternativePrediction.probabilities)
    var positionOnly = request
    positionOnly.selfRating = 0 // Pair ratings replace the request's ratings.
    let pairs = [alternative, pair, alternative]
    let comparisons = try await first.compare(positionOnly, ratings: pairs)
    #expect(comparisons.map(\.probabilities) == [alternativePrediction.probabilities, original.probabilities, alternativePrediction.probabilities])
    #expect(comparisons.map(\.outcomeProbabilities) == [alternativePrediction.outcomeProbabilities, original.outcomeProbabilities, alternativePrediction.outcomeProbabilities])
    #expect(throws: MaiaError.self) { try positionOnly.validate() }
    await #expect {
        try await first.compare(request, ratings: [])
    } throws: { error in
        if case MaiaError.invalidRequest = error { true } else { false }
    }
    await #expect {
        try await first.compare(request, ratings: [pair, .init(selfRating: 1200, opponentRating: 2601)])
    } throws: { error in
        if case MaiaError.invalidRequest = error { true } else { false }
    }
    let mate = try #require(corpus.cases.first { $0.terminal })
    let terminal = try await first.predict(mate.request)
    let terminalComparisons = try await first.compare(mate.request, ratings: pairs)
    #expect(terminalComparisons.count == pairs.count)
    #expect(terminalComparisons.allSatisfy { $0.terminal && $0.probabilities.isEmpty && $0.outcomeProbabilities == terminal.outcomeProbabilities })
    let cancelledComparison = Task {
        withUnsafeCurrentTask { $0?.cancel() }
        return try await first.compare(request, ratings: pairs)
    }
    await #expect(throws: CancellationError.self) { try await cancelledComparison.value }

    try await second.prepare()
    await first.unload()
    #expect(await !first.isReady)
    await #expect {
        try await first.compare(request, ratings: pairs)
    } throws: { error in
        if case MaiaError.notLoaded = error { true } else { false }
    }
    #expect(await second.isReady)
    let independent = try await second.predict(request)
    #expect(independent.probabilities == original.probabilities)
    await second.unload()
    try await first.prepare()
    let restarted = try await first.predict(request)
    #expect(restarted.probabilities == original.probabilities)
    await first.unload()
}

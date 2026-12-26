import Foundation

/// Work and rest by turns. It counts only; what happens at the turns is up to the caller.
public struct Rhythm: Equatable, Sendable {
    /// How long to work and to rest, in seconds.
    public struct Plan: Equatable, Sendable {
        public var work: Double
        public var rest: Double

        public init(work: Double, rest: Double) {
            self.work = work
            self.rest = rest
        }
    }

    public enum Turn: Equatable, Sendable {
        case restBegins, restEnds
    }

    /// More seconds than this between two calls mean that the computer slept.
    private static let nap = 60.0

    public private(set) var isResting = false
    /// Seconds spent in the present phase.
    private var spent = 0.0
    /// Seconds nobody has been there.
    private var gone = 0.0
    public var plan: Plan

    public init(plan: Plan) {
        self.plan = plan
    }

    /// Seconds until the next turn.
    public var left: Double {
        max(0, (isResting ? plan.rest : plan.work) - spent)
    }

    /// Lets time pass.
    ///
    /// Someone who was away for as long as a rest has had one: the work starts anew. Hands that lie
    /// still do not count as away, since people sit and read or watch.
    ///
    /// - Parameters:
    ///   - seconds: Time since the last call; it is long after the computer slept.
    ///   - isAway: Whether nobody can be at the screen, as when it is dark.
    /// - Returns: The turn that has come, if any.
    public mutating func pass(_ seconds: Double, isAway: Bool) -> Turn? {
        let isAway = isAway || seconds > Self.nap
        gone = isAway ? gone + seconds : 0
        if !isResting, isAway {
            if gone >= plan.rest { spent = 0 }
            return nil
        }
        spent += seconds
        return left > 0 ? nil : turn()
    }

    /// Goes over to the other phase now.
    @discardableResult
    public mutating func turn() -> Turn {
        isResting.toggle()
        spent = 0
        return isResting ? .restBegins : .restEnds
    }
}

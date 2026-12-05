/// Back and forward, as in a browser: the places you have been, oldest first, and where you
/// are among them. Going somewhere new drops what was ahead.
public struct History<Place: Equatable>: Equatable {
    public private(set) var places: [Place]
    public private(set) var index = 0
    /// How many places it keeps; the oldest go first.
    public let limit: Int

    public init(_ first: Place, limit: Int = 50) {
        places = [first]
        self.limit = max(2, limit)
    }

    public var current: Place { places[index] }
    public var canGoBack: Bool { index > 0 }
    public var canGoForward: Bool { index < places.count - 1 }

    /// A new place. The place you are at already is not a new one.
    public mutating func record(_ place: Place) {
        if place == current { return }
        places = Array(places[...index]) + [place]
        if places.count > limit { places.removeFirst(places.count - limit) }
        index = places.count - 1
    }

    /// Where you are turned out to be `place` (a page that moved on as it loaded).
    public mutating func replaceCurrent(_ place: Place) {
        places[index] = place
    }

    public mutating func back() -> Place? {
        guard canGoBack else { return nil }
        index -= 1
        return current
    }

    public mutating func forward() -> Place? {
        guard canGoForward else { return nil }
        index += 1
        return current
    }
}

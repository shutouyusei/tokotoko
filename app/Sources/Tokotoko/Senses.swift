import AppKit
import Life

/// What the app can tell about the computer and the person at it.
@MainActor
enum Senses {
    /// The screen she lives on: the one with the menu bar.
    static var screen: NSScreen? {
        NSScreen.screens.first.flatMap { $0.frame.isEmpty ? nil : $0 }
    }

    /// Whether the screen is dark, so that nobody can be working.
    static var isDark: Bool {
        CGDisplayIsAsleep(CGMainDisplayID()) != 0
    }

    /// Seconds since a key or the mouse was last used.
    static var quiet: Double {
        let kinds: [CGEventType] = [
            .mouseMoved, .leftMouseDown, .leftMouseDragged, .rightMouseDown, .scrollWheel, .keyDown,
        ]
        return kinds.map { CGEventSource.secondsSinceLastEventType(.combinedSessionState, eventType: $0) }
            .min() ?? 0
    }
}

extension Ground {
    /// The ground of a screen, between the menu bar and the Dock.
    @MainActor
    init(on screen: NSScreen, size: Double) {
        let (all, free) = (screen.frame, screen.visibleFrame)
        self.init(screen: all.size, top: all.maxY - free.maxY, bottom: free.minY - all.minY, size: size)
    }
}

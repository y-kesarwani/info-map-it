// Lists the windows of one app. Usage: swift earth_windows.swift PID
// Prints: WIN <window id> <x> <y> <width> <height> onscreen=<0|1> title=<title>
// Titles are only filled in when the calling app has Screen Recording permission.
import CoreGraphics
import Foundation

let pid = Int(CommandLine.arguments[1])!
if let list = CGWindowListCopyWindowInfo([.optionAll], kCGNullWindowID) as? [[String: Any]] {
  for w in list where (w[kCGWindowOwnerPID as String] as? Int) == pid {
    let b = w[kCGWindowBounds as String] as? [String: Any] ?? [:]
    print(
      "WIN", w[kCGWindowNumber as String] ?? "-",
      b["X"] ?? "-", b["Y"] ?? "-", b["Width"] ?? "-", b["Height"] ?? "-",
      "onscreen=\(w[kCGWindowIsOnscreen as String] ?? 0)",
      "title=\(w[kCGWindowName as String] ?? "")")
  }
}

import UIKit
import Foundation

var observations: [[String: Any]] = []
func record(_ name: String, _ p: CGPoint) {
    observations.append(["case": name, "x": Double(p.x), "y": Double(p.y)])
}
let root = UIView(frame: CGRect(x: 0, y: 0, width: 400, height: 400))
let parent = UIView(frame: CGRect(x: 20, y: 30, width: 200, height: 200))
let child = UIView(frame: CGRect(x: 10, y: 15, width: 50, height: 60))
root.addSubview(parent)
parent.addSubview(child)
let point = CGPoint(x: 3, y: 4)
record("nested_to_root", child.convert(point, to: root))
record("nested_roundtrip", child.convert(child.convert(point, to: root), from: root))
parent.bounds.origin = CGPoint(x: 7, y: 9)
record("bounds_offset", child.convert(point, to: root))
parent.bounds.origin = .zero
child.transform = CGAffineTransform(scaleX: 2, y: 3)
record("scaled", child.convert(point, to: parent))
child.transform = CGAffineTransform(rotationAngle: .pi / 2)
record("rotated", child.convert(point, to: parent))
child.transform = .identity
let sibling = UIView(frame: CGRect(x: 80, y: 90, width: 50, height: 50))
parent.addSubview(sibling)
record("sibling", child.convert(point, to: sibling))
let data = try JSONSerialization.data(withJSONObject: observations, options: [.sortedKeys, .prettyPrinted])
print(String(decoding: data, as: UTF8.self))

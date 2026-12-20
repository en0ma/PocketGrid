import UIKit
import Foundation

let root = UIView(frame: CGRect(x: 0, y: 0, width: 200, height: 200))
let back = UIView(frame: CGRect(x: 10, y: 10, width: 100, height: 100))
let front = UIView(frame: CGRect(x: 20, y: 20, width: 100, height: 100))
root.addSubview(back)
root.addSubview(front)
var rows: [[String: String]] = []
func hit(_ name: String, _ point: CGPoint) {
    let result = root.hitTest(point, with: nil)
    let label = result === front ? "front" : result === back ? "back" : result === root ? "root" : "none"
    rows.append(["case":name,"result":label])
}
let overlap = CGPoint(x: 30, y: 30)
hit("overlap", overlap)
front.isHidden = true
hit("hidden", overlap)
front.isHidden = false
front.isUserInteractionEnabled = false
hit("interaction_disabled", overlap)
front.isUserInteractionEnabled = true
for alpha in [0.0, 0.009, 0.01, 0.011, 0.02, 1.0] {
    front.alpha = CGFloat(alpha)
    hit("alpha_\(alpha)", overlap)
}
root.sendSubviewToBack(front)
hit("reordered", overlap)
hit("outside", CGPoint(x: 201, y: 30))
hit("root_edge", CGPoint(x: 200, y: 30))
let data = try JSONSerialization.data(withJSONObject: rows, options: [.sortedKeys,.prettyPrinted])
print(String(decoding:data,as:UTF8.self))

import UIKit
import QuartzCore
import Foundation
let root = CALayer()
root.bounds = CGRect(x:0,y:0,width:400,height:400)
root.position = CGPoint(x:200,y:200)
let layer = CALayer()
layer.bounds = CGRect(x:0,y:0,width:80,height:60)
layer.position = CGPoint(x:100,y:120)
root.addSublayer(layer)
var rows: [[String:Any]] = []
func record(_ name:String) {
    let p = layer.convert(CGPoint(x:10,y:15),to:root)
    rows.append(["case":name,"x":Double(p.x),"y":Double(p.y)])
}
CATransaction.begin()
CATransaction.setDisableActions(true)
record("default_anchor")
layer.anchorPoint = .zero
record("zero_anchor")
layer.anchorPoint = CGPoint(x:1,y:1)
record("far_anchor")
layer.bounds.origin = CGPoint(x:5,y:7)
record("bounds_origin")
layer.setAffineTransform(CGAffineTransform(scaleX:2,y:3))
record("scale")
layer.setAffineTransform(CGAffineTransform(rotationAngle:.pi/2))
record("rotation")
CATransaction.commit()
let data = try JSONSerialization.data(withJSONObject:rows,options:[.sortedKeys,.prettyPrinted])
print(String(decoding:data,as:UTF8.self))

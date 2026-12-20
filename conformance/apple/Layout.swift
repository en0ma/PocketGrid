import UIKit
import Foundation

var rows: [[String: Any]] = []
func record(_ name: String, _ view: UIView) {
    let f = view.frame
    rows.append(["case":name,"x":Double(f.origin.x),"y":Double(f.origin.y),"width":Double(f.width),"height":Double(f.height)])
}
let root = UIView(frame: CGRect(x:0,y:0,width:200,height:200))
let flexible = UIView(frame:CGRect(x:10,y:20,width:100,height:50))
flexible.autoresizingMask = [.flexibleWidth,.flexibleHeight]
root.addSubview(flexible)
record("autoresize_initial",flexible)
root.frame.size = CGSize(width:300,height:250)
root.layoutIfNeeded()
record("autoresize_grow",flexible)
root.frame.size = CGSize(width:150,height:120)
root.layoutIfNeeded()
record("autoresize_shrink",flexible)
let container = UIView(frame:CGRect(x:0,y:0,width:300,height:200))
let child = UIView()
child.translatesAutoresizingMaskIntoConstraints = false
container.addSubview(child)
NSLayoutConstraint.activate([
    child.leadingAnchor.constraint(equalTo:container.leadingAnchor,constant:12),
    child.trailingAnchor.constraint(equalTo:container.trailingAnchor,constant:-18),
    child.centerYAnchor.constraint(equalTo:container.centerYAnchor),
    child.heightAnchor.constraint(equalToConstant:40)
])
container.layoutIfNeeded()
record("constraints_initial",child)
container.frame.size = CGSize(width:400,height:300)
container.setNeedsLayout()
container.layoutIfNeeded()
record("constraints_resize",child)
let data = try JSONSerialization.data(withJSONObject:rows,options:[.sortedKeys,.prettyPrinted])
print(String(decoding:data,as:UTF8.self))

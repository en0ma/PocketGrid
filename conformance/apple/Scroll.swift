import UIKit
import Foundation
let scroll = UIScrollView(frame:CGRect(x:0,y:0,width:200,height:300))
scroll.contentInsetAdjustmentBehavior = .never
scroll.contentSize = CGSize(width:500,height:800)
var rows: [[String:Any]] = []
func record(_ name:String) {
    rows.append(["case":name,"x":Double(scroll.contentOffset.x),"y":Double(scroll.contentOffset.y),"boundsX":Double(scroll.bounds.origin.x),"boundsY":Double(scroll.bounds.origin.y)])
}
record("initial")
scroll.setContentOffset(CGPoint(x:50,y:120),animated:false)
record("normal")
scroll.setContentOffset(CGPoint(x:-30,y:-40),animated:false)
record("negative_programmatic")
scroll.setContentOffset(CGPoint(x:900,y:1000),animated:false)
record("beyond_content")
scroll.contentInset = UIEdgeInsets(top:20,left:10,bottom:30,right:40)
record("inset_change")
scroll.scrollRectToVisible(CGRect(x:400,y:700,width:30,height:30),animated:false)
record("reveal_rect")
let data = try JSONSerialization.data(withJSONObject:rows,options:[.sortedKeys,.prettyPrinted])
print(String(decoding:data,as:UTF8.self))

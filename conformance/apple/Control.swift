import UIKit
import Foundation

final class Receiver: NSObject {
    var events: [String] = []
    @objc func first(_ sender: UIControl) { events.append("first") }
    @objc func second(_ sender: UIControl) { events.append("second") }
}
let control = UIControl()
let receiver = Receiver()
var rows: [[String:Any]] = []
func record(_ name:String, _ event:UIControl.Event) {
    receiver.events.removeAll()
    control.sendActions(for:event)
    rows.append(["case":name,"events":receiver.events])
}
control.addTarget(receiver,action:#selector(Receiver.first(_:)),for:.touchUpInside)
record("registered",.touchUpInside)
record("different_event",.valueChanged)
control.addTarget(receiver,action:#selector(Receiver.first(_:)),for:.touchUpInside)
record("duplicate_registration",.touchUpInside)
control.addTarget(receiver,action:#selector(Receiver.second(_:)),for:.valueChanged)
record("combined_events",[.touchUpInside,.valueChanged])
control.isEnabled = false
record("disabled_programmatic",.touchUpInside)
control.isEnabled = true
control.removeTarget(receiver,action:#selector(Receiver.first(_:)),for:.touchUpInside)
record("removed",.touchUpInside)
let data = try JSONSerialization.data(withJSONObject:rows,options:[.sortedKeys,.prettyPrinted])
print(String(decoding:data,as:UTF8.self))

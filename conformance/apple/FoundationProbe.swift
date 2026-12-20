import Foundation

var rows: [[String:Any]] = []
let strings = ["abc","é","e\u{301}","😀","👨‍👩‍👧‍👦"]
for (index,value) in strings.enumerated() {
    let ns = value as NSString
    rows.append(["case":"string_\(index)","utf16":ns.length,"graphemes":value.count,"utf8":value.utf8.count])
}
let a = "é" as NSString
let b = "e\u{301}" as NSString
rows.append(["case":"canonical_equality","swift":"é" == "e\u{301}","ns":a.isEqual(to:b as String)])
let data = try JSONSerialization.data(withJSONObject:rows,options:[.sortedKeys,.prettyPrinted])
print(String(decoding:data,as:UTF8.self))

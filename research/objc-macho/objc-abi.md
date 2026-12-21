# Objective-C ABI inventory (forward inventory for PG-08; no implementation)

Scope from bead pc-3tk.1: message-send conventions, isa/metaclass basics, method list
encoding, from public sources, validated against owned fixtures compiled with
`clang -target arm64-apple-ios17.0` and parsed with `runtime/macho_records.py`
read-only. Every item carries its source; labels per research/objc-macho/README.md.

Access date for all URLs: **2026-12-21** unless a page states its own update date
(archive pages: "Updated:" below). Raw probe outputs: `recorded/*.txt`, digests
`recorded/digests.txt`; probe commit `99af29e`.

## A. Message-send conventions

**A1. Message expression lowering.** The compiler converts `[receiver message]`
into a call `objc_msgSend(receiver, selector, arg1, arg2, ...)`; the messaging
function finds the procedure the selector refers to (depending on receiver's class),
calls it passing receiver data pointer plus message arguments, and passes on the
return value. `vendor-reported` — Apple, *Objective-C Runtime Programming Guide,
Messaging*, https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtHowMessagingWorks.html (Updated: 2009-10-19).

**A2. Messaging function family.** `objc_msgSend` "Sends a message with a simple
return value to an instance of a class"; parameters self (receiver), op (selector),
variadic method arguments; "When it encounters a method call, the compiler generates
a call to one of the functions objc_msgSend, objc_msgSend_stret, objc_msgSendSuper,
or objc_msgSendSuper_stret. Messages sent to an object's superclass (using the super
keyword) are sent using objc_msgSendSuper; other messages are sent using objc_msgSend.
Methods that have data structures as return values are sent using objc_msgSendSuper_stret
and objc_msgSend_stret." `vendor-reported` — Apple, Objective-C Runtime Reference,
https://developer.apple.com/documentation/objectivec/objc_msgsend (accessed 2026-12-21;
page copyright 2026 Apple Inc.).

**A3. Struct-return variant.** `objc_msgSend_stret`: first parameter `stretAddr` "a
pointer that points to a block of memory large enough to contain the return value of
the method", then theReceiver, theSelector, variadic args. `vendor-reported` —
https://developer.apple.com/documentation/objectivec/objc_msgsend_stret (accessed 2026-12-21).
Super variants: `objc_msgSendSuper` takes a super-context structure identifying
receiver and superclass where lookup starts — https://developer.apple.com/documentation/objectivec/objc_msgsendsuper ;
floating-return variant `objc_msgSend_fpret` notes an i386 ABI incompatibility for
floating returns — https://developer.apple.com/documentation/objectivec/objc_msgsend_fpret
(both accessed 2026-12-21). Symbol list cross-checked against the Objective-C Runtime
Reference topic index, https://developer.apple.com/documentation/objectivec/objective_c_runtime
(accessed 2026-12-21).

**A4. Hidden arguments.** objc_msgSend passes the method implementation two hidden
arguments: the receiving object (`self`) and the selector (`_cmd`); they "aren't
declared in the source code that defines the method" and are inserted when compiled.
`vendor-reported` — Apple Messaging chapter (URL in A1).

**A5. Lookup and caching.** The messaging function follows the object's `isa` pointer
to the class structure, looks up the selector in the class dispatch table, climbs the
superclass chain on failure until NSObject, then calls the method; the runtime caches
selectors and addresses per class before searching dispatch tables; caches grow
dynamically. `vendor-reported` — Apple Messaging chapter (URL in A1).

**A6. ARM64 argument placement (observed + inferred).** AArch64 PCS: "The first eight
registers, r0-r7, are used to pass argument values into a subroutine and to return
result values"; r8 is the "Indirect result location register (Caller-saved)"; SP
"SP mod 16 = 0. The stack must be quad-word aligned" at a public interface; r19-r28
callee-saved, r29 FP, r30 LR. `vendor-reported` — Arm, *Procedure Call Standard for
the Arm 64-bit Architecture (AArch64)* release 2026Q3 (issue date 3 November 2026),
https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst (accessed 2026-12-21).
Apple platform deviations (odd-register 16-byte-aligned args allowed, caller
sign/zero-extends sub-32-bit args, variadic stack rules, reserved x18, frame pointer
x29 always valid frame record) — Apple, *Writing ARM64 code for Apple platforms*,
https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms
(accessed 2026-12-21).
`observed` in owned fixture `fixtures/greeter.m` compiled `clang -target
arm64-apple-ios17.0` (recorded `recorded/greeter.o.txt`, probe commit 99af29e): the
send `[g greet:4]` in `_use` loads the receiver into x0 (`f94007e0` at offset 48),
loads the selector into x1 from `__objc_selrefs` via adrp+ldr (offsets 52/56), places
the first integer argument 4 in x2 (`52800082 movz w2, #4` offset 60) and emits
`bl` at offset 64 carrying external pcrel relocation kind=2 width=4 to undefined
external symbol `_objc_msgSend` (kind=1 section=0). Register roles x0/x1/x2 follow
PCS r0-r7 parameter registers; the receiver/selector/first-arg mapping itself is
`inferred` from A1/A2 signatures plus this observed instruction sequence; the
internal objc_msgSend wrapper (cache search, tagged pointers, arm64e ptrauth
variants) is **unverified** — no native Apple runtime was executed here.
Requested native probe: add an owned ObjC probe (owned source plus harness) for
Apple iOS 17 that sends one message per receiver kind — plain instance,
tagged-pointer instance, class object — with the msgSend wrapper entry observable
(breakpoints or symbol interposition on the entry variants) and record which
wrapper path executes per receiver kind (expected measurement: wrapper-variant
selection per receiver kind — which entry or cache-search path, including any
arm64e auth-variant entry distinction, is reached for each receiver kind — not
the method outcome or lookup result).

**A7. Struct returns on ARM64.** A6 PCS r8 indirect-result role combined with A3
stretAddr pointer => struct-return messages pass the return buffer pointer where the
PCS places indirect results. `inferred` (A3 vendor-reported + A6 vendor-reported);
native confirmation **unverified**. Requested native probe: run an owned probe on an
Apple platform printing register/stack state around `objc_msgSend_stret` entry
(expected measurement: which register carries stretAddr on arm64e/arm64 iOS 17).

**A8. Super sends.** `super` receiver makes lookup start at the static superclass
instead of the dynamic class; class-name receiver sends to the class object; class
methods invoked on metaclass objects. `vendor-reported` — clang ARC specification
background section, https://clang.llvm.org/docs/AutomaticReferenceCounting.html
(Copyright 2007-2026 The Clang Team; accessed 2026-12-21).

## B. isa / metaclass basics

**B1. isa pointer.** "First among the object's variables is a pointer to its class
structure. This pointer, called isa, gives the object access to its class and,
through the class, to all the classes it inherits from." An object must be
"equivalent" to a `struct objc_object` in whatever fields it defines; `isa` is
required for an object to work with the runtime. `vendor-reported` — Apple Messaging
chapter (URL in A1).
`@encode(NSObject)` yields `{NSObject=#}`; "The NSObject class declares just one
instance variable, isa, of type Class." `vendor-reported` — Apple Type Encodings,
https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtTypeEncodings.html (Updated: 2009-10-19).

**B2. Class structure.** Every class structure includes a pointer to the superclass
and a class dispatch table associating method selectors with class-specific method
addresses. `vendor-reported` — Apple Messaging chapter (URL in A1).

**B3. Metaclass.** "For every class T there's an associated metaclass; it has no
fields, its superclass is the metaclass of T's superclass, and its metaclass is a
global class. Every class has a global object whose class is the class's metaclass;
metaclasses have no associated type, so pointers to this object have type Class."
Instance methods can be invoked on objects of the class; class methods on objects of
the metaclass. `vendor-reported` — clang ARC specification background
(https://clang.llvm.org/docs/AutomaticReferenceCounting.html, accessed 2026-12-21).

**B4. Modern vs legacy runtime.** Modern runtime (Objective-C 2.0) has non-fragile
instance variables: changing ivar layout of a class does not require recompiling
subclasses; supports ivar synthesis for declared properties. "iPhone applications
and 64-bit programs on OS X v10.5 and later use the modern version of the runtime."
`vendor-reported` — Apple Runtime Versions and Platforms,
https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtVersionsPlatforms.html (Updated: 2009-10-19).

**B5. Observed class/metaclass objects in owned fixture.** `fixtures/greeter.m`
(recorded `recorded/greeter.o.txt`): `__objc_data` section (addr 0x50, 80 bytes) carries
external absolute relocations kind=0 width=8 to `_OBJC_METACLASS_$_Greeter` (offset 0,
and offset 40), `__objc_empty_cache` (offsets 16, 56), `_OBJC_CLASS_$_Greeter`
(offset 48), `_OBJC_METACLASS_$_Greeter` (offset 0/40), `__OBJC_CLASS_RO_$_Greeter`
(offset 32), `__OBJC_METACLASS_RO_$_Greeter` (offset 72); `__objc_classlist` carries
`_OBJC_CLASS_$_Greeter`; defined external symbols `_OBJC_CLASS_$_Greeter` kind=15
section=2 value=0x50 and `_OBJC_METACLASS_$_Greeter` kind=15 section=2 value=0x78.
`observed` (structure), `inferred` (offset-to-field mapping: isa at offset 0 pointing
at the metaclass object is consistent with B1/B3 but the class-object field order
itself is **unverified** here). Requested native probe: dump the `__objc_data` class
object of an owned ObjC class on an Apple platform and record which fields the
runtime reads first (expected measurement: field offsets of isa/superclass/cache in
the loaded class object, not the expected values).

**B6. Root class note.** `fixtures/greeter.m` defines a root class without a base
class; clang emits `-Wobjc-root-class` warning (recorded `recorded/build.txt`).
`observed`.

## C. Method list encoding

**C1. Type strings per method.** "To assist the runtime system, the compiler encodes
the return and argument types for each method in a character string and associates
the string with the method selector." `@encode()` table: `c i s l q C I S L Q f d B v
* @ # : [array] {struct} (union) b^?` with qualifiers `r n N o O R V` used for
protocol methods. `vendor-reported` — Apple Type Encodings (URL in B1).

**C2. Public method-list API surface.** Apple Objective-C Runtime Reference symbols
(accessed 2026-12-21 via topic index https://developer.apple.com/documentation/objectivec/objective_c_runtime):
`class_copyMethodList` (/documentation/objectivec/class_copymethodlist(_:_:)),
`class_getInstanceMethod`, `class_getClassMethod`, `method_getName`,
`method_getTypeEncoding` (/documentation/objectivec/method_gettypeencoding(_:)),
`method_getNumberOfArguments`, `method_getImplementation`, `method_getDescription`,
`objc_method_description`, `class_addMethod`, `class_replaceMethod`,
`method_exchangeImplementations`. `vendor-reported` (existence/URLs verified in the
topic index; semantics from C1/A1-A5).

**C3. Observed method-list encoding in owned fixture.** `recorded/greeter.o.txt`:
symbol `__OBJC_$_INSTANCE_METHODS_Greeter` kind=14 section=4 (__objc_const) value=0xf0;
`__objc_const` external absolute relocations: name `l_OBJC_METH_VAR_NAME_` at offset
80, types `l_OBJC_METH_VAR_TYPE_` at offset 88, implementation `-[Greeter greet:]`
at offset 96 (three pointer-width slots per method, stride 8), class name
`l_OBJC_CLASS_NAME_` offset 128, instance methods list offset 136; string sections
`__objc_methname` "greet:\0" (hex `67726565743a00`), `__objc_methtype`
"i20@0:8i16\0" (hex `69323040303a3869313600`, 11 bytes), `__objc_classname`
"Greeter\0"; `__objc_selrefs` relocates to `l_OBJC_METH_VAR_NAME_` (selector
reference). `observed` structure; the three-slot order name/types/imp is `inferred`
from these offsets plus C4 vendor struct; field semantics **unverified** natively.

**C4. method_t encodings (vendor-reported open source).** Apple objc4 public open
source (APSL 2.0), runtime/objc-runtime-new.h,
https://github.com/apple-oss-distributions/objc4/blob/main/runtime/objc-runtime-new.h
(accessed 2026-12-21): traditional "big" method representation `struct big { SEL name;
const char *types; MethodListIMP imp; }` ("three pointers storing the selector, types
and implementation"); "small" representation stores three relative offsets
(`RelativePointer` name/types/imp, low bit kind tagging detected by `method_invoke`);
`method_list_t` carries `entsizeAndFlags` with `smallMethodListFlag = 0x80000000` and
`relativeMethodSelectorsAreDirectFlag = 0x40000000` (bigSignedMethodListFlag under
ptrauth). `vendor-reported`; which encoding `-target arm64-apple-ios17.0` clang emits
for this fixture is **unverified** locally (no Apple runtime executed). Requested
native probe: load an owned ObjC class on Apple iOS 17 and record the method list
entsize/flags word and per-method slot layout (expected measurement: entsize and
flag bits, not the method names).

**C5. Selector references.** Messaging takes the selector as second principal
parameter (A1/A2); `__objc_selrefs` section observed holding one pointer relocated to
the method-name string (C3). `observed` (section) + `vendor-reported` (A2).

**C6. Categories.** Category methods are dynamically added to class method tables
when the category loads, replacing on collision. `vendor-reported` — clang ARC
specification background (URL in A8).

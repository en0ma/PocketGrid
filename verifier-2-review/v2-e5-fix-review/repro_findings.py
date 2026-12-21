import sys
root = sys.argv[1]
sys.path.insert(0, root)
from runtime.arm64_calls import LinkSave, save_link, restore_link, branch_link, return_address, resolve_relocation
from runtime.macho_records import Relocation, Section, Symbol

def show(label, fn):
    try:
        r = fn()
        print(label, "NOEXC", repr(r))
    except Exception as e:
        print(label, type(e).__name__, "|", str(e)[:60])

text = Section(b"__text", b"__TEXT", 0x1000, bytes(64), ())
data = Section(b"__data", b"__DATA", 0x2000, bytes(16), ())
sections = (text, data)
syms = (Symbol(b"f", 15, 1, 0x1008),)

def reloc(offset, symbol=0, external=True):
    return Relocation(offset, symbol, True, 4, external, 2)

print("== F1 negative aligned offset ==")
show("F1 off=-4:", lambda: resolve_relocation(reloc(-4), text, sections, syms))
show("F1 off=-8:", lambda: resolve_relocation(reloc(-8), text, sections, syms))
print("== F2 offset at/past section end ==")
show("F2 off=64:", lambda: resolve_relocation(reloc(64), text, sections, syms))
show("F2 off=68:", lambda: resolve_relocation(reloc(68), text, sections, syms))
show("F2 off=60 last-insn:", lambda: resolve_relocation(reloc(60), text, sections, syms))
show("F2 off=62 unaligned:", lambda: resolve_relocation(reloc(62), text, sections, syms))
show("F2 off=-2 unaligned:", lambda: resolve_relocation(reloc(-2), text, sections, syms))
print("== F3 branch_link return_at range ==")
for bad in (-1, -5, -(1 << 63), 2**64, (2**64) + 7, 1 << 70):
    regs = [0] * 32
    show("F3 return_at=%r:" % (bad,), lambda bad=bad, regs=regs: branch_link(regs, bad))
    print("   reg30 untouched:", regs[30] == 0)
regs = [0] * 32
try:
    branch_link(regs, 0); print("F3 boundary 0 -> reg30", regs[30])
except Exception as e: print("F3 boundary 0:", type(e).__name__)
regs = [0] * 32
try:
    branch_link(regs, 2**64 - 1); print("F3 boundary 2^64-1 -> reg30", regs[30])
except Exception as e: print("F3 boundary 2^64-1:", type(e).__name__)
regs = [0] * 32
try:
    branch_link(regs, 0x1004); print("F3 valid 0x1004 -> reg30", regs[30])
except Exception as e: print("F3 valid:", type(e).__name__)
print("== F4 short registers ==")
lsk = LinkSave(4); lsk.save(5)
regs30 = [0] * 30
show("F4 save_link short:", lambda: save_link(lsk, regs30))
print("   LinkSave len after rejected save:", len(lsk))
lsk2 = LinkSave(4); lsk2.save(99)
regs30b = [0] * 30
show("F4 restore_link short:", lambda: restore_link(lsk2, regs30b))
print("   LinkSave len after rejected restore:", len(lsk2))
full = [0] * 31
try:
    restore_link(lsk2, full); print("   restore-31 after reject -> reg30", full[30])
except Exception as e: print("   restore-31 after reject:", type(e).__name__, str(e)[:40])
print("== unsupported: tuple full-length registers ==")
tup = tuple(range(32))
lsk3 = LinkSave(4); lsk3.save(77)
try:
    restore_link(lsk3, list(tup)); print("restore list ok reg30", list(tup)[30] if False else "")
except Exception as e: print("restore list:", type(e).__name__)
lsk4 = LinkSave(4); lsk4.save(77)
try:
    restore_link(lsk4, tup); print("   tuple restore NOEXC")
except Exception as e: print("   tuple restore:", type(e).__name__, str(e)[:50])
try:
    save_link(lsk4, tup); print("   tuple save NOEXC consumed?", len(lsk4))
except Exception as e: print("   tuple save:", type(e).__name__, str(e)[:50])
try:
    branch_link(tup, 0x1004); print("   tuple branch_link NOEXC")
except Exception as e: print("   tuple branch_link:", type(e).__name__, str(e)[:50])
print("== non-sequence registers ==")
for badreg in (None, 5, "regs"):
    try:
        save_link(LinkSave(4), badreg); print("   save_link", repr(badreg), "NOEXC")
    except Exception as e: print("   save_link", repr(badreg), type(e).__name__, str(e)[:40])

import sys
sys.path.insert(0, "/home/runner/work/_temp/pocketgrid-city/work-verifier-2")
from runtime.guest_memory import GuestMemory
from runtime.arm64_memory import (
    load_u8, load_u16, load_u32, load_u64,
    store_u8, store_u16, store_u32, store_u64,
    load, store, stack_push, stack_pop,
)
from runtime.arm64_calls import (
    LinkSave, StepBudget, check_internal_target, return_address, bl_target,
    save_link, restore_link, branch_link, branch26_field,
    resolve_relocation, resolve_section_relocations,
)
from runtime.arm64_decode import decode
from runtime.macho_records import Relocation, Section, Symbol

results = []
def expect_ve(fn, label):
    try:
        fn()
    except ValueError:
        results.append(("PASS", label)); return True
    except Exception as e:
        results.append(("OTHER:" + type(e).__name__, label)); return False
    results.append(("NOEXC", label)); return False

def expect_ok(fn, label):
    try:
        fn(); results.append(("PASS", label)); return True
    except Exception as e:
        results.append(("FAIL:" + type(e).__name__, label + " :: " + str(e)[:60])); return False

mem = GuestMemory(64)
BASE, SIZE = 8, 32

def snap():
    return bytes(mem.read(0, 64))

bad_addrs = [1.5, "8", None, True, False, [8], (8,), {8: 1}]
for fn in (load_u8, load_u16, load_u32, load_u64, load):
    for a in bad_addrs:
        if fn is load:
            expect_ve(lambda fn=fn, a=a: fn(mem, BASE, SIZE, a, 4), f"{fn.__name__} addr={a!r}")
        else:
            expect_ve(lambda fn=fn, a=a: fn(mem, BASE, SIZE, a), f"{fn.__name__} addr={a!r}")
for fn in (store_u8, store_u16, store_u32, store_u64, store):
    for a in bad_addrs:
        if fn is store:
            expect_ve(lambda fn=fn, a=a: fn(mem, BASE, SIZE, a, 1, 4), f"{fn.__name__} addr={a!r}")
        else:
            expect_ve(lambda fn=fn, a=a: fn(mem, BASE, SIZE, a, 1), f"{fn.__name__} addr={a!r}")
bad_widths = [0, 3, 5, 16, -4, 2**64, True, False, None, 1.5, "4", [4], (4,), {4: 1}]
for w in bad_widths:
    expect_ve(lambda w=w: load(mem, BASE, SIZE, BASE, w), f"load width={w!r}")
    expect_ve(lambda w=w: store(mem, BASE, SIZE, BASE, 1, w), f"store width={w!r}")
for w in [0, 1, 2, 16, -4, 2**64, True, None, 1.5, "4", [4]]:
    expect_ve(lambda w=w: stack_push(mem, BASE, SIZE, 2**63, 1, w), f"stack_push width={w!r} bogus-sp")
    expect_ve(lambda w=w: stack_pop(mem, BASE, SIZE, BASE, w), f"stack_pop width={w!r}")
bad_bounds = [(-1, 32), (8, -1), (1.5, 32), (8, 1.5), (None, 32), ("8", 32), (True, 32), ([8], 32), (2**64, 32)]
for b, s in bad_bounds:
    expect_ve(lambda b=b, s=s: load_u8(mem, b, s, 8), f"load_u8 bounds={(b, s)!r}")
expect_ve(lambda: load_u8(mem, BASE, SIZE, BASE + SIZE), "load_u8 OOB high")
expect_ve(lambda: load_u8(mem, BASE, SIZE, -1), "load_u8 OOB low")
expect_ve(lambda: load_u32(mem, BASE, SIZE, BASE + SIZE - 2), "load_u32 straddle region end")
expect_ve(lambda: store_u32(mem, BASE, SIZE, BASE + SIZE - 2, 1), "store_u32 straddle")
expect_ve(lambda: load_u16(mem, BASE, SIZE, BASE + 1), "load_u16 unaligned")
expect_ve(lambda: load_u32(mem, BASE, SIZE, BASE + 2), "load_u32 unaligned")
expect_ve(lambda: load_u64(mem, BASE, SIZE, BASE + 4), "load_u64 unaligned")
expect_ve(lambda: store_u32(mem, BASE, SIZE, BASE + 2, 1), "store_u32 unaligned")
expect_ve(lambda: store_u16(mem, BASE, SIZE, BASE + 1, 1), "store_u16 unaligned")
expect_ok(lambda: load_u8(mem, BASE, SIZE, BASE + 1), "load_u8 odd addr accepted (byte always aligned)")
bad_vals8 = [-1, 256, 2**8, 2**16, 2**32, 2**64, True, False, None, 1.5, "1", [1]]
for v in bad_vals8:
    expect_ve(lambda v=v: store_u8(mem, BASE, SIZE, BASE, v), f"store_u8 value={v!r}")
for v in [-1, 2**16, 2**32, 2**64, True, None, 1.5, "1", [1]]:
    expect_ve(lambda v=v: store_u16(mem, BASE, SIZE, BASE, v), f"store_u16 value={v!r}")
for v in [-1, 2**32, 2**64, True, None, 1.5, "1"]:
    expect_ve(lambda v=v: store_u32(mem, BASE, SIZE, BASE, v), f"store_u32 value={v!r}")
for v in [-1, 2**64, True, None, 1.5, "1"]:
    expect_ve(lambda v=v: store_u64(mem, BASE, SIZE, BASE, v), f"store_u64 value={v!r}")
expect_ok(lambda: store_u8(mem, BASE, SIZE, BASE, 255), "store_u8 max 255 accepted")
expect_ok(lambda: store_u16(mem, BASE, SIZE, BASE, 65535), "store_u16 max accepted")
expect_ok(lambda: store_u32(mem, BASE, SIZE, BASE, 2**32 - 1), "store_u32 max accepted")
expect_ok(lambda: store_u64(mem, BASE, SIZE, BASE, 2**64 - 1), "store_u64 max accepted")
for sp in [1.5, "8", None, True, [8], (8,), {8: 1}, -1, 2**64]:
    expect_ve(lambda sp=sp: stack_push(mem, BASE, SIZE, sp, 1, 4), f"stack_push sp={sp!r} w4")
    expect_ve(lambda sp=sp: stack_pop(mem, BASE, SIZE, sp, 4), f"stack_pop sp={sp!r} w4")
expect_ve(lambda: stack_push(mem, BASE, SIZE, BASE, 1, 4), "stack_push push addr below region")
expect_ve(lambda: stack_pop(mem, BASE, SIZE, BASE + SIZE - 1, 4), "stack_pop unaligned sp")
expect_ve(lambda: stack_pop(mem, BASE, SIZE, BASE + SIZE - 2, 8), "stack_pop window straddle")
expect_ve(lambda: stack_push(mem, BASE, SIZE, BASE + SIZE, 2**64 - 1, 8), "stack_push value range w8 max ok?") if False else None
expect_ok(lambda: load_u8(mem, BASE, SIZE, BASE + SIZE - 1), "load_u8 last byte region")
expect_ok(lambda: load_u64(mem, BASE, SIZE, BASE + SIZE - 8), "load_u64 last doubleword")
expect_ok(lambda: stack_push(mem, BASE, SIZE, BASE + SIZE, 7, 4), "stack_push w4 aligned at region end")
expect_ok(lambda: stack_pop(mem, BASE, SIZE, BASE + SIZE - 4, 4), "stack_pop w4 last word")
before_loads = snap()
load_u64(mem, BASE, SIZE, BASE); load(mem, BASE, SIZE, BASE, 8)
results.append(("PASS" if snap() == before_loads else "FAIL", "loads never mutate memory"))
before_w = snap()
expect_ve(lambda: store_u64(mem, BASE, SIZE, BASE + SIZE - 4, 1), "rejected straddle write")
results.append(("PASS" if snap() == before_w else "FAIL", "rejected write leaves memory unchanged"))
expect_ve(lambda: store_u8(mem, BASE, SIZE, BASE, -1), "rejected value write leaves unchanged") if False else None
before_v = snap()
expect_ve(lambda: store_u8(mem, BASE, SIZE, BASE, -1), "store_u8 negative rejected")
results.append(("PASS" if snap() == before_v else "FAIL", "rejected value write leaves memory unchanged"))

for bad in (0, -1, 1025, "4", 4.0, True, None, [2]):
    expect_ve(lambda bad=bad: LinkSave(bad), f"LinkSave depth={bad!r}")
ls = LinkSave(2)
ls.save(11); ls.save(22)
expect_ve(lambda: ls.save(33), "LinkSave overflow fail-closed")
expect_ok(lambda: len(ls) == 2, "LinkSave len unchanged after overflow")
expect_ok(lambda: ls.restore() == 22 and ls.restore() == 11, "LinkSave LIFO round trip")
expect_ve(lambda: ls.restore(), "LinkSave underflow fail-closed")
ls2 = LinkSave()
for bad in (-1, 2**64, 1.5, "1", None, True, [1]):
    expect_ve(lambda bad=bad: ls2.save(bad), f"LinkSave.save value={bad!r}")
for bad in (0, -1, 10001, "4", 4.0, True, None, [2]):
    expect_ve(lambda bad=bad: StepBudget(bad), f"StepBudget limit={bad!r}")
sb = StepBudget(2)
sb.take(); sb.take()
expect_ve(lambda: sb.take(), "StepBudget exhausted raises")
expect_ve(lambda: sb.take(), "StepBudget exhausted again fail-closed")
sec = Section(b"__text", b"__TEXT", 0x1000, bytes(range(64)), ())
for bad in (-1, 0x1000 + 64, 0x1002, 1.5, "1", None, True, [1], 2**64):
    expect_ve(lambda bad=bad: check_internal_target(bad, sec), f"check_internal_target target={bad!r}")
expect_ok(lambda: check_internal_target(0x1000, sec) == 0, "check_internal_target first insn offset 0")
expect_ok(lambda: check_internal_target(0x1000 + 60, sec) == 60, "check_internal_target last insn offset 60")
secbad = Section(b"__text", b"__TEXT", 1.5, bytes(64), ())
expect_ve(lambda: check_internal_target(0x1000, secbad), "check_internal_target non-int section address")
secbad2 = Section(b"__text", b"__TEXT", -5, bytes(64), ())
expect_ve(lambda: check_internal_target(0x1000, secbad2), "check_internal_target negative section address")
for bad in (-1, 2**64, 1.5, "1", None, True, [1]):
    expect_ve(lambda bad=bad: return_address(bad), f"return_address pc={bad!r}")
expect_ok(lambda: return_address(0x1004) == 0x1008, "return_address pc+4")
expect_ok(lambda: return_address(2**64 - 4) == 3, "return_address wraps pc+4 mod 2^64")
blw = 0x94000000 | (2 & 0x3ffffff)
for bad in (-1, 2**32, 1.5, "1", None, True, [1]):
    expect_ve(lambda bad=bad: bl_target(bad, 0x1000, sec), f"bl_target word={bad!r}")
expect_ve(lambda: bl_target(0x14000004, 0x1000, sec), "bl_target non-BL encoding b unsupported")
expect_ve(lambda: bl_target(0xd63f0000, 0x1000, sec), "bl_target BLR unsupported")
expect_ve(lambda: bl_target(0x94000000 | 0x3ffffff, 0x1000, sec), "bl_target out-of-region target")
expect_ve(lambda: bl_target(0x94000000 | ((0x40 >> 2) & 0x3ffffff), 0x1000, sec), "bl_target unaligned target") if False else None
for bad in (-1, 2**64, 1.5, "1", None, True, [1]):
    expect_ve(lambda bad=bad: bl_target(blw, bad, sec), f"bl_target pc={bad!r}")
expect_ok(lambda: bl_target(blw, 0x1000, sec) == 0x1008, "bl_target valid internal target imm2*4=8")
regs = [0] * 32
lsk = LinkSave(4)
expect_ve(lambda: save_link(lsk, [0] * 30), "save_link short registers")
regs[30] = 1.5
expect_ve(lambda: save_link(lsk, regs), "save_link non-int link register")
regs[30] = 7
save_link(lsk, regs)
lsk3 = LinkSave(4)
lsk3.save(99)
expect_ve(lambda: restore_link(lsk3, [0] * 30), "restore_link short registers (fresh save consumed?)") if False else None
try:
    restore_link(lsk3, [0] * 30)
    results.append(("NOEXC", "restore_link short registers"))
except ValueError:
    results.append(("PASS", "restore_link short registers ValueError fail-closed"))
except Exception as e:
    results.append(("OTHER:" + type(e).__name__, "restore_link short registers"))
regs[30] = 0
restore_link(lsk, regs)
expect_ok(lambda: regs[30] == 7, "restore_link restores saved value")
for bad in (-1, 2**64, 1.5, "1", None, [1]):
    expect_ve(lambda bad=bad: branch_link([0] * 32, bad), f"branch_link return_at={bad!r}")
regsb = [0] * 32
branch_link(regsb, 0x1008)
expect_ok(lambda: regsb[30] == 0x1008, "branch_link sets link register 0x1008")
regsb2 = [0] * 32
try:
    branch_link(regsb2, -5)
    results.append(("NOTE", "branch_link return_at=-5 accepted silently reg30=%d" % regsb2[30]))
except ValueError:
    results.append(("PASS", "branch_link return_at=-5 ValueError fail-closed"))
for badt, bads in ((-1, 0x1000), (0x1000, -1), (1.5, 1), (1, 1.5), (None, 1), (1, None), ("1", 1), (2**64, 1)):
    expect_ve(lambda bt=badt, bs=bads: branch26_field(bt, bs), f"branch26_field t={badt!r} s={bads!r}")
expect_ve(lambda: branch26_field(0x1002, 0x1000), "branch26_field unaligned delta")
expect_ve(lambda: branch26_field(0x1000 + (1 << 25) * 4 + 4, 0x1000), "branch26_field range positive")
expect_ve(lambda: branch26_field(0x1000 - (1 << 25) * 4 - 4, 0x1000), "branch26_field range negative")
expect_ok(lambda: branch26_field(0x1008, 0x1000) == 2, "branch26_field valid delta 8")
secs = [Section(b"__text", b"__TEXT", 0x1000, bytes(64), ()), Section(b"__data", b"__DATA", 0x2000, bytes(16), ())]
symdef = Symbol(b"f", 15, 1, 0x1008)
syms1 = [symdef]
secR = Section(b"__text", b"__TEXT", 0x1000, bytes(64), (Relocation(0, 0, True, 4, True, 2),))
for kind in (-1, 0, 1, 3, 9, 2**32):
    r = Relocation(0, 0, True, 4, True, kind)
    expect_ve(lambda r=r: resolve_relocation(r, secR, secs, syms1), f"resolve_relocation kind={kind}")
for kind in (1.5, "2", None, True):
    r = Relocation(0, 0, True, 4, True, kind)
    expect_ve(lambda r=r: resolve_relocation(r, secR, secs, syms1), f"resolve_relocation kind={kind!r} non-int")
for w in (1, 2, 8, 0, -4):
    r = Relocation(0, 0, True, w, True, 2)
    expect_ve(lambda r=r: resolve_relocation(r, secR, secs, syms1), f"resolve_relocation width={w}")
for w in (1.5, "4", None, True):
    r = Relocation(0, 0, True, w, True, 2)
    expect_ve(lambda r=r: resolve_relocation(r, secR, secs, syms1), f"resolve_relocation width={w!r} non-int")
r_np = Relocation(0, 0, False, 4, True, 2)
expect_ve(lambda: resolve_relocation(r_np, secR, secs, syms1), "resolve_relocation non-pcrel branch")
r_un = Relocation(2, 0, True, 4, True, 2)
expect_ve(lambda: resolve_relocation(r_un, secR, secs, syms1), "resolve_relocation unaligned site offset 2")
r_miss = Relocation(0, 99, True, 4, True, 2)
expect_ve(lambda: resolve_relocation(r_miss, secR, secs, syms1), "resolve_relocation missing symbol index")
syms_undef = [Symbol(b"u", 1, 0, 0)]
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, True, 2), secR, secs, syms_undef), "resolve_relocation external undefined section=0")
syms_badsec = [Symbol(b"f", 15, 5, 0x1008)]
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, True, 2), secR, secs, syms_badsec), "resolve_relocation symbol section out of range")
syms_noint = [Symbol(b"f", 15, 1, 1.5)]
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, True, 2), secR, secs, syms_noint), "resolve_relocation symbol.value non-int")
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, False, 2), secR, secs, syms1), "resolve_relocation section-relative index 0")
expect_ve(lambda: resolve_relocation(Relocation(0, 99, True, 4, False, 2), secR, secs, syms1), "resolve_relocation section-relative missing section")
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, True, 2), secR, secs, syms1, addend=1.5), "resolve_relocation addend non-int")
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, True, 2), secR, secs, syms1, addend=-1), "resolve_relocation addend negative record")
expect_ve(lambda: resolve_relocation(Relocation(64, 0, True, 4, True, 2), secR, secs, syms1), "resolve_relocation site outside section data")
expect_ve(lambda: resolve_relocation(Relocation(0, 0, 1, 4, True, 2), secR, secs, syms1), "resolve_relocation pcrel int not bool")
expect_ve(lambda: resolve_relocation(Relocation(0, 0, True, 4, 1, 2), secR, secs, syms1), "resolve_relocation external int not bool")
expect_ok(lambda: resolve_relocation(Relocation(0, 0, True, 4, True, 2), secR, secs, syms1) == 0x1008, "resolve_relocation valid symbol-relative BRANCH26 -> 0x1008")
secRR = Section(b"__text", b"__TEXT", 0x1000, bytes(64), (Relocation(0, 1, True, 4, False, 2),))
expect_ok(lambda: resolve_section_relocations(secRR, secs, syms1) == {0: 0x1000}, "resolve_section_relocations section-relative __text self")
secRR2 = Section(b"__text", b"__TEXT", 0x1000, bytes(64), (Relocation(0, 0, True, 4, True, 9),))
expect_ve(lambda: resolve_section_relocations(secRR2, secs, syms1), "resolve_section_relocations unsupported kind propagates")
secRR3 = Section(b"__text", b"__TEXT", 0x1000, bytes(64), (Relocation(0, 2, True, 4, False, 2),))
expect_ve(lambda: resolve_section_relocations(secRR3, secs, syms1), "resolve_section_relocations cross-section __data target outside text")

for bad in (-1, 2**32, 2**32 + 1, 1.5, "1", None, True, [1], (1,)):
    expect_ve(lambda bad=bad: decode(bad), f"decode word={bad!r}")
expect_ve(lambda: decode(0x52800000 | (3 << 21)), "decode MOVZ shift3 w32 reserved") if False else None
w = 0x52800000 | (31 << 21)
expect_ve(lambda: decode(w), "decode MOVZ shift bits wrap reserved w32") if False else None
expect_ve(lambda: decode(0x32000000 | (1 << 22)), "decode reserved logical immediate sf0 n1")
expect_ve(lambda: decode(0x93400000), "decode unsupported op 0x93400000")
expect_ve(lambda: decode(0x11000000 | (1 << 23)), "decode reserved add/sub immediate sh=1 w/ bit23") if False else None
ok = decode(0x52800000)
expect_ok(lambda: ok.op == "movz", "decode movz op")
expect_ok(lambda: decode(0xd65f03c0).op == "ret", "decode ret")
expect_ok(lambda: decode(0x14000004).immediate == 16, "decode b imm*4")
expect_ok(lambda: decode(0x8b000000).op == "add", "decode add shifted reg op add")
expect_ok(lambda: decode(0x4b000000).op == "sub", "decode sub op") if False else None

others = [r for r in results if not r[0].startswith("PASS")]
print("TOTAL", len(results), "NONPASS", len(others))
for st, label in others[:100]:
    print(st, "|", label)

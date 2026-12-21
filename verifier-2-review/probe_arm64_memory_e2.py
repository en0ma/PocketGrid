import sys
sys.path.insert(0, "/home/runner/work/_temp/pocketgrid-city/work-engineer-2")
from runtime.guest_memory import GuestMemory
from runtime.arm64_memory import (
    load_u8, load_u16, load_u32, load_u64,
    store_u8, store_u16, store_u32, store_u64,
    load, store, stack_push, stack_pop,
)

BASE, SIZE = 8, 32
fails = []

def expect_ve(fn, label):
    try:
        fn()
    except ValueError:
        return True
    except Exception as e:
        fails.append(f"{label}: raised {type(e).__name__}: {e} (expected ValueError)")
        return False
    fails.append(f"{label}: NO exception (expected ValueError)")
    return False

def expect_ok(fn, label):
    try:
        fn()
        return True
    except Exception as e:
        fails.append(f"{label}: raised {type(e).__name__}: {e} (expected success)")
        return False

mem = GuestMemory(64)
base, size = BASE, SIZE

# 1. non-integer addresses for every load/store width helper
bad_addrs = [1.5, "8", None, True, False, [8], (8,), {8: 1}]
for fn in (load_u8, load_u16, load_u32, load_u64, load):
    for a in bad_addrs:
        if fn is load:
            expect_ve(lambda fn=fn, a=a: fn(mem, base, size, a, 4), f"{fn.__name__} addr={a!r}")
        else:
            expect_ve(lambda fn=fn, a=a: fn(mem, base, size, a), f"{fn.__name__} addr={a!r}")
for fn in (store_u8, store_u16, store_u32, store_u64, store):
    for a in bad_addrs:
        if fn is store:
            expect_ve(lambda fn=fn, a=a: fn(mem, base, size, a, 0, 4), f"{fn.__name__} addr={a!r}")
        else:
            expect_ve(lambda fn=fn, a=a: fn(mem, base, size, a, 0), f"{fn.__name__} addr={a!r}")

# 2. bad region bounds
for bb, bs in [(-1, 8), (8, -1), (1.5, 8), (8, 1.5), (None, 8), ("8", 8), (True, 8), (8, True)]:
    expect_ve(lambda bb=bb, bs=bs: load_u8(mem, bb, bs, 8), f"load_u8 base={bb!r} size={bs!r}")
    expect_ve(lambda bb=bb, bs=bs: store_u8(mem, bb, bs, 8, 0), f"store_u8 base={bb!r} size={bs!r}")
    expect_ve(lambda bb=bb, bs=bs: stack_push(mem, bb, bs, 16, 0, 4), f"push base={bb!r} size={bs!r}")
    expect_ve(lambda bb=bb, bs=bs: stack_pop(mem, bb, bs, 16, 4), f"pop base={bb!r} size={bs!r}")

# 3. malformed widths (generic + stack)
for w in [0, 3, 5, 16, -4, 2**64, True, False, None, 1.5, "4", [4]]:
    expect_ve(lambda w=w: load(mem, base, size, base, w), f"load width={w!r}")
    expect_ve(lambda w=w: store(mem, base, size, base, 0, w), f"store width={w!r}")
for w in [1, 2, 16, 0, True, None, 1.5, "4"]:
    expect_ve(lambda w=w: stack_push(mem, base, size, base + SIZE, 0, w), f"push width={w!r}")
    expect_ve(lambda w=w: stack_pop(mem, base, size, base + SIZE, w), f"pop width={w!r}")

# malformed stack width must raise ValueError BEFORE any check of sp (even bogus sp)
for w in [1, 2, 3, 16, True, None, 1.5]:
    try:
        stack_push(mem, base, size, "bogus-sp", 0, w)
        fails.append(f"push width={w!r} bogus sp: NO exception")
    except ValueError:
        pass
    except Exception as e:
        fails.append(f"push width={w!r} bogus sp: {type(e).__name__} (expected ValueError)")
    try:
        stack_pop(mem, base, size, "bogus-sp", w)
        fails.append(f"pop width={w!r} bogus sp: NO exception")
    except ValueError:
        pass
    except Exception as e:
        fails.append(f"pop width={w!r} bogus sp: {type(e).__name__} (expected ValueError)")

# 4. bad sp values
for sp in [1.5, "16", None, True, [16], 2**64]:
    expect_ve(lambda sp=sp: stack_push(mem, base, size, sp, 0, 4), f"push sp={sp!r}")
    expect_ve(lambda sp=sp: stack_pop(mem, base, size, sp, 4), f"pop sp={sp!r}")

# 5. bad values per width limit
LIM = {1: 256, 2: 65536, 4: 2**32, 8: 2**64}
for w in (1, 2, 4, 8):
    limit = LIM[w]
    for v in [-1, limit, limit + 1, 2**64, True, False, None, 1.5, "5", [5]]:
        expect_ve(lambda w=w, v=v: store(mem, base, size, base, v, w), f"store w={w} value={v!r}")
        if w == 1:
            expect_ve(lambda v=v: store_u8(mem, base, size, base, v), f"store_u8 value={v!r}")
        if w == 2:
            expect_ve(lambda v=v: store_u16(mem, base, size, base, v), f"store_u16 value={v!r}")
        if w == 4:
            expect_ve(lambda v=v: store_u32(mem, base, size, base, v), f"store_u32 value={v!r}")
            expect_ve(lambda v=v: stack_push(mem, base, size, base + SIZE, v, 4), f"push4 value={v!r}")
        if w == 8:
            expect_ve(lambda v=v: store_u64(mem, base, size, base, v), f"store_u64 value={v!r}")
            expect_ve(lambda v=v: stack_push(mem, base, size, base + SIZE, v, 8), f"push8 value={v!r}")
# boundary: exactly limit-1 accepted for each width
expect_ok(lambda: store(mem, base, size, base, 255, 1), "store w1 255 ok")
expect_ok(lambda: store(mem, base, size, base, 65535, 2), "store w2 max ok")
expect_ok(lambda: store(mem, base, size, base, 2**32 - 1, 4), "store w4 max ok")
expect_ok(lambda: store(mem, base, size, base, 2**64 - 1, 8), "store w8 max ok")
expect_ok(lambda: stack_push(mem, base, size, base + SIZE, 2**32 - 1, 4), "push4 max ok")
expect_ok(lambda: stack_push(mem, base, size, base + SIZE, 2**64 - 1, 8), "push8 max ok")

# 6. boundary accepts: value exactly limit-1 ok; address exactly last byte ok
expect_ok(lambda: store_u8(mem, base, size, base + SIZE - 1, 255), "store_u8 last byte 255")
expect_ok(lambda: store_u16(mem, base, size, base + SIZE - 2, 65535), "store_u16 last halfword")
expect_ok(lambda: store_u32(mem, base, size, base + SIZE - 4, 2**32 - 1), "store_u32 last word")
expect_ok(lambda: store_u64(mem, base, size, base + SIZE - 8, 2**64 - 1), "store_u64 last dw")
expect_ok(lambda: load_u64(mem, base, size, base + SIZE - 8), "load_u64 last dw")

# 7. rejected writes leave memory unchanged (unaligned + OOB + bad value combined)
mem2 = GuestMemory(64)
mem2.write(base, bytes(range(32)))
snap = mem2.read(base, SIZE)
for bad in [lambda: store_u64(mem2, base, size, base + 4, 1),
            lambda: store_u32(mem2, base, size, base + SIZE, 1),
            lambda: store_u8(mem2, base, size, base - 1, 1),
            lambda: store_u8(mem2, base, size, base, 300),
            lambda: store_u8(mem2, base, size, base, True),
            lambda: stack_push(mem2, base, size, base + SIZE + 4, 1, 4),
            lambda: stack_push(mem2, base, size, base + SIZE, 2**32, 4)]:
    try:
        bad()
        fails.append("rejected-write probe: NO exception")
    except ValueError:
        pass
    except Exception as e:
        fails.append(f"rejected-write probe: {type(e).__name__}")
if mem2.read(base, SIZE) != snap:
    fails.append("rejected-write probe: memory changed")

# 8. load never writes
mem3 = GuestMemory(64)
before = bytes(mem3.read(0, 64))
load_u64(mem3, base, size, base)
load(mem3, base, size, base, 8)
stack_pop(mem3, base, size, base + SIZE, 4) if False else None
try:
    stack_pop(mem3, base, size, base + SIZE - 4, 4)
except ValueError as e:
    fails.append(f"stack_pop at base+SIZE-4 raised: {e}")
if bytes(mem3.read(0, 64)) != before:
    fails.append("load probe: memory changed")

# 9. bool sp/width/address rejected (fail closed) - covered above; check int subclass
class MyInt(int):
    pass
expect_ve(lambda: load_u8(mem, base, size, MyInt(8)), "load_u8 int-subclass addr")
expect_ve(lambda: store_u8(mem, base, size, 8, MyInt(5)), "store_u8 int-subclass value")
expect_ve(lambda: load(mem, base, size, base, MyInt(4)), "load int-subclass width")

print("FAILS:" if fails else "ALL PROBES PASS")
for f in fails:
    print(" -", f)

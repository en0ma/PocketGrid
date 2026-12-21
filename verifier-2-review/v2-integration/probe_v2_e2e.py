import sys, struct
sys.path.insert(0, "/home/runner/work/_temp/pocketgrid-city/work-verifier-2")
sys.path.insert(0, "/home/runner/work/_temp/pocketgrid-city/work-verifier-2/factory")
from test_macho_records import fixture
from runtime.object_execution import execute_object

def demo(words, expect, label, textoff=300):
    b = bytearray(fixture()); b.extend(b"\0"*(400-len(b)))
    struct.pack_into("<I", b, 162, 0)
    struct.pack_into("<I", b, 144, len(words)*4)
    struct.pack_into("<I", b, 152, textoff)
    for i, w in enumerate(words):
        struct.pack_into("<I", b, textoff+4*i, w)
    try:
        r = execute_object(bytes(b))
        assert r == expect, (label, r, expect)
        print("OK", label, r)
    except Exception as e:
        print("FAIL", label, type(e).__name__, e); raise

demo([0xd28000a0, 0x91004c00, 0xd65f03c0], 24, "arith-add-imm")
demo([0xd2801fe0, 0xd28001e1, 0xaa010000, 0xd65f03c0], 255, "logical-orr-reg")
demo([0xd2801fe0, 0xd28001e1, 0x8a010000, 0xd65f03c0], 15, "logical-and-reg")
demo([0xd2801fe0, 0xd28001e1, 0xca010000, 0xd65f03c0], 240, "logical-eor-reg")
demo([0xd2800c80, 0xd28000e1, 0xcb010000, 0xd65f03c0], 93, "arith-sub-reg")
demo([0xd2800c80, 0xd28000e1, 0x8b010400, 0xd65f03c0], 114, "arith-add-lsl1")
demo([0xd2800c80, 0xd28000e1, 0x8b410800, 0xd65f03c0], 101, "arith-add-lsr2")
demo([0xd28000e0, 0x94000002, 0xd65f03c0, 0x91000400, 0xd65f03c0], 8, "internal-bl-leaf")
demo([0xd28000e0,0x94000002,0xd65f03c0,0x94000002,0xd65f03c0,0x91000400,0xd65f03c0], 8, "internal-bl-nested")
demo([0xd2802001,0xd28009a0,0xf9000020,0xf9400022,0x91000440,0xd65f03c0], 78, "mem-str-ldr-roundtrip")
# relocations end-to-end: section-relative BRANCH26 reloc site b -> target0 (movz/ret)
b = bytearray(fixture())
struct.pack_into("<Q", b, 252, 8)
struct.pack_into("<I", b, 164, 1)
struct.pack_into("<I", b, 160, 220)
info = (1)|(1<<24)|(1<<26)|(2<<28)
struct.pack_into("<iI", b, 220, 8, info)
words = [0xd28000e0, 0xd65f03c0, 0x14000000]
for i, w in enumerate(words):
    struct.pack_into("<I", b, 208+4*i, w)
r = execute_object(bytes(b))
assert r == 7, r
print("OK reloc-section-relative-branch", r)
print("ALL-E2E-OK")

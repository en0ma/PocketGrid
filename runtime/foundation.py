"""Clean-room Foundation Unicode string measurement and canonical equality.

Public Foundation semantics implemented from public documentation only:
Swift String.count (extended grapheme clusters), String.utf8.count,
NSString.length (UTF-16 code units), Swift String == (canonical equivalence)
and NSString.isEqual(to:) (literal comparison).

Observed native rows: conformance/reference/captures/50641221348/foundation.json
(captured-not-promoted; source probe conformance/apple/FoundationProbe.swift,
run 50641221348). Approximations are marked inferred and are unobserved in the
capture; absent observations are unverified, not passing.
"""
import unicodedata as _ud

ZWJ = "\u200d"
ZWNJ = "\u200c"
CR = "\r"
LF = "\n"
REGIONAL_INDICATOR = set(chr(c) for c in range(0x1F1E6, 0x1F200))
# UAX #29 Prepend list as recalled from public Unicode data (inferred list).
PREPEND = set(
    chr(c) for c in list(range(0x0600, 0x0606)) + [0x06DD, 0x070F, 0x0890,
    0x0891, 0x08E2, 0x0D4E, 0x110BD, 0x110CD] + list(range(0x111C2, 0x111C4))
    + [0x1193F, 0x11941, 0x11A3A] + list(range(0x11A84, 0x11A8A))
    + [0x11D46, 0x11F02]
)


def _hangul_syllable_type(ch):
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3:
        return "LVT" if (o - 0xAC00) % 28 else "LV"
    return None


def _is_l(ch):
    o = ord(ch)
    return (0x1100 <= o <= 0x115F) or (0xA960 <= o <= 0xA97C)


def _is_v(ch):
    o = ord(ch)
    return (0x1160 <= o <= 0x11A7) or (0xD7B0 <= o <= 0xD7C6)


def _is_t(ch):
    o = ord(ch)
    return (0x11A8 <= o <= 0x11FF) or (0xD7CB <= o <= 0xD7FB)


def gcb_class(ch):
    """UAX #29 Grapheme_Cluster_Break value approximation."""
    if ch == CR:
        return "CR"
    if ch == LF:
        return "LF"
    if ch == ZWJ:
        return "ZWJ"
    if ch == ZWNJ:
        return "Extend"  # ZWNJ Grapheme_Extend (inferred)
    if ch in REGIONAL_INDICATOR:
        return "RI"
    o = ord(ch)
    if ch in PREPEND:
        return "Prepend"
    syl = _hangul_syllable_type(ch)
    if syl:
        return syl
    if _is_l(ch):
        return "L"
    if _is_v(ch):
        return "V"
    if _is_t(ch):
        return "T"
    cat = _ud.category(ch)
    if cat in ("Mn", "Me"):
        return "Extend"  # Grapheme_Extend approximated by Mn|Me (inferred)
    if cat == "Mc":
        return "SpacingMark"  # SpacingMark approximated by Mc (inferred)
    if cat in ("Cc", "Cf", "Zl", "Zp"):
        return "Control"  # minus ZWJ/ZWNJ above; Prepend listed above (inferred)
    return "Other"


def _is_extpict(ch):
    """Extended_Pictographic approximation: So symbols with wide/fullwidth EAW
    plus text-presentation letter symbols (inferred)."""
    o = ord(ch)
    if o in (0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139):
        return True
    if _ud.category(ch) != "So":
        return False
    return _ud.east_asian_width(ch) in ("W", "F")


def _break_before(cps, i):
    """True when a grapheme cluster boundary sits before cps[i]."""
    prev = gcb_class(cps[i - 1])
    cur = gcb_class(cps[i])
    if prev == "CR" and cur == "LF":
        return False  # GB3
    if prev in ("Control", "CR", "LF"):
        return True  # GB4
    if cur in ("Control", "CR", "LF"):
        return True  # GB5
    # Hangul
    if prev == "L" and cur in ("L", "V", "LV", "LVT"):
        return False
    if prev in ("LV", "V") and cur in ("V", "T"):
        return False
    if prev in ("LVT", "T") and cur == "T":
        return False
    if cur in ("Extend", "ZWJ"):
        return False  # GB9
    if cur == "SpacingMark":
        return False  # GB9a
    if prev == "Prepend":
        return False  # GB9b
    if _is_extpict(cps[i]) and prev == "ZWJ":
        j = i - 2
        while j >= 0 and gcb_class(cps[j]) == "Extend":
            j -= 1
        if j >= 0 and _is_extpict(cps[j]):
            return False  # GB11
    if cur == "RI" and prev == "RI":
        # GB12/GB13: pair regional indicators; break only between pairs.
        run = 1
        j = i - 2
        while j >= 0 and gcb_class(cps[j]) == "RI":
            run += 1
            j -= 1
        if run % 2 == 1:
            return False
    return True  # GB999


def _reject_lone_surrogates(s):
    for ch in s:
        o = ord(ch)
        if 0xD800 <= o <= 0xDFFF:
            raise ValueError(
                f"lone surrogate U+{o:04X} in input: unsupported "
                "(native observation absent; unverified, not passing)")


def grapheme_clusters(s):
    """Extended grapheme clusters per UAX #29 approximation."""
    _reject_lone_surrogates(s)
    cps = list(s)
    if not cps:
        return []
    starts = [0]
    for i in range(1, len(cps)):
        if _break_before(cps, i):
            starts.append(i)
    starts.append(len(cps))
    return ["".join(cps[starts[k]:starts[k + 1]]) for k in range(len(starts) - 1)]


def count_graphemes(s):
    """Swift String.count: extended grapheme clusters."""
    return len(grapheme_clusters(s))


def utf8_count(s):
    """Swift String.utf8.count: UTF-8 code units (bytes)."""
    _reject_lone_surrogates(s)
    return len(s.encode("utf-8"))


def utf16_count(s):
    """NSString.length: UTF-16 code units."""
    _reject_lone_surrogates(s)
    return len(s.encode("utf-16-be")) // 2


def nfc(s):
    """NFC-normalized code point sequence (unicodedata.normalize)."""
    _reject_lone_surrogates(s)
    return _ud.normalize("NFC", s)


def swift_equal(a, b):
    """Swift String ==: canonical equivalence (equal NFC sequences)."""
    return nfc(a) == nfc(b)


def ns_equal(a, b):
    """NSString.isEqual(to:): literal UTF-16 code unit comparison."""
    _reject_lone_surrogates(a)
    _reject_lone_surrogates(b)
    return a.encode("utf-16-be") == b.encode("utf-16-be")

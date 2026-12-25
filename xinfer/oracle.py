"""Independent integer witnesses for LAB-2 fixture construction only."""

from collections.abc import Iterator
from hashlib import sha256


TASKS = {
    "heads": ("queries: Int, kv: Int",
              "Map each query head to its contiguous KV group. Reject nonpositive or uneven ratios with [-1]."),
    "layout": ("rows: Int, width: Int, bits: Int",
               "Return [packed U32 count, scale count, bias count] for an affine matrix, groups of 64 per row. Reject nonpositive dimensions, partial groups or bits outside 4/5/6 with [-1]."),
    "unpack": ("bits: Int, octets: List[Int]",
               "Decode one group of 64 unsigned codes, little-endian contiguous low bits first. Reject wrong byte count, nonbytes or bits outside 4/5/6 with [-1]."),
    "visible": ("position: Int, window: Int",
                "Return [first, exclusive end] absolute visible keys for a zero-based causal query including itself. Window 0 means full. Reject negative inputs with [-1]."),
    "layers": ("count: Int, period: Int, theta: Int",
               "Return per-layer RoPE theta, zero every period-th layer (full attention), theta otherwise. Reject any nonpositive input with [-1]."),
}


Vector = tuple[str, list[int | list[int]], list[int]]


def vectors(seed: bytes) -> Iterator[Vector]:
    data = sha256(seed).digest()
    q = 1 + data[0] % 8
    k = 1 + data[1] % 4
    for queries, kv in [(32, 2), (4, 2), (1, 1), (k*q, k), (5, 2), (0, 2), (1, 0), (-2, 1), (4, -2)]:
        valid = queries > 0 and kv > 0 and queries % kv == 0
        yield "heads", [queries, kv], [h * kv // queries for h in range(queries)] if valid else [-1]

    for bits in (4, 5, 6):
        for rows, width in [(4096, 6656), (256, 6656), (6656, 19968), (q, 64*k), (1, 64)]:
            groups = rows * (width // 64)
            yield "layout", [rows, width, bits], [groups * bits * 2, groups, groups]
        for codes in ([0, (1 << bits)-1] * 32,
                      [b % (1 << bits) for b in sha256(data).digest() + data]):
            packed = sum(code << (bits*i) for i, code in enumerate(codes))
            yield "unpack", [bits, list(packed.to_bytes(8*bits, "little"))], codes
    for dims in [[0, 64, 4], [2, 32, 5], [1, 65, 6], [1, 64, 8], [1, -64, 4], [2, 0, 4]]:
        yield "layout", dims, [-1]
    for bits, octets in [(3, [0]*24), (4, [0]*31), (5, [0]*41), (6, [256]*48), (4, [-1]*32)]:
        yield "unpack", [bits, octets], [-1]

    for pos, window in [(0, 0), (17, 0), (2047, 2048), (2048, 2048), (131071, 2048),
                        (data[2], q), (16, 1), (-1, 2), (1, -1)]:
        if min(pos, window) < 0:
            yield "visible", [pos, window], [-1]
        else:
            keys = range(pos + 1)[-window:]
            yield "visible", [pos, window], [keys.start, keys.stop]
    for count, period, theta in [(52, 4, 500000), (4, 2, 500000), (1, 1, 10), (q+2, k, 1+data[3]),
                                 (0, 1, 1), (1, 0, 1), (2, 2, -1)]:
        angles = [theta] * count
        if min(count, period, theta) > 0:
            for i in range(period-1, count, period):
                angles[i] = 0
            yield "layers", [count, period, theta], angles
        else:
            yield "layers", [count, period, theta], [-1]

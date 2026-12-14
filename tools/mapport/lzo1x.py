"""lzo1x.py - LZO1X decompression in plain Python (written from the published LZO1X stream format).

decompress(data) -> bytes. Raises LzoError on a broken stream.
"""


class LzoError(Exception):
    pass


def _copy_match(out, dist, n):
    start = len(out) - dist
    if start < 0:
        raise LzoError("match reaches before the start of the output")
    if dist >= n:
        out += out[start:start + n]
    else:  # overlapping: repeats the last dist bytes
        for i in range(n):
            out.append(out[start + i])


def decompress(src, max_out=1 << 30):
    src = bytes(src)
    n = len(src)
    out = bytearray()
    ip = 0

    def byte():
        nonlocal ip
        if ip >= n:
            raise LzoError("input ended early")
        b = src[ip]
        ip += 1
        return b

    def long_len(base):
        t = 0
        while True:
            b = byte()
            if b:
                return t + base + b
            t += 255

    def literals(count):
        nonlocal ip
        if ip + count > n:
            raise LzoError("input ended early")
        out.extend(src[ip:ip + count])
        ip += count

    state = "loop"
    t = 0
    first = byte()
    if first > 17:
        t = first - 17
        literals(t)
        state = "match_next" if t < 4 else "first_literal_run"
        if t < 4:
            t = byte()
            state = "match"
    else:
        ip = 0
    while True:
        if len(out) > max_out:
            raise LzoError("output too large")
        if state == "loop":
            t = byte()
            if t >= 16:
                state = "match"
                continue
            if t == 0:
                t = long_len(15)
            literals(t + 3)
            state = "first_literal_run"
            continue
        if state == "first_literal_run":
            t = byte()
            if t >= 16:
                state = "match"
                continue
            dist = 1 + 0x0800 + (t >> 2) + (byte() << 2)
            _copy_match(out, dist, 3)
            state = "match_done"
            continue
        if state == "match":
            if t >= 64:
                dist = 1 + ((t >> 2) & 7) + (byte() << 3)
                _copy_match(out, dist, (t >> 5) + 1)
            elif t >= 32:
                t &= 31
                if t == 0:
                    t = long_len(31)
                b0, b1 = byte(), byte()
                dist = 1 + (b0 >> 2) + (b1 << 6)
                _copy_match(out, dist, t + 2)
            elif t >= 16:
                hi = (t & 8) << 11
                t &= 7
                if t == 0:
                    t = long_len(7)
                b0, b1 = byte(), byte()
                dist = hi + (b0 >> 2) + (b1 << 6)
                if dist == 0:
                    if ip != n:
                        raise LzoError("data after the end marker")
                    return bytes(out)
                _copy_match(out, dist + 0x4000, t + 2)
            else:
                dist = 1 + (t >> 2) + (byte() << 2)
                _copy_match(out, dist, 2)
            state = "match_done"
            continue
        if state == "match_done":
            t = src[ip - 2] & 3
            if t == 0:
                state = "loop"
                continue
            literals(t)
            t = byte()
            state = "match"
            continue

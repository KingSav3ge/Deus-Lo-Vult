def decompress(src, out_len=None):
    """Pure-Python LZO1X decompressor (safe variant)."""
    dst = bytearray(); ip = 0; n = len(src)
    def lit(cnt):
        nonlocal ip
        dst.extend(src[ip:ip+cnt]); ip += cnt
    t = src[ip]
    state = 0
    if t > 17:
        ip += 1; lit(t - 17); state = 4 if t - 17 >= 4 else t - 17
        t = src[ip]; ip += 1
        # fallthrough into match handling
        first = True
    else:
        first = False
        t = src[ip]; ip += 1
    while True:
        if t < 16:
            if state == 0:
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 15 + src[ip]; ip += 1
                lit(t + 3); state = 4
                t = src[ip]; ip += 1
                continue
            elif state < 4:
                # 2-byte match, distance short
                d = 1 + (t >> 2) + (src[ip] << 2); ip += 1
                cnt = 2
            else:
                d = 1 + 0x800 + (t >> 2) + (src[ip] << 2); ip += 1
                cnt = 3
        elif t >= 64:
            d = 1 + ((t >> 2) & 7) + (src[ip] << 3); ip += 1
            cnt = (t >> 5) + 1
        elif t >= 32:
            cnt = t & 31
            if cnt == 0:
                while src[ip] == 0:
                    cnt += 255; ip += 1
                cnt += 31 + src[ip]; ip += 1
            cnt += 2
            d = 1 + ((src[ip] | (src[ip+1] << 8)) >> 2)
            t2 = src[ip]; ip += 2
            t = t2
            # state from low bits handled below
            _copy(dst, d, cnt)
            s = t & 3
            if s:
                lit(s); state = s
            else:
                state = 0
            t = src[ip]; ip += 1
            continue
        else:  # 16..31
            cnt = t & 7
            if cnt == 0:
                while src[ip] == 0:
                    cnt += 255; ip += 1
                cnt += 7 + src[ip]; ip += 1
            cnt += 2
            v = src[ip] | (src[ip+1] << 8)
            d = ((t & 8) << 11) + (v >> 2)
            ip += 2
            if d == 0:
                break  # end of stream
            d += 0x4000
            _copy(dst, d, cnt)
            s = v & 3
            if s:
                lit(s); state = s
            else:
                state = 0
            t = src[ip]; ip += 1
            continue
        _copy(dst, d, cnt)
        s = t & 3 if t < 16 or t >= 64 else 0
        s = t & 3
        if s:
            lit(s); state = s
        else:
            state = 0
        t = src[ip]; ip += 1
    return bytes(dst)

def _copy(dst, d, cnt):
    start = len(dst) - d
    if start < 0:
        raise ValueError("lookbehind overrun")
    if d >= cnt:
        dst.extend(dst[start:start+cnt])
    else:
        for i in range(cnt):
            dst.append(dst[start+i])

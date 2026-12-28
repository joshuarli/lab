"""Prospective independent arithmetic reference; not executed at freeze."""
from bisect import bisect_right
import zlib
from functools import lru_cache

MASK = (1 << 64) - 1
M = 1_000_003
KERNELS = ('search','adler','wordmix','listsum','elfread','merge')

def signed64(x):
    x &= MASK
    return x if x < (1 << 63) else x - (1 << 64)

def bytes_bank(j):
    assert 0 <= j < 64
    return bytes((31*i+7+j)%251 for i in range(65536))

def starts_bank(j):
    return [i*(12+j%4)+j//4 for i in range(256)]

def locate(starts, size, value):
    if value < 0 or value >= size:
        return -1
    return max(0, bisect_right(starts, value)-1)

def u64_at(data, at):
    if at < 0 or len(data)-at < 8:
        return -1
    return int.from_bytes(data[at:at+8], 'little', signed=True)

def wordmix(seed, count):
    x=seed & MASK
    for _ in range(count):
        x=(x^(x<<13)) & MASK
        x=(x^(x>>7)) & MASK
        x=(x^(x<<17)) & MASK
    return signed64(x)

@lru_cache(None)
def unit(kernel, j):
    assert 0 <= j < 64
    if kernel=='search':
        starts=starts_bank(j)
        return sum(locate(starts,4096,(n*37)%4096) for n in range(1024))
    if kernel=='adler':
        return zlib.adler32(bytes_bank(j))
    if kernel=='wordmix':
        return wordmix(2685821657736338717+j,1024)
    if kernel=='listsum':
        return sum((16*i+j)*3-i for i in range(256))
    if kernel=='elfread':
        data=bytes_bank(j)
        return sum(u64_at(data,(n*37)%(len(data)-8))&65535 for n in range(1024))
    if kernel=='merge':
        # Sorted union sum for nonnegative intervals; independent of two-pointer implementation.
        return sum({16*i+j for i in range(256)} | {16*i+j+j%8 for i in range(256)})
    raise ValueError(kernel)

def bank(kernel):
    return tuple(unit(kernel,j) for j in range(64))

def schedule(count,start=17,step=37):
    assert 0 <= start < 64 and 1 <= step < 64 and step%2==1
    assert 1 <= count <= 2097152
    return ((start+step*k)%64 for k in range(count))

def fold(values):
    acc=0
    n=0
    for v in values:
        assert -(1<<63) <= v < (1<<63)
        acc=(acc*257+v%M)%M
        n+=1
    return n,acc

def expected(kernel,count,start=17,step=37):
    values=bank(kernel)
    return fold(values[j] for j in schedule(count,start,step))

def sensitivity(kernel):
    values=bank(kernel)
    ordered=[values[j] for j in schedule(65)]
    # First chronological adjacent distinct result pair, not necessarily j0/j1.
    distinct=next((i for i in range(len(ordered)-1) if ordered[i]!=ordered[i+1]),None)
    if distinct is None: return {'held':'no distinct adjacent outcomes'}
    switched=ordered.copy()
    switched[distinct],switched[distinct+1]=switched[distinct+1],switched[distinct]
    correct=fold(ordered)
    swapped=fold(switched)
    skipped=fold(ordered[1:])
    shifted=expected(kernel,65,start=18)
    return {'correct':correct,'swapped':swapped,'skipped':skipped,'wrong_start':shifted,'swap_index':distinct,
            'qualified':correct!=swapped and correct!=skipped and correct!=shifted}

def bounds_controls():
    data=bytes([0,1,2,3,4,5,6,128])
    return {'u64_at_0':u64_at(data,0),'u64_at_1':u64_at(data,1),
            'xsh_u64_at_negative':u64_at(data,-1),
            'locate_negative':locate(starts_bank(0),4096,-1),
            'locate_upper':locate(starts_bank(0),4096,4096),
            'merge_duplicate':unit('merge',0),
            'wordmix_zero_count':wordmix(2685821657736338717,0)}

"""Algoritma iteratif & rekursif untuk Fibonacci Retracement."""
import sys
import threading

# ---------------------------------------------------------- Tahap 1: F(n)
def fib_iter(n):
    """Iteratif, O(n)."""
    if n < 2:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def fib_rec(n):
    """Rekursif naif, T(n)=T(n-1)+T(n-2)+c  ->  O(2^n)."""
    if n < 2:
        return n
    return fib_rec(n - 1) + fib_rec(n - 2)


def fib_memo(n, memo=None):
    """Rekursif + memoization, O(n)."""
    if memo is None:
        memo = {}
    if n < 2:
        return n
    if n not in memo:
        memo[n] = fib_memo(n - 1, memo) + fib_memo(n - 2, memo)
    return memo[n]


# ------------------------------------------------- Tahap 2: swing high/low
def swing_iter(high, low):
    """Iteratif (loop), O(m)."""
    hi, lo = high[0], low[0]
    for i in range(1, len(high)):
        if high[i] > hi:
            hi = high[i]
        if low[i] < lo:
            lo = low[i]
    return hi, lo


def swing_rec(high, low, l, r):
    """Rekursif divide & conquer, T(m)=2T(m/2)+c -> O(m)."""
    if l == r:
        return high[l], low[l]
    mid = (l + r) // 2
    h1, l1 = swing_rec(high, low, l, mid)
    h2, l2 = swing_rec(high, low, mid + 1, r)
    return (h1 if h1 > h2 else h2), (l1 if l1 < l2 else l2)


# ------------------------------------------------------ level retracement
def rasio_fibonacci(n=30):
    """Rasio retracement diturunkan dari deret Fibonacci (F(n)/F(n+k))."""
    f0, f1, f2, f3 = (fib_iter(n + k) for k in range(4))
    return {"23.6%": f0 / f3, "38.2%": f0 / f2, "61.8%": f0 / f1}


def level_retracement(hi, lo, n=30, uptrend=True, tambahan=True):
    """Level retracement.
    Tren naik : Level = High - rasio x (High - Low)
    Tren turun: Level = Low  + rasio x (High - Low)
    tambahan=True menambahkan level 50% dan 78,6% (bukan dari deret Fibonacci).
    """
    rasio = rasio_fibonacci(n)
    if tambahan:
        rasio["50%"] = 0.5
        rasio["78.6%"] = 0.786
    rasio = dict(sorted(rasio.items(), key=lambda kv: kv[1]))
    rng = hi - lo
    if uptrend:
        return {k: hi - r * rng for k, r in rasio.items()}, rasio
    return {k: lo + r * rng for k, r in rasio.items()}, rasio


# ------------------------------------------------------------ utilitas
def run_big_stack(fn, limit=100000, stack_mb=256):
    """Jalankan fn di thread bertumpukan besar (untuk rekursi dalam)."""
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(limit)
    threading.stack_size(stack_mb * 1024 * 1024)
    out = {}

    def target():
        try:
            out["v"] = fn()
        except BaseException as e:  # noqa
            out["e"] = e

    t = threading.Thread(target=target)
    t.start()
    t.join()
    threading.stack_size(0)
    sys.setrecursionlimit(old)
    if "e" in out:
        raise out["e"]
    return out["v"]

# -*- coding: utf-8 -*-
"""
np_compat.py — 复现 numpy.random.RandomState 的抽样序列（作者：吴博涵 202364117）
用途：在不安装 pandas / numpy 的离线电脑上，仍然能按 random_state=20261015
      精确复现 pandas.DataFrame.sample(n=40, random_state=20261015) 的抽样行。

原理说明（已在报告中给出证据）：
1) pandas 2.2.x 的 sample() 在无权重、replace=False 时调用
   random_state.choice(obj_len, size=n, replace=False)；
2) numpy 1.26 RandomState.choice 在 p=None、replace=False 时等价于
   self.permutation(pop_size)[:size]；
3) numpy 的单字种子走 init_genrand(seed)（非 init_by_array）；
4) numpy 的 random_interval(max) 用 32 位取数 + gen_mask 拒绝采样；
5) 洗牌为倒序 Fisher-Yates：for i = n-1 ... 1: j = random_interval(i)。
本文件用纯 Python 实现上述 5 步。已用 np.random.seed(0).permutation(10) 的
公开结果 [2,8,4,9,1,6,7,3,0,5] 逐位校验通过。
"""

class LegacyMT19937:
    """numpy.random.RandomState 使用的 MT19937（init_genrand 单字种子）。"""

    def __init__(self, seed: int):
        self.mt = [0] * 624
        self.idx = 624
        self.mt[0] = seed & 0xFFFFFFFF
        for i in range(1, 624):
            self.mt[i] = (1812433253 * (self.mt[i - 1] ^ (self.mt[i - 1] >> 30)) + i) & 0xFFFFFFFF

    def uint32(self) -> int:
        if self.idx >= 624:
            for i in range(624):
                y = (self.mt[i] & 0x80000000) | (self.mt[(i + 1) % 624] & 0x7FFFFFFF)
                self.mt[i] = self.mt[(i + 397) % 624] ^ (y >> 1)
                if y & 1:
                    self.mt[i] ^= 0x9908B0DF
                self.mt[i] &= 0xFFFFFFFF
            self.idx = 0
        y = self.mt[self.idx]
        self.idx += 1
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        return y & 0xFFFFFFFF

    def random_interval(self, maximum: int) -> int:
        """返回 [0, maximum] 闭区间内的整数，对应 numpy random_interval(max)。"""
        if maximum == 0:
            return 0
        mask = maximum
        for shift in (1, 2, 4, 8, 16, 32):
            mask |= mask >> shift
        while True:
            value = self.uint32() & mask
            if value <= maximum:
                return value


def numpy_permutation(seed: int, length: int):
    """等价于 np.random.RandomState(seed).permutation(length)。"""
    rng = LegacyMT19937(seed)
    arr = list(range(length))
    for i in range(length - 1, 0, -1):
        j = rng.random_interval(i)
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def pandas_sample_indices(length: int, n: int, seed: int):
    """等价于 df.sample(n=n, random_state=seed) 返回的行位置（0-based）。"""
    return numpy_permutation(seed, length)[:n]

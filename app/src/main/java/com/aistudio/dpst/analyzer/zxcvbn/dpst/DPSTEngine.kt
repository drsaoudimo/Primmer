package com.aistudio.dpst.analyzer.zxcvbn.dpst

import java.math.BigInteger
import java.security.SecureRandom

object DPSTEngine {
    private val rand = SecureRandom()

    // Original, immutable HGS-A1 values. Never tune these to improve benchmarks.
    private val A1 = arrayOf(
        longArrayOf(7, 286, 200, 176, 120, 165),
        longArrayOf(206, 75, 129, 109, 123, 111),
        longArrayOf(43, 52, 99, 128, 111, 110),
        longArrayOf(98, 135, 112, 78, 118, 64),
        longArrayOf(77, 227, 93, 88, 69, 60),
        longArrayOf(34, 30, 73, 54, 45, 83),
        longArrayOf(182, 88, 75, 85, 54, 53),
        longArrayOf(89, 59, 37, 35, 38, 29),
        longArrayOf(18, 45, 60, 49, 62, 55),
        longArrayOf(78, 96, 29, 22, 24, 13),
        longArrayOf(14, 11, 11, 18, 12, 12),
        longArrayOf(30, 52, 52, 44, 28, 28),
        longArrayOf(20, 56, 40, 31, 50, 40),
        longArrayOf(46, 42, 29, 19, 36, 25),
        longArrayOf(22, 17, 19, 26, 30, 20),
        longArrayOf(15, 21, 11, 8, 8, 19),
        longArrayOf(5, 8, 8, 11, 11, 8),
        longArrayOf(3, 9, 5, 4, 7, 3),
        longArrayOf(6, 3, 5, 4, 5, 6)
    )

    /**
     * Bounded, A1-seeded Pollard rho. A1 only supplies parameters;
     * no spectral speedup is established. Above trivial trial factors,
     * primality uses BigInteger's probabilistic test (certainty 80).
     * A timeout is never represented as a prime or a complete factorization.
     */
    fun factorizeAll(n: BigInteger): List<BigInteger> {
        require(n >= BigInteger.valueOf(2)) { "N must be at least 2" }
        require(n.bitLength() <= 1024) { "Maximum input size: 1024 bits" }
        val deadline = System.nanoTime() + 5_000_000_000L
        var iterations = 0
        fun tick() {
            iterations++
            if (iterations > 350_000 || System.nanoTime() >= deadline || Thread.currentThread().isInterrupted) {
                throw IllegalStateException("Budget exhausted; no complete factorization. / انتهت الميزانية؛ التحليل غير مكتمل.")
            }
        }
        fun rho(value: BigInteger): BigInteger {
            val one = BigInteger.ONE
            if (!value.testBit(0)) return BigInteger.valueOf(2)
            var attempt = 0
            while (true) {
                tick()
                val row = A1[attempt % A1.size]
                val c = BigInteger.valueOf(row[2] + attempt * 19L).mod(value.subtract(one)).add(one)
                var x = BigInteger(value.bitLength(), rand).mod(value.subtract(one)).add(one)
                var y = x
                var d = one
                while (d == one) {
                    tick()
                    x = x.multiply(x).add(c).mod(value)
                    y = y.multiply(y).add(c).mod(value)
                    y = y.multiply(y).add(c).mod(value)
                    d = x.subtract(y).abs().gcd(value)
                }
                if (d != value) return d
                attempt++
            }
        }
        val pending = java.util.ArrayDeque<BigInteger>()
        val factors = mutableListOf<BigInteger>()
        pending.add(n)
        while (!pending.isEmpty()) {
            tick()
            var value = pending.removeLast()
            if (value == BigInteger.ONE) continue
            for (small in intArrayOf(2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47)) {
                val p = BigInteger.valueOf(small.toLong())
                while (value.mod(p) == BigInteger.ZERO) {
                    tick()
                    factors.add(p)
                    value = value.divide(p)
                }
            }
            if (value == BigInteger.ONE) continue
            if (value.isProbablePrime(80)) {
                factors.add(value)
            } else {
                val divisor = rho(value)
                pending.add(divisor)
                pending.add(value.divide(divisor))
            }
        }
        check(factors.fold(BigInteger.ONE) { product, factor -> product.multiply(factor) } == n)
        return factors.sorted()
    }
}

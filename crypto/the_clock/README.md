# The Clock - LACTF 2025 Crypto Writeup

## The Challenge

We're given a Python script implementing a Diffie-Hellman-style key exchange, but instead of using regular elliptic curves, it uses something called a "clock curve." Alice and Bob exchange public keys, compute a shared secret, and use it to encrypt the flag with AES.

Our goal: break the crypto and recover the flag.

## First Look at the Code

The challenge uses a curve defined by the equation:

```
x² + y² = 1 (mod p)
```

This is called a "clock curve" or "Pell conic" - it's basically a circle! Points on this circle form a group with the following addition law:

```python
def clockadd(P1, P2):
    x1, y1 = P1
    x2, y2 = P2
    x3 = x1*y2 + y1*x2
    y3 = y1*y2 - x1*x2
    return x3, y3
```

If you squint at this, it looks suspiciously like the angle addition formulas from trig class. That's not a coincidence - we'll exploit this later.

## Problem #1: Where's the Prime?

Looking at line 5 of `chall.py`:

```python
p =
```

Uh oh. The prime is missing! But we can recover it. Every point on the curve must satisfy x² + y² ≡ 1 (mod p). This means p divides (x² + y² - 1) for every point.

We have three points (base, Alice's public key, Bob's public key), so we just compute the GCD:

```python
p = gcd(x_base² + y_base² - 1, x_alice² + y_alice² - 1, x_bob² + y_bob² - 1)
```

This gives us:
```
p = 13767529254441196841515381394007440393432406281042568706344277693298736356611
```

## The Big Vulnerability

Here's where it gets spicy. The clock curve group has an order (number of elements). For p ≡ 3 (mod 4), the order is exactly **p + 1**.

Let's factor p + 1:

```
p + 1 = 2² × 39623 × 41849 × 42773 × 46511 × 47951 × 50587 × 50741 × 51971 × 54983 × 55511 × 56377 × 58733 × 61843 × 63391 × 63839 × 64489
```

Holy smooth number, Batman! Every single factor is tiny (under 65,000). This is a catastrophic weakness.

## Why Smooth = Dead

In Diffie-Hellman, security comes from the hardness of the **discrete logarithm problem**: given G and G^x, find x.

For a 253-bit number, this should be impossible. BUT if the group order is "smooth" (factors into small primes), we can use the **Pohlig-Hellman algorithm** to solve it piece by piece.

Think of it like this: instead of cracking one massive lock, we crack 17 tiny locks and combine the results. Each tiny lock corresponds to one prime factor, and since they're all small, each one falls in milliseconds.

## The Math Trick

The clock curve has a beautiful property: it's isomorphic to the multiplicative group of a field extension. Specifically:

- Map each point (x, y) to the element y + ix in F_{p²} (where i² = -1)
- Clock addition becomes regular multiplication
- The discrete log becomes a standard problem that SageMath can solve instantly

```python
# Map to F_{p²}
G = y_base + i * x_base  # Generator
A = y_alice + i * x_alice  # Alice's public key

# Solve: find alice_secret where G^alice_secret = A
alice_secret = discrete_log(A, G, p+1)
```

SageMath chews through this in about a second thanks to Pohlig-Hellman.

## Getting the Flag

With Alice's secret key recovered, we compute the shared secret:

```python
shared = B^alice_secret  # Bob's public key raised to Alice's secret
```

Map it back to clock curve coordinates, hash with MD5 to get the AES key, and decrypt:

```python
key = md5(f"{shared_x},{shared_y}".encode()).digest()
flag = AES.decrypt(ciphertext, key)
```

## Flag

```
lactf{t1m3_c0m3s_f4r_u_4all}
```

("Time comes for you all" - fitting for a clock challenge!)

## Solve Script

```python
# Run with SageMath
p = 13767529254441196841515381394007440393432406281042568706344277693298736356611

Fp2.<i> = GF(p^2, modulus=x^2 + 1)

# Points from output.txt
x_base, y_base = 13187661168110324954294058945757101408527953727379258599969622948218380874617, 5650730937120921351586377003219139165467571376033493483369229779706160055207
x_alice, y_alice = 13109366899209289301676180036151662757744653412475893615415990437597518621948, 5214723011482927364940019305510447986283757364508376959496938374504175747801
x_bob, y_bob = 1970812974353385315040605739189121087177682987805959975185933521200533840941, 12973039444480670818762166333866292061530850590498312261363790018126209960024

# Map to F_{p²}
G = Fp2(y_base) + i * Fp2(x_base)
A = Fp2(y_alice) + i * Fp2(x_alice)
B = Fp2(y_bob) + i * Fp2(x_bob)

# Pohlig-Hellman goes brrr
alice_secret = discrete_log(A, G, p+1)
shared = B^alice_secret

# Decrypt
from hashlib import md5
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

shared_x, shared_y = int(shared[1]), int(shared[0])
key = md5(f"{shared_x},{shared_y}".encode()).digest()
ct = bytes.fromhex("d345a465538e3babd495cd89b43a224ac93614e987dfb4a6d3196e2d0b3b57d9")
print(unpad(AES.new(key, AES.MODE_ECB).decrypt(ct), 16))
```

## Takeaways

1. **Always check the group order** - If it's smooth, Pohlig-Hellman destroys your security
2. **Exotic curves aren't necessarily safer** - The clock curve looks cool but has the same pitfalls as any other group-based crypto
3. **Missing parameters can be recovered** - The challenge tried to hide p, but the algebraic structure gave it away

Fun challenge that combines algebra, number theory, and good old-fashioned CTF detective work!

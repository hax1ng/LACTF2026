# Spreading Secrets Writeup

**CTF:** LA CTF 2025
**Category:** Crypto
**Points:** 290
**Solves:** 31

## The Challenge

> I heard you like sharing secrets, so I shared my secret with the polynomial that shares the secret.

We're given a Python script that implements Shamir's Secret Sharing - a classic cryptographic technique for splitting a secret into multiple "shares" where you need a minimum number of shares to reconstruct the original secret.

## Understanding the Code

Let's break down what's happening:

```python
class RNG:
    def __init__(self, seed, modulus):
        self.state = seed
        # ... big constants a, b, c, d ...

    def next(self):
        self.state = (a * self.state**3 + b * self.state**2 + c * self.state + d) % self.modulus
        return self.state
```

This is a custom Random Number Generator. It takes a seed and produces "random" numbers by computing a cubic polynomial on the previous state. Nothing too crazy here.

```python
def create_shares(secret, threshold, num_shares, p):
    rng = RNG(secret, p)  # <-- HERE'S THE BUG!
    coefficients = [secret]
    for i in range(threshold - 1):
        coefficients.append(rng.next())
    # ... create shares from polynomial ...
```

**Wait, what?** The RNG is seeded with... the secret itself? That's suspicious.

In normal Shamir's Secret Sharing, you pick random coefficients for your polynomial. But here, the coefficients aren't random - they're *derived from the secret*. This means if you know the relationship between the coefficients, you might be able to work backwards to find the secret.

## What We're Given

- The prime `p` (512 bits)
- Just ONE share: `(1, y₁)`

Normally with Shamir's Secret Sharing, you'd need at least 10 shares (the threshold) to recover anything. But because of the bug...

## The Math (Don't Panic!)

The polynomial for secret sharing looks like:

```
f(x) = secret + c₁·x + c₂·x² + ... + c₉·x⁹
```

When we evaluate at x=1:

```
f(1) = secret + c₁ + c₂ + ... + c₉ = y₁ (which we know!)
```

Here's the key insight: each coefficient depends on the previous one through the RNG!

- `c₀ = secret`
- `c₁ = a·secret³ + b·secret² + c·secret + d`
- `c₂ = a·c₁³ + b·c₁² + c·c₁ + d`
- ... and so on

So `f(1)` is actually a polynomial equation *in just the secret*:

```
secret + RNG(secret) + RNG(RNG(secret)) + ... = y₁
```

If we can build this polynomial and solve it, we get the flag!

## The Solution

The polynomial ends up being degree 3⁹ = 19,683 (each RNG iteration cubes the degree). That's big, but modern computer algebra systems can handle it.

```python
# Build the sum polynomial
current = x
sum_poly = x  # starts with just the secret

for i in range(9):
    current = a*current^3 + b*current^2 + c*current + d  # RNG step
    sum_poly = sum_poly + current

# Solve: sum_poly = y₁
target_poly = sum_poly - y1
roots = target_poly.roots()
```

SageMath finds the roots using a fancy algorithm called Cantor-Zassenhaus (basically efficient polynomial factoring over finite fields).

## Running the Solve

```bash
docker run --rm --memory=16g -v "$(pwd):/work" -w /work sagemath/sagemath:latest sage solve.sage
```

Output:
```
Step 1: degree = 3
Step 2: degree = 9
...
Step 9: degree = 19683
Finding roots...
Found 2 roots
Flag: b'lactf{d0nt_d3r1v3_th3_wh0l3_p0lyn0m14l_fr0m_th3_s3cr3t_t00!!!}'
```

## Flag

```
lactf{d0nt_d3r1v3_th3_wh0l3_p0lyn0m14l_fr0m_th3_s3cr3t_t00!!!}
```

## The Lesson

The flag says it all: **don't derive the whole polynomial from the secret!**

Shamir's Secret Sharing is secure when the polynomial coefficients are truly random and independent of the secret. The moment you create a mathematical relationship between the secret and the coefficients, you've potentially leaked information.

In this case, seeding the RNG with the secret created a deterministic relationship that let us express everything as one big equation in the secret - turning a problem that should require 10 shares into one solvable with just 1.

## Solve Script

```python
#!/usr/bin/env sage
pari.allocatemem(8*10^9)

p = 12670098302188507742440574100120556372985016944156009521523684257469947870807586552014769435979834701674318132454810503226645543995288281801918123674138911
y1 = 6435837956013280115905597517488571345655611296436677708042037032302040770233786701092776352064370211838708484430835996068916818951183247574887417224511655

a = 4378187236568178488156374902954033554168817612809876836185687985356955098509507459200406211027348332345207938363733672019865513005277165462577884966531159
b = 5998166089683146776473147900393246465728273146407202321254637450343601143170006002385750343013383427197663710513197549189847700541599566914287390375415919
c = 4686793799228153029935979752698557491405526130735717565192889910432631294797555886472384740255952748527852713105925980690986384345817550367242929172758571
d = 4434206240071905077800829033789797199713643458206586525895301388157719638163994101476076768832337473337639479654350629169805328840025579672685071683035027

F = GF(p)
R.<x> = PolynomialRing(F)

current = x
sum_poly = x

for i in range(9):
    current = a*current^3 + b*current^2 + c*current + d
    sum_poly = sum_poly + current

roots = (sum_poly - y1).roots(multiplicities=False)
for root in roots:
    secret = int(root)
    try:
        flag = secret.to_bytes((secret.bit_length() + 7) // 8, 'big')
        if b'lactf' in flag:
            print(f"Flag: {flag.decode()}")
    except:
        pass
```

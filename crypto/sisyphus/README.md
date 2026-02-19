# Sisyphus - LACTF 2025 Crypto Writeup

**Category:** Crypto
**Points:** 391
**Solves:** 7
**Flag:** `lactf{m4yb3_h3_w4s_h4ppy_aft3r_4all}`

## The Challenge

> One must imagine sisyphus happy
>
> `nc chall.lac.tf 31182`

We're given a Python server that implements something called "garbled circuits" - a cryptographic technique used for secure computation. The theme references Albert Camus' famous essay about Sisyphus, the Greek mythological figure doomed to push a boulder up a hill for eternity.

## What Are Garbled Circuits?

Don't worry, I'll keep this simple. Imagine you want to compute something with someone else, but neither of you wants to reveal your secret input. Garbled circuits let you do this by "encrypting" the computation itself.

Here's the basic idea:
- Each wire in a circuit has two possible values: 0 or 1
- Instead of using actual 0s and 1s, we use random "labels" (think of them as secret codes)
- Each label is a random 16-byte key
- Only someone with the right keys can decrypt the circuit's output

The server implements an AND gate - the simplest logic gate. It takes two inputs and outputs 1 only if BOTH inputs are 1.

## Reading the Server Code

Looking at `server.py`, here's what happens:

1. The server creates a circuit with an AND gate
2. One input (`my_choice`) is fixed to 0 by the server
3. We choose the other input (`your_choice`)
4. The server gives us encrypted "garbled tables" and our wire labels
5. To get the flag, we need to provide `out.one.key` - the secret label for output=1

**The Problem:** Since the server's input is always 0, and `0 AND anything = 0`, we can only ever compute the output=0 case normally. We'd need to somehow figure out the output=1 label without being able to compute it directly.

## The Bug: Python's Mutable Default Arguments

Here's where things get spicy. Check out this line in the `Cipher` class:

```python
def __init__(self, idx, *labels, iv = get_random_bytes(8)):
```

If you've done any Python, you might recognize this classic gotcha. **Default arguments are evaluated ONCE when the function is defined, not each time it's called.**

This means every single `Cipher` object in the entire program uses the EXACT SAME IV (initialization vector). In cryptography, reusing IVs is almost always catastrophic.

Quick test to prove it:

```python
from Crypto.Random import get_random_bytes

class Cipher:
    def __init__(self, iv = get_random_bytes(8)):
        self.iv = iv

c1, c2, c3 = Cipher(), Cipher(), Cipher()
print(c1.iv == c2.iv == c3.iv)  # True! They're all the same!
```

## Understanding the Encryption

The server uses a "free-XOR" optimization for garbled circuits. Here's how wire labels work:

- Each wire has a `zero` label and a `one` label
- There's a secret `delta` value
- `wire.one.key = wire.zero.key XOR delta`

The encryption for each table entry looks like:
```
table_entry = AES(key0, block) XOR AES(key1, block) XOR output_label
```

Where `block = iv || counter` (the IV concatenated with a counter).

## The Math Attack

Since all Ciphers share the same IV, the `block` value is identical across all encryptions. This lets us do some clever XOR algebra.

When we get "lucky" (about 25% of the time), both wire pointer bits are 1. In this case:

- `table[(0,1)]` encrypts `out.zero` using keys `(k0 XOR delta, k1)`
- `table[(1,1)]` encrypts `out.zero` using keys `(k0, k1)`
- The `decrypt_zeros` function gives us `out.one` using keys `(k0 XOR delta, k1 XOR delta)`

Let's call `E(k) = AES(k, block)`. If we XOR the table entries:

```
table[(0,1)] XOR table[(1,1)] = E(k0d) XOR E(k1) XOR E(k0) XOR E(k1)
                              = E(k0d) XOR E(k0)
```

The `E(k1)` terms cancel out!

Now, `out.one = E(k0d) XOR E(k1d)`, so:

```
out.one = (table[(0,1)] XOR table[(1,1)] XOR E(k0)) XOR E(k1d)
```

We know:
- `k0` - given to us as wire 0's label
- `k1d` (which is `k1 XOR delta`) - given to us as wire 1's label
- The table entries
- The IV

So we can compute `out.one.key` directly!

## The Exploit

```python
from Crypto.Cipher import AES
from Crypto.Util.strxor import strxor

def xor(a, b):
    return strxor(a, b)

def aes_block(key, block):
    return AES.new(key, AES.MODE_ECB).encrypt(block)

# When p0=1 and p1=1 (the lucky case):
block = iv + b'\x00' * 8
E_k0 = aes_block(k0, block)
E_k1d = aes_block(k1d, block)

out_one_key = xor(xor(xor(table[(0,1)], table[(1,1)]), E_k0), E_k1d)
```

## Running the Solver

Since we only hit the lucky case ~25% of the time, we just keep reconnecting:

```
[Attempt 1] p0=0, p1=0
[Attempt 2] p0=0, p1=1
...
[Attempt 20] p0=1, p1=1 - LUCKY!
[*] Computed out.one.key = d8767263118e20c49c61c44285ad10b0
[*] Server response: The rock has made it up the mountain: d8767263118e20c49c61c44285ad10b0
lactf{m4yb3_h3_w4s_h4ppy_aft3r_4all}
```

## The Flag

`lactf{m4yb3_h3_w4s_h4ppy_aft3r_4all}`

A beautiful callback to Camus - "maybe he was happy after all." Just like Sisyphus finding meaning in his eternal struggle, we found the flag by exploiting a subtle Python quirk.

## Key Takeaways

1. **Never use mutable default arguments in Python** - This is a classic bug that bites everyone eventually
2. **IV reuse is catastrophic** - In this case, it let us algebraically cancel terms and recover secret values
3. **Free-XOR garbled circuits have specific security requirements** - The delta must stay secret, and IVs must be unique
4. **Sometimes you just need to get lucky** - 25% odds aren't bad when you can retry infinitely!

## Files

- `server.py` - The vulnerable server
- `solve.py` - Full exploit script using pexpect for reliable interaction

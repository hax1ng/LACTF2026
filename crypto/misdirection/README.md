# Misdirection - LA CTF 2025 Writeup

**Category:** Crypto
**Points:** 223
**Solves:** 64
**Flag:** `lactf{d0nt_b3_n0nc00p3r4t1v3_w1th_my_s3rv3r}`

## The Challenge

> To win the game, answer the riddle: what's inconveniently long and full of misdirection?

We're given a web application where you play a snake game. The snake needs to "grow" to length 14 to get the flag. Sounds simple, right? Well, there's a catch - you can only grow the snake 4 times through normal means. Classic crypto CTF trolling.

## Initial Recon

Looking at the source code, we have a Flask web app using something called NTRUSign - a digital signature scheme based on lattice cryptography. Here's the important bits:

```python
# To get the flag, snake must be length 14
if current_count >= 14:
    return jsonify({"msg": f"Flag: {flag}", "count": current_count})

# But we can only grow when count < 4
if current_count < 4 and client_count == current_count:
    # verify signature...
    if verif:
        current_count += 1
```

So we need 14, but we're capped at 4. Math isn't mathing here.

## Finding the Vulnerabilities

After staring at the code for a while, I found TWO vulnerabilities that chain together beautifully.

### Vulnerability 1: Signature Forgery

The NTRUSign implementation has a sneaky bug in how it imports signatures:

```python
def import_signature(sig: str):
    # ... parse coefficients ...
    s = Polynomial(N=len(coeff))  # <-- N is set by US, not the server!
    s.coeff = np.array(coeff)
    return r, s
```

The polynomial size `N` is determined by how many coefficients WE provide in our signature. The server expects 251 coefficients, but what if we only send ONE?

Here's where it gets spicy. The signature verification does:

```python
def Verifying(D, r, s, N_bound, k):
    m = H(D + r.to_bytes(10, 'big'), k.N)  # Hash the message
    b = NTRUNorm(s, s.star_multiply(k.pub) - m, (0, k.q))
    return b < N_bound  # Must be less than 545
```

If we set `s = [0]` (a polynomial with just one zero coefficient):
- `s.star_multiply(pub)` = all zeros (multiplying by zero = zero, duh)
- The norm calculation simplifies to just checking if the hash output has low variance
- Turns out, the hash ALWAYS produces values around 400, well under the 545 threshold

**TL;DR:** We can forge a valid signature for ANY message by just sending `s = [0]` and any random `r` value. The signature looks like:

```
-----BEGIN NTRU SIGNATURE BLOCK-----
0
==12345
-----END NTRU SIGNATURE BLOCK-----
```

That's it. One zero. Cryptography defeated by... zero.

### Vulnerability 2: Race Condition

But wait, we still can't grow past 4 even with forged signatures! The check `current_count < 4` blocks us.

Enter: race conditions. The Flask app runs with `threaded=True` but has NO LOCKING on the `current_count` variable:

```python
if current_count < 4 and client_count == current_count:
    # ... verify signature ...
    if verif:
        current_count += 1  # No lock! Race condition!
```

If we spam hundreds of requests simultaneously while `current_count = 3`:
1. Thread A checks: is 3 < 4? Yes! Continue...
2. Thread B checks: is 3 < 4? Yes! Continue...
3. Thread C checks: is 3 < 4? Yes! Continue...
4. (many more threads pass the check)
5. Thread A increments: count = 4
6. Thread B increments: count = 5
7. Thread C increments: count = 6
8. ...and so on

All those threads passed the check BEFORE any of them incremented. Classic TOCTOU (Time-of-Check to Time-of-Use) bug.

## The Exploit

Here's the attack plan:
1. Grow the snake from 0 to 3 using legitimate signatures
2. Generate hundreds of forged signatures for count=3
3. Fire them ALL at once using multiprocessing
4. Hope enough requests win the race to push count past 14
5. Grab the flag

The key part of the exploit:

```python
def forge_signature(r):
    return f"-----BEGIN NTRU SIGNATURE BLOCK-----\n0\n=={r}\n-----END NTRU SIGNATURE BLOCK-----\n"

# Race 500 requests at once
with Pool(processes=100) as pool:
    results = pool.map(send_request, [(url, 3, i) for i in range(500)])
```

## Running It

```
=== Attempt 5 ===
[*] Current count: 0
[*] Growing to 3...
  Grew to 1
  Grew to 2
  Grew to 3
[*] Racing 500 requests using multiprocessing...
[*] 8 successes, highest count: 29
[*] Flag attempt: {'count': 15, 'msg': 'Flag: lactf{d0nt_b3_n0nc00p3r4t1v3_w1th_my_s3rv3r}'}

[+] SUCCESS!
```

8 threads won the race, pushing the count from 3 to 11+, then we grabbed the flag!

## The Answer to the Riddle

> What's inconveniently long and full of misdirection?

The NTRUSign signature is "inconveniently long" (251 coefficients normally), and the whole challenge was "misdirection" - making us think we needed to break fancy lattice crypto when really it was just:
1. A dumb import bug (trusting user-controlled length)
2. A classic race condition

The flag confirms it: `lactf{d0nt_b3_n0nc00p3r4t1v3_w1th_my_s3rv3r}` ("don't be noncooperative with my server") - a pun on us hammering the server with race condition attacks.

## Lessons Learned

1. **Don't trust user input for array/polynomial sizes** - The signature importer should have validated that the polynomial has exactly N=251 coefficients.

2. **Use locks for shared state in threaded apps** - A simple `threading.Lock()` around `current_count` would have prevented the race.

3. **Sometimes the fancy crypto isn't the vulnerability** - I spent way too long trying to break NTRUSign mathematically before realizing the bugs were way simpler.

## Files

- [solve2.py](./solve2.py) - The working exploit
- [dist.tar.gz](./dist.tar.gz) - Original challenge files

GG!

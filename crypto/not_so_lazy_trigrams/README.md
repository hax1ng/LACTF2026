# Not So Lazy Trigrams - Writeup

**Category:** Crypto
**Points:** 376
**Solves:** 8
**Event:** LA CTF 2025

## TL;DR

The challenge uses a "trigram substitution cipher" that sounds scary but has a fatal flaw: it's actually just THREE separate simple substitution ciphers running in parallel. We crack each one independently using frequency analysis and some clever guessing from the flag format.

**Flag:** `lactf{still_too_lazy_to_write_a_plaintext_so_heres_a_random_wikipedia_article}`

---

## The Challenge

We're given two files:
- `chall.py` - the encryption script
- `ct.txt` - the encrypted ciphertext

The challenge description mentions "Finally got the energy to write a trigram substitution cipher. Surely three shuffles are better than one!"

## Understanding the Cipher

Let's look at how the encryption works:

```python
trigrams = [chr(i)+chr(j)+chr(k) for i in range(97,97+26) for j in range(97,97+26) for k in range(97,97+26)]
shufflei = random.sample(range(97,97+26),26)
shufflej = random.sample(range(97,97+26),26)
shufflek = random.sample(range(97,97+26),26)
sub_trigrams = [chr(i)+chr(j)+chr(k) for i in shufflei for j in shufflej for k in shufflek]
```

At first glance, this looks intimidating - it creates all possible 3-letter combinations (17,576 trigrams!) and shuffles them. But here's the critical insight:

**The substitution is NOT a random permutation of all trigrams.** Instead, it uses three INDEPENDENT alphabet shuffles:
- `shufflei` handles the 1st letter of each trigram
- `shufflej` handles the 2nd letter
- `shufflek` handles the 3rd letter

This means if we split our ciphertext into three streams (position 0, 1, 2 of each trigram), each stream is just a basic monoalphabetic substitution cipher - the kind that's been cracked since ancient times!

## The Attack Strategy

### Step 1: Split the Ciphertext

First, we extract only the letters and split them into three streams:

```python
clean_ct = re.sub(r'[^a-zA-Z]', '', ct).lower()
stream0 = clean_ct[0::3]  # every 3rd letter starting at 0
stream1 = clean_ct[1::3]  # every 3rd letter starting at 1
stream2 = clean_ct[2::3]  # every 3rd letter starting at 2
```

### Step 2: Use Known Plaintext

We know the flag format is `lactf{...}`. Looking at the ciphertext, we find `zjlel{...}` at the end. This gives us our first mappings!

The flag starts at position 1245 in the letter stream, which is `1245 % 3 = 0`, so:
- `l` → `z` (position 0)
- `a` → `j` (position 1)
- `c` → `l` (position 2)
- `t` → `e` (position 0)
- `f` → `l` (position 1)

### Step 3: Find "THE"

In English, "the" is super common. We look for trigrams starting with our known `t` cipher letter (`e` at position 0). The pattern `emo` appears frequently, suggesting:
- `e` → `t` (position 0) ✓ confirmed
- `m` → `h` (position 1)
- `o` → `e` (position 2)

### Step 4: Decode the Flag Words

The encrypted flag is:
```
zjlel{heqmz_dgk_tevr_tk_vnnds_c_imcqaeyde_ug_byndu_e_jjaogy_rqqnisoqe_cwtnamd}
```

Each word between underscores should be an English word. Using our partial mappings and pattern matching:

| Encrypted | Positions | Decrypted |
|-----------|-----------|-----------|
| heqmz | 2,0,1,2,0 | still |
| dgk | 1,2,0 | too |
| tevr | 1,2,0,1 | lazy |
| tk | 2,0 | to |
| vnnds | 1,2,0,1,2 | write |
| c | 0 | a |
| imcqaeyde | 1,2,0,1,2,0,1,2,0 | plaintext |
| ug | 1,2 | so |
| byndu | 0,1,2,0,1 | heres |
| e | 2 | a |
| jjaogy | 0,1,2,0,1,2 | random |
| rqqnisoqe | 0,1,2,0,1,2,0,1,2 | wikipedia |
| cwtnamd | 0,1,2,0,1,2,0 | article |

### Step 5: Hill Climbing for the Rest

With most of the flag mappings known, we use simulated annealing (fancy hill climbing) to figure out the remaining letters by scoring how "English-like" the decrypted text looks using bigram frequencies.

## The Solution

After cracking all three substitution ciphers, the plaintext turns out to be from a Wikipedia article about polarized light. The challenge author literally says in the flag that they were "too lazy to write a plaintext" so they grabbed a random Wikipedia article.

**Flag:** `lactf{still_too_lazy_to_write_a_plaintext_so_heres_a_random_wikipedia_article}`

## Key Takeaways

1. **Fancy-sounding doesn't mean secure.** A "trigram substitution cipher" sounds complex, but the implementation created three weak ciphers instead of one strong one.

2. **Independence is the enemy.** Because each position was encrypted independently, we could attack each stream separately. A true trigram cipher would map each 3-letter combination to a completely random other 3-letter combination.

3. **Known plaintext is powerful.** The flag format `lactf{...}` gave us enough of a foothold to start cracking.

4. **Frequency analysis still works.** Even in 2025, techniques from the 1800s can break weak ciphers.

## Solver Script

The final solution involved:
1. Extracting the three cipher streams
2. Building mappings from known plaintext (flag format + common words)
3. Guessing flag words based on position patterns
4. Hill climbing with bigram scoring to fill in gaps

Full solver available in `solve_v4.py`.

---

*This was a fun challenge that reminded us that cryptographic security comes from mathematical hardness, not complexity of implementation. Three weak locks don't make a strong door!*

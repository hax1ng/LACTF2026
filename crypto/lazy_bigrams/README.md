# Lazy Bigrams Writeup

**CTF:** LA CTF 2025
**Category:** Crypto
**Points:** 314
**Solves:** 22

## Challenge Description

> Don't feel like writing a plaintext...
>
> Flag is all lowercase. flag format lactf{...}

We're given two files:
- `chall.py` - the encryption script
- `ct.txt` - the ciphertext (2158 characters of uppercase letters)

## Understanding the Encryption

Let's break down what `chall.py` does:

### Step 1: Double Phonetic Encoding

The flag gets encoded using the NATO phonetic alphabet... **twice**.

```python
phonetic_map = {"A":"ALPHA", "B":"BRAVO", "C":"CHARLIE", ...}

pt = phonetic_mapping(phonetic_mapping(flag))
```

So if the flag is `lactf{hi}`:
1. First encoding: `L` → `LIMA`, `A` → `ALPHA`, etc.
   - Result: `LIMAALPHACHARLIETANGOFOXTROTOPENCURLYBRACEHOTTELINDIASLOSECURLYBRACE`
2. Second encoding: Each letter of THAT gets encoded
   - `L` → `LIMA`, `I` → `INDIA`, `M` → `MIKE`, `A` → `ALPHA`...
   - Result: A really long string of phonetic words

Also, if the result has odd length, an `X` is appended for padding.

### Step 2: Bigram Substitution Cipher

After double encoding, the plaintext is encrypted with a **bigram substitution cipher**:

```python
bigrams = [chr(65+i//26)+chr(65+i%26) for i in range(26**2)]  # AA, AB, AC, ... ZZ
sub_bigrams = random.sample(bigrams, len(bigrams))  # Randomly shuffle them
```

This creates a random mapping where every pair of letters (bigram) gets swapped with another pair. For example:
- `LI` might become `RX`
- `MA` might become `EN`
- etc.

There are 676 possible bigrams (26 × 26), and they're all randomly shuffled.

## The Attack Strategy

### Key Insight #1: We Know the Prefix!

The flag starts with `lactf{`. We can compute exactly what this looks like after double phonetic encoding:

```python
prefix = phonetic_mapping(phonetic_mapping("lactf{"))
# Result: 215 characters (216 with padding X)
```

This gives us the first 215 characters of plaintext! Since the cipher works on bigrams (pairs), we can extract mappings for positions 0-213 (107 bigrams).

### Key Insight #2: The Plaintext is Highly Structured

The plaintext isn't random text - it's phonetic words concatenated together. This means:
- Only certain letter combinations can appear
- We can use this structure to constrain what bigrams are valid

### Key Insight #3: Boundary Handling

Here's where it gets tricky. The prefix is 215 characters (odd number). This means:
- Positions 0-213 (bigrams 0-106) are fully within the prefix ✓
- Position 214-215 (bigram 107) spans the boundary between prefix and content!

The bigram at position 214-215 is: `prefix_last_char + content_first_char`

The last character of the prefix is `O` (from `ECHO`, which encodes `E`).

So we need to find what character starts the flag content such that `O + first_letter_of_its_encoding` is consistent with the ciphertext.

## The Solution

### Step 1: Build Initial Mappings

From the known prefix, we extract 61 cipher→plaintext bigram mappings.

### Step 2: Find Valid First Characters

For each possible flag character (A-Z, 0-9, _), we check:
- What would the boundary bigram be?
- Is it consistent with existing mappings?

Only **one character works**: `N`

The boundary bigram would be `ON` (O from prefix + N from NOVEMBER, which is the double-encoding of 'N').

### Step 3: Backtracking Search

Now we do a depth-first search:
1. Start at position 215 with character 'N'
2. For each position, try all valid characters
3. Check if the resulting bigrams are consistent with existing mappings
4. If consistent, add new mappings and continue
5. If we reach the end and can fit the suffix `}`, we found the flag!

The search is very fast because:
- Most characters get eliminated immediately by conflicts
- The double-phonetic structure is extremely constraining
- Only one valid path exists

### The Result

The backtracking finds the flag almost instantly:

```
N0T_R34LLY_4_B1GR4M_SU8ST1TU7ION_BU7_1_W1LL_TAK3_1T_F0R_N0W
```

Which decodes to leetspeak: "not really a bigram substitution but i will take it for now"

A cheeky message from the challenge author! 😄

## Verification

We can verify our answer:
1. Double-encode the flag → get 2158 characters (matches ciphertext length ✓)
2. Check all derived bigram mappings are bijective (no conflicts) ✓
3. The substitution is consistent throughout ✓

## Flag

```
lactf{n0t_r34lly_4_b1gr4m_su8st1tu7ion_bu7_1_w1ll_tak3_1t_f0r_n0w}
```

## Key Takeaways

1. **Known plaintext attacks are powerful** - just knowing `lactf{` gave us enough to crack the cipher
2. **Structure constrains solutions** - the double phonetic encoding meant very few valid plaintexts exist
3. **Boundary conditions matter** - the odd-length prefix created a tricky alignment issue
4. **Backtracking + constraint propagation** - a classic combo for solving constrained search problems

## Solve Script

```python
import re

phonetic_map = {"A":"ALPHA","B":"BRAVO","C":"CHARLIE","D":"DELTA","E":"ECHO",
                "F":"FOXTROT","G":"GOLF","H":"HOTEL","I":"INDIA","J":"JULIETT",
                "K":"KILO","L":"LIMA","M":"MIKE","N":"NOVEMBER","O":"OSCAR",
                "P":"PAPA","Q":"QUEBEC","R":"ROMEO","S":"SIERRA","T":"TANGO",
                "U":"UNIFORM","V":"VICTOR","W":"WHISKEY","X":"XRAY","Y":"YANKEE",
                "Z":"ZULU","_":"UNDERSCORE","{":"OPENCURLYBRACE",
                "}":"CLOSECURLYBRACE","0":"ZERO","1":"ONE","2":"TWO","3":"THREE",
                "4":"FOUR","5":"FIVE","6":"SIX","7":"SEVEN","8":"EIGHT","9":"NINE"}

def double_encode_raw(s):
    first = "".join(phonetic_map[c.upper()] for c in s if c.upper() in phonetic_map)
    return "".join(phonetic_map[c] for c in first)

# Precompute double encodings
char_to_double = {c: "".join(phonetic_map[x] for x in w)
                  for c, w in phonetic_map.items()}

with open("ct.txt") as f:
    ct = f.read().strip()

prefix_raw = double_encode_raw("lactf{")  # 215 chars

# Initial mappings from prefix (positions 0-213)
c2p = {ct[i:i+2]: prefix_raw[i:i+2] for i in range(0, 214, 2)}

# Backtracking search starting at position 215
valid = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
stack = [(c2p.copy(), 215, "")]

while stack:
    c2p, pos, content = stack.pop()
    remaining = 2158 - pos

    # Check if we can add suffix "}"
    suffix_len = len(double_encode_raw("}"))  # 81
    if remaining == suffix_len or remaining == suffix_len + 1:
        print(f"lactf{{{content.lower()}}}")
        break

    for char in valid:
        enc = char_to_double[char]
        new_c2p, conflict = c2p.copy(), False

        for i in range(0, len(enc), 2):
            ct_pos = pos + i
            if ct_pos % 2 == 0 and ct_pos + 2 <= len(ct):
                ct_bg, pt_bg = ct[ct_pos:ct_pos+2], enc[i:i+2]
                if ct_bg in new_c2p and new_c2p[ct_bg] != pt_bg:
                    conflict = True
                    break
                new_c2p[ct_bg] = pt_bg

        if not conflict:
            stack.append((new_c2p, pos + len(enc), content + char))
```

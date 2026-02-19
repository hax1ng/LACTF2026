# Error Correction - LA CTF 2025 Writeup

**Category:** Misc
**Challenge:** error correction
**Flag:** `lactf{Th15_15_pr0b481y_n07_wh47_7h3y_m34n7_8y_3rr0r_c0rr3c710n_CVOD5Jp7IOq+XgR}`

## The Challenge

We're given two files:
- `chall.png` - A scrambled image
- `chall.py` - The Python script that created it

Looking at `chall.py`:

```python
import segno
from PIL import Image
import numpy as np
import random

flag = "lactf{REDACTED}"
qr = segno.make(flag, mode='byte', error='L', boost_error=False, version=7)
qr.save("temp.txt", border=0)
# ... splits QR into 25 chunks and shuffles them
random.shuffle(chunks)
# ... reassembles into scrambled image
```

So basically:
1. A QR code was generated containing the flag
2. It was split into a 5x5 grid of chunks (25 pieces total)
3. Those chunks were randomly shuffled
4. We need to unscramble it to read the flag

## Initial Analysis

The QR code is Version 7 (45x45 modules) with Error Correction Level L. When split into a 5x5 grid, each chunk is 9x9 modules.

Opening `chall.png`, we see what looks like QR code gibberish - recognizable patterns but all jumbled up:

![Scrambled QR](chall.png)

## The Naive Approach (Spoiler: It Failed)

My first thought was: "Easy! Just figure out which chunk goes where!"

QR codes have some fixed structural elements:
- **Finder patterns** - Those big squares in three corners
- **Timing patterns** - Alternating black/white lines
- **Alignment patterns** - Smaller squares for positioning

I spent hours identifying these:
- Found the 3 finder pattern chunks (positions 0, 4, 20 in the grid)
- Found the timing pattern chunks
- Found the alignment pattern chunks

This narrowed it down from 25! permutations to "just" 12! = **479 million** permutations for the remaining data chunks.

At ~80 permutations per second, that's... 1,680 hours. About 70 days.

Not great.

## The Rabbit Holes

I tried everything:
- **Edge matching** - Maybe adjacent chunks have matching edges? Nope, they're basically random (~50% match)
- **Simulated annealing** - Randomly swap chunks, keep improvements. Found nothing.
- **Genetic algorithms** - Evolve populations of arrangements. Still nothing.
- **Z3 SAT solver** - Too slow to be useful
- **Brute force with multiprocessing** - Still would take weeks
- **Seed guessing** - Maybe the random seed was predictable? Tested 0-10,000. Nope.

## The Breakthrough

After banging my head against the wall, I re-read the challenge name: **"error correction"**.

QR codes have built-in error correction! Level L can recover from about 7% damage. What if I don't need the *perfect* arrangement - just one that's *close enough*?

### The Key Insight

Instead of trying to perfectly reconstruct the QR, I could:
1. Generate a QR code with a *guessed* flag value
2. Use the Hungarian algorithm to find the best mapping between my generated chunks and the challenge chunks
3. Let QR error correction handle any remaining mismatches

### Hungarian Algorithm?

It's a way to solve assignment problems optimally. Given a matrix of "how well does chunk A fit in position B", it finds the best overall assignment.

Think of it like assigning workers to jobs - you want to maximize total productivity, not just greedily pick the best match for each job.

## The Solution

```python
from scipy.optimize import linear_sum_assignment

# Generate a reference QR with a guessed flag
flag_guess = "lactf{5x5_grid}"  # Just needs similar length
gen_chunks = generate_qr_chunks(flag_guess)

# Build similarity matrix
sim_matrix = np.zeros((25, 25))
for i, gen_chunk in enumerate(gen_chunks):
    for j, challenge_chunk in enumerate(challenge_chunks):
        sim_matrix[i, j] = np.sum(gen_chunk == challenge_chunk)

# Hungarian algorithm finds optimal assignment
row_ind, col_ind = linear_sum_assignment(-sim_matrix)

# Build QR with this mapping
for gen_pos in range(25):
    challenge_chunk_idx = col_ind[gen_pos]
    # Place challenge_chunk_idx at position gen_pos
```

When I ran this and tried to decode the result:

```
FLAG: lactf{Th15_15_pr0b481y_n07_wh47_7h3y_m34n7_8y_3rr0r_c0rr3c710n_CVOD5Jp7IOq+XgR}
```

**IT WORKED!**

## Why It Worked

The flag translates from leetspeak to: *"This is probably not what they meant by error correction"*

The challenge author was being cheeky. The "intended" solution probably involved perfectly reconstructing the QR through careful analysis. But QR error correction is powerful enough that a "close enough" arrangement still decodes correctly.

The structural elements (finders, timing patterns) matched well enough to anchor the QR decoder. The data regions were similar enough that Hungarian algorithm found a reasonable permutation. And the ~7% error tolerance of Level L handled the rest.

## Solved QR

![Solved QR](final_solution.png)

## Lessons Learned

1. **Read the challenge name carefully** - "Error correction" was literally the hint
2. **Don't overthink it** - I spent hours on perfect reconstruction when "good enough" was... good enough
3. **QR error correction is surprisingly robust** - It's designed to work with damaged codes, and that includes our imperfect reconstruction
4. **Hungarian algorithm is underrated** - When you need optimal assignments, it's your friend

## Tools Used

- Python with numpy, PIL, scipy
- `segno` - QR code generation
- `pyzbar` - QR code decoding
- `scipy.optimize.linear_sum_assignment` - Hungarian algorithm

## Final Thoughts

This was a frustrating but rewarding challenge. I went down so many rabbit holes trying to perfectly solve what turned out to be an imperfect problem. The irony of the flag message isn't lost on me - I definitely wasn't thinking about error correction the way the challenge intended!

Sometimes in CTF (and life), you don't need the perfect solution. You just need one that works.

**Flag:** `lactf{Th15_15_pr0b481y_n07_wh47_7h3y_m34n7_8y_3rr0r_c0rr3c710n_CVOD5Jp7IOq+XgR}`

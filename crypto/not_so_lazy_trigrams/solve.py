#!/usr/bin/env python3
"""
Final solver: Use position patterns to identify flag words and crack the cipher.
"""
import re
from collections import Counter
import random, math

with open('ct.txt', 'r') as f:
    ct = f.read()

clean = re.sub(r'[^a-zA-Z]', '', ct).lower()
streams = [clean[i::3] for i in range(3)]

# Start with confirmed known mappings
known = [
    {'e': 't', 'z': 'l'},           # Position 0: e->t, z->l confirmed from 'lactf'
    {'m': 'h', 'j': 'a', 'l': 'f'}, # Position 1: from 'lactf' + 'the'
    {'o': 'e', 'l': 'c'}            # Position 2: from 'lactf' + 'the'
]

# Flag analysis shows patterns:
# Word 'c' at position 0 -> likely 'a', so c(0)->a
# Word 'tk' at positions 2,0 -> if 'to', then t(2)->t, k(0)->o
#   BUT we thought t(2)->a from frequency... let me reconsider

# Actually looking at the words again:
# The flag pattern suggests readable English
# Let me try: 'c' = 'a' -> c(0)->a
# Let me try: 'tk' = 'to' -> t(2)->t, k(0)->o

# But wait - for 'tk' to be 'to':
#   t is at position 2, k is at position 0
#   So we need: mapping2[t] = 't', mapping0[k] = 'o'

# Let me add these guesses
test_known = [
    {'e': 't', 'z': 'l', 'c': 'a', 'k': 'o', 'n': 'i'},  # Added guesses
    {'m': 'h', 'j': 'a', 'l': 'f', 'd': 'r'},  # d(1)->r guess
    {'o': 'e', 'l': 'c', 't': 't', 's': 's'}   # t(2)->t for 'to'
]

# Let me also try to use the common 9-letter pattern
# 'imcqaeyde' at positions 120120120
# This repeats the pattern 120, so positions are: i(1) m(2) c(0) q(1) a(2) e(0) y(1) d(2) e(0)
#   With our mappings: ?(1) ?(2) a(0) ?(1) ?(2) t(0) ?(1) ?(2) t(0)
#   Pattern: ??a??t??t - could be "calculate", "integrate"?

# Actually 'rqqnisoqe' also at positions 012012012
# r(0) q(1) q(2) n(0) i(1) s(2) o(0) q(1) e(2)
#   Pattern: r(0)->?, q(1)->?, q(2)->?, n(0)->?, i(1)->?, s(2)->?, o(0)->?, q(1)->?, e(2)->?

# Let me try a more systematic approach - use word dictionaries
# and try to match patterns

COMMON_WORDS = {
    1: ['a', 'i'],
    2: ['to', 'of', 'in', 'is', 'it', 'be', 'as', 'at', 'so', 'we', 'he', 'by', 'or', 'on', 'do', 'if', 'go', 'no', 'up', 'my', 'an'],
    3: ['the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out', 'has', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'way', 'who', 'any', 'day', 'did', 'get', 'got', 'had', 'him', 'let', 'put', 'say', 'she', 'too', 'use'],
    4: ['that', 'with', 'have', 'this', 'will', 'your', 'from', 'they', 'been', 'call', 'come', 'each', 'find', 'give', 'good', 'just', 'know', 'like', 'long', 'look', 'make', 'more', 'much', 'only', 'over', 'part', 'some', 'take', 'than', 'them', 'then', 'time', 'very', 'want', 'well', 'were', 'what', 'when', 'work', 'year', 'also', 'back', 'even', 'here', 'many', 'most', 'need', 'said', 'such', 'tell'],
    5: ['about', 'after', 'being', 'could', 'every', 'first', 'great', 'never', 'other', 'place', 'right', 'shall', 'still', 'their', 'there', 'these', 'think', 'three', 'under', 'water', 'where', 'which', 'while', 'world', 'would', 'write', 'years', 'again', 'found', 'going', 'house', 'known', 'large', 'later', 'point', 'since', 'small', 'sound', 'state', 'story', 'study', 'thing', 'those', 'today', 'using', 'words', 'young', 'break', 'takes', 'solve'],
    6: ['before', 'become', 'cannot', 'change', 'during', 'family', 'mother', 'people', 'should', 'system', 'though', 'always', 'called', 'having', 'making', 'really', 'simple', 'trying', 'enough', 'lambda', 'python', 'secret', 'cipher', 'decode', 'encode', 'attack', 'crypto'],
    7: ['another', 'because', 'between', 'country', 'example', 'general', 'herself', 'himself', 'however', 'letters', 'nothing', 'problem', 'program', 'through', 'without', 'against', 'already', 'believe', 'certain', 'chapter', 'company', 'develop', 'encrypt', 'decrypt', 'classic'],
    9: ['different', 'important', 'something', 'sometimes', 'therefore', 'beautiful', 'beginning', 'challenge', 'character', 'cigarette', 'committee', 'community', 'condition', 'dangerous', 'determine', 'education', 'establish', 'everyting', 'executive', 'expensive', 'fantastic', 'generally', 'guarantee', 'implement', 'influence', 'introduce', 'knowledge', 'necessary', 'newspaper', 'operation', 'otherwise', 'paragraph', 'plaintxt', 'principal', 'privilege', 'procedure', 'reference', 'represent', 'secretary', 'sensitive', 'situation', 'sometimes', 'structure', 'substance', 'technique', 'therefore', 'yesterday', 'cryptolog']
}

# For each flag word, find possible decryptions
def check_word_compatibility(cipher_word, plain_word, positions, mappings):
    """Check if a plain word is compatible with existing mappings"""
    if len(cipher_word) != len(plain_word):
        return False, None

    new_mappings = [{}, {}, {}]
    for i, (c, p) in enumerate(zip(cipher_word, plain_word)):
        pos = positions[i]
        if c in mappings[pos]:
            if mappings[pos][c] != p:
                return False, None  # Conflict with existing mapping
        else:
            if c in new_mappings[pos] and new_mappings[pos][c] != p:
                return False, None  # Internal conflict
            new_mappings[pos][c] = p

    return True, new_mappings

# Flag word positions
flag_words = [
    ('heqmz', [2,0,1,2,0]),
    ('dgk', [1,2,0]),
    ('tevr', [1,2,0,1]),
    ('tk', [2,0]),
    ('vnnds', [1,2,0,1,2]),
    ('c', [0]),
    ('imcqaeyde', [1,2,0,1,2,0,1,2,0]),
    ('ug', [1,2]),
    ('byndu', [0,1,2,0,1]),
    ('e', [2]),
    ('jjaogy', [0,1,2,0,1,2]),
    ('rqqnisoqe', [0,1,2,0,1,2,0,1,2]),
    ('cwtnamd', [0,1,2,0,1,2,0])
]

print("Checking compatible word assignments...")

# For single-letter words:
# 'c' at pos 0 -> 'a' (c(0)->a)
# 'e' at pos 2 -> we need to find what 'e' maps to at position 2. Since o(2)->e, maybe e(2)->i?

# For 2-letter word 'tk' at positions [2,0]:
# Possible: 'to' -> t(2)->t, k(0)->o

# Let's try 'to' for 'tk':
# t(2)->t, k(0)->o
# And 'a' for 'c': c(0)->a

working_maps = [
    {'e': 't', 'z': 'l', 'c': 'a', 'k': 'o'},
    {'m': 'h', 'j': 'a', 'l': 'f'},
    {'o': 'e', 'l': 'c', 't': 't'}
]

def decode_word(cipher, positions, maps):
    return ''.join(maps[pos].get(c, c.upper()) for c, pos in zip(cipher, positions))

print("\nWith 'tk'='to', 'c'='a' guesses:")
for word, pos in flag_words:
    decoded = decode_word(word, pos, working_maps)
    print(f"  {word:15s} ({len(word)} letters) -> {decoded}")

# Now let's try to identify more words
# 'dgk' at [1,2,0]: DGo (with k->o) -> could be "two" if d(1)->t, g(2)->w
#   But d(1)->t conflicts with... let's check: at pos1 we have m->h, j->a, l->f
#   d(1)->t is new, let's try it

# Add d(1)->t, g(2)->w for 'dgk' = 'two'
working_maps[1]['d'] = 't'
working_maps[2]['g'] = 'w'

print("\nAdding 'dgk'='two':")
for word, pos in flag_words:
    decoded = decode_word(word, pos, working_maps)
    print(f"  {word:15s} -> {decoded}")

# Now 'heqmz' at [2,0,1,2,0]: ?t??l -> could be "still" (s-t-i-l-l)?
# h(2)->s, e(0)->t(confirmed), q(1)->i, m(2)->l, z(0)->l(confirmed)
# BUT m(2)->l and l(2)->c are conflicting? No wait - different cipher letters can map to same plain
# Actually no - this is a substitution cipher, so each plain letter should have exactly one cipher letter
# If m(2)->l and l(2)->c, that's fine - they're different cipher letters

# Let's try h(2)->s, q(1)->i for 'still'
working_maps[2]['h'] = 's'
working_maps[1]['q'] = 'i'
working_maps[2]['m'] = 'l'  # This might conflict, let me check

print("\nAdding 'heqmz'='still':")
for word, pos in flag_words:
    decoded = decode_word(word, pos, working_maps)
    print(f"  {word:15s} -> {decoded}")

# Now let's see what we get for the full text
def apply_all(text, maps):
    return ''.join(maps[i % 3].get(c, c.upper()) for i, c in enumerate(text))

# Let's run a quick SA with these improved starting mappings
print("\n" + "="*60)
print("Running hill-climbing with improved starting mappings...")

# Initialize with frequency + known
FREQ = 'etaoinshrdlcumwfgypbvkjxqz'

def init(stream, kn):
    f = [c for c,_ in Counter(stream).most_common()]
    m = dict(kn); used = set(m.values())
    for c in f:
        if c not in m:
            for p in FREQ:
                if p not in used:
                    m[c] = p
                    used.add(p)
                    break
    for c in 'abcdefghijklmnopqrstuvwxyz':
        if c not in m:
            for p in 'abcdefghijklmnopqrstuvwxyz':
                if p not in used:
                    m[c] = p
                    used.add(p)
                    break
    return m

# Common bigrams for scoring
BG = {'th':3.5,'he':3.0,'in':2.4,'er':2.0,'an':2.0,'on':1.8,'en':1.5,'at':1.5,'re':1.9,'nd':1.4,
      'ti':1.3,'es':1.3,'or':1.3,'te':1.2,'of':1.2,'ed':1.2,'is':1.1,'it':1.1,'al':1.1,'ar':1.1,
      'st':1.0,'to':1.0,'nt':1.0,'ng':0.9,'se':0.9,'ha':0.9,'as':0.9,'ou':0.9,'io':0.8,'le':0.8}

def score(t):
    s = 0
    for i in range(len(t)-1):
        if t[i:i+2] in BG:
            s += BG[t[i:i+2]]
    # Bonus for common words
    for w in ['the', 'and', 'of', 'to', 'in', 'is', 'that', 'for', 'it', 'with']:
        s += t.count(w) * 5
    return s

def sa(maps, iters=40000):
    ms = [dict(m) for m in maps]
    cs = score(apply_all(clean, ms))
    bms = [dict(m) for m in ms]
    bs = cs
    T = 10.0

    for _ in range(iters):
        idx = random.randint(0, 2)
        nm = [dict(m) for m in ms]
        sw = [k for k in nm[idx] if k not in working_maps[idx]]  # Don't swap our known mappings
        if len(sw) >= 2:
            a, b = random.sample(sw, 2)
            nm[idx][a], nm[idx][b] = nm[idx][b], nm[idx][a]
            ns = score(apply_all(clean, nm))
            if ns > cs or random.random() < math.exp((ns - cs) / T):
                ms = nm
                cs = ns
            if ns > bs:
                bms = [dict(m) for m in nm]
                bs = ns
        T *= 0.9999

    return bms, bs

# Initialize with working_maps + frequency-based guesses
start_maps = [init(streams[i], working_maps[i]) for i in range(3)]

best = None
best_score = -999

for run in range(5):
    m, s = sa(start_maps, 40000)
    t = apply_all(clean, m)
    print(f"Run {run+1}: 'the'={t.count('the'):2d}, 'and'={t.count('and'):2d}, score={s:.1f}")
    if s > best_score:
        best_score = s
        best = m

final = apply_all(clean, best)
print(f"\nBest result:\n{final[:500]}")

# Extract flag
flag_ct = "zjlel{heqmz_dgk_tevr_tk_vnnds_c_imcqaeyde_ug_byndu_e_jjaogy_rqqnisoqe_cwtnamd}"
fs = len(re.sub(r'[^a-zA-Z]', '', ct[:ct.find(flag_ct)]))
fl = re.sub(r'[^a-zA-Z]', '', flag_ct).lower()
fp = final[fs:fs+len(fl)]

rf = ""
i = 0
for c in flag_ct:
    if c.isalpha():
        rf += fp[i]
        i += 1
    else:
        rf += c

print(f"\n{'='*60}")
print(f"FLAG: {rf}")

import re
from collections import defaultdict

phonetic_map = {"A":"ALPHA","B":"BRAVO","C":"CHARLIE","D":"DELTA","E":"ECHO","F":"FOXTROT","G":"GOLF","H":"HOTEL","I":"INDIA","J":"JULIETT","K":"KILO","L":"LIMA","M":"MIKE","N":"NOVEMBER","O":"OSCAR","P":"PAPA","Q":"QUEBEC","R":"ROMEO","S":"SIERRA","T":"TANGO","U":"UNIFORM","V":"VICTOR","W":"WHISKEY","X":"XRAY","Y":"YANKEE","Z":"ZULU","_":"UNDERSCORE","{":"OPENCURLYBRACE","}":"CLOSECURLYBRACE","0":"ZERO","1":"ONE","2":"TWO","3":"THREE","4":"FOUR","5":"FIVE","6":"SIX","7":"SEVEN","8":"EIGHT","9":"NINE"}

reverse_phonetic = {v: k for k, v in phonetic_map.items()}
phonetic_words = list(phonetic_map.values())

def phonetic_mapping(ptext):
    cleanptext = re.sub(r'[^a-zA-Z0-9_{}]', '', ptext).upper()
    mapped = "".join([phonetic_map[c] for c in cleanptext])
    if (len(mapped) % 2 == 1):
        mapped += "X"
    return mapped

def double_encode_raw(s):
    """Double encode without padding - returns raw string."""
    first = "".join(phonetic_map[c.upper()] for c in s if c.upper() in phonetic_map)
    second = "".join(phonetic_map[c] for c in first)
    return second

# Read ciphertext
with open("ct.txt", "r") as f:
    ct = f.read().strip()

print(f"Ciphertext length: {len(ct)}")

# Compute raw double encoding of prefix (without padding)
prefix_raw = double_encode_raw("lactf{")
print(f"Prefix raw length: {len(prefix_raw)} (without padding)")
print(f"Prefix raw ends with: ...{prefix_raw[-10:]}")

# The prefix is 215 chars (odd). The padding X (if any) is added at the end of the WHOLE plaintext.
# So we can use the first 214 chars of our prefix for mapping (107 bigrams),
# and position 214-215 might be either "O" + first char of content encoding OR "OX" + content encoding

# Actually, let's think about this differently.
# The raw double encoding of "lactf{" is 215 chars.
# At position 214, we have 'O' (last char of ECHO, which is the encoding of E).
# The content starts at position 215.

# Build initial mapping from prefix - use first 214 chars only (even number)
cipher_to_plain = {}
for i in range(0, 214, 2):  # Positions 0-213
    ct_bg = ct[i:i+2]
    pt_bg = prefix_raw[i:i+2]
    cipher_to_plain[ct_bg] = pt_bg

print(f"Initial mappings (from first 214 chars): {len(cipher_to_plain)}")

# For each character in phonetic_map, compute its double encoding
char_to_double = {}
for char, word in phonetic_map.items():
    double = "".join(phonetic_map[c] for c in word)
    char_to_double[char] = double

# Position 214 is the last char 'O' of prefix. Position 215 onwards is content.
# The bigram at 214-215 is prefix_last_char + first_char_of_content_encoding

# Actually wait - let me reconsider the alignment.
# The prefix raw is 215 chars.
# In the ciphertext, bigrams are at positions 0,2,4,...
# Position 214 is part of a bigram (214-215).
# This bigram spans the prefix/content boundary!

# The prefix ends at position 214 (char 'O'), and content starts at position 215.
# So the bigram 214-215 is "O" + first char of content encoding.

# Let me check what's at position 214 in ciphertext:
print(f"\nCT at positions around the boundary:")
for i in range(210, 220, 2):
    print(f"  {i}: {ct[i:i+2]}")

# The prefix is 215 chars, so:
# - Positions 0-213 (107 bigrams) are fully within prefix
# - Position 214-215 (1 bigram) spans prefix end + content start

# Let me handle this boundary specially
prefix_last_char = prefix_raw[-1]  # 'O' from ECHO
print(f"\nPrefix last char at position 214: {prefix_last_char}")

# Now, for each valid content first character, what would the boundary bigram be?
print("\nPossible boundary bigrams (position 214-215):")
valid_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
boundary_options = {}
for char in valid_chars:
    content_double = char_to_double[char]
    boundary_bigram = prefix_last_char + content_double[0]  # O + first char of content encoding
    boundary_options[char] = boundary_bigram

ct_boundary_bg = ct[214:216]
print(f"CT boundary bigram: {ct_boundary_bg}")

# Check which characters are consistent with the boundary
print("\nCharacters consistent with boundary bigram:")
for char, boundary in boundary_options.items():
    # We need to find cipher bigrams that could map to this boundary
    if ct_boundary_bg not in cipher_to_plain:
        # This is a new mapping, record as possibility
        print(f"  {char}: boundary={boundary}")
    else:
        if cipher_to_plain[ct_boundary_bg] == boundary:
            print(f"  {char}: boundary={boundary} (matches existing mapping)")
        else:
            pass  # Conflict

# Now let's try the backtracking approach with the corrected boundary handling
def try_add_char(c2p, pt_pos, char, is_first=False):
    """
    Try to add a character at the given plaintext position.
    If is_first, we're adding the first content character and need to handle the boundary.
    Returns (new_c2p, conflicts) where conflicts is True if there's an inconsistency.
    """
    double_enc = char_to_double[char]
    new_c2p = c2p.copy()

    if is_first:
        # Handle boundary bigram specially
        boundary_bg = prefix_last_char + double_enc[0]
        ct_bg = ct[214:216]

        if ct_bg in new_c2p:
            if new_c2p[ct_bg] != boundary_bg:
                return None, True
        else:
            new_c2p[ct_bg] = boundary_bg

        # Now handle the rest of the first character's encoding (starting from position 215)
        start_offset = 1  # Skip first char which was handled above
    else:
        start_offset = 0

    for i in range(start_offset, len(double_enc), 2 if not is_first else 1):
        if is_first:
            # For first char, we're at odd positions starting from 215
            if i == 0:
                continue  # Already handled
            actual_pos = 215 + i
            if i % 2 == 1:
                # This is the second char of a bigram
                continue
            # Get the bigram starting at 215 + (i-1)
            actual_pos = 215 + i - 1
            pt_bg = double_enc[i-1:i+1]
        else:
            actual_pos = pt_pos + i
            pt_bg = double_enc[i:i+2]

        if actual_pos + 2 > len(ct):
            return None, True

        ct_bg = ct[actual_pos:actual_pos+2]

        if ct_bg in new_c2p:
            if new_c2p[ct_bg] != pt_bg:
                return None, True
        else:
            new_c2p[ct_bg] = pt_bg

    return new_c2p, False

# Actually, let me simplify this. The key insight is:
# - Prefix raw is 215 chars (odd)
# - Content encoding starts at position 215
# - So the content encoding is at odd positions: 215, 216, 217, ...
# - But bigrams in the ciphertext are at even positions: 0-1, 2-3, 4-5, ...
# - So content position 215 is the second half of bigram 214-215

# Let me re-examine the structure:
print("\n" + "="*60)
print("Re-examining alignment...")
print("="*60)

# The raw double encoding of "lactf{" is 215 chars at positions 0-214.
# The raw double encoding of content starts at position 215.
# Bigrams in plaintext: (0,1), (2,3), (4,5), ..., (214,215), (216,217), ...
# So bigram 107 (positions 214-215) contains:
#   - prefix char at 214 (O from ECHO)
#   - content char at 215 (first char of content encoding)

# This means the bigram at 214-215 is NOT fully within prefix.
# For backtracking, I need to track the "odd" position after prefix.

# Actually, let's just do this properly. Let me compute for each possible first char:
print("\nFor each first character, checking consistency with CT at position 214:")
for char in valid_chars:
    content_double = char_to_double[char]

    # At position 214-215, the PT bigram is O + content_double[0]
    expected_214 = prefix_last_char + content_double[0]
    ct_bg_214 = ct[214:216]

    # Check if consistent
    if ct_bg_214 in cipher_to_plain:
        if cipher_to_plain[ct_bg_214] == expected_214:
            print(f"  {char}: Expected {expected_214} at 214, CT={ct_bg_214} -> matches existing mapping!")
        else:
            continue  # Conflict
    else:
        # Check subsequent positions
        conflicts = []

        # Bigram at 216-217 is content_double[1:3]
        for i in range(1, len(content_double)-1, 2):
            pos = 215 + i - 1 + 1  # Position in CT = 216, 218, 220, ...
            if pos >= len(ct):
                break
            ct_bg = ct[pos:pos+2]
            pt_bg = content_double[i:i+2]

            if ct_bg in cipher_to_plain:
                if cipher_to_plain[ct_bg] != pt_bg:
                    conflicts.append((pos, ct_bg, cipher_to_plain[ct_bg], pt_bg))

        if not conflicts:
            print(f"  {char}: Expected {expected_214} at 214, CT={ct_bg_214} -> new mapping, no conflicts!")
        else:
            continue  # print(f"  {char}: Conflicts at {conflicts[:2]}")

# Let me try a different approach - start fresh with proper alignment handling
print("\n" + "="*60)
print("Backtracking with proper alignment...")
print("="*60)

def solve():
    """Solve with correct alignment handling."""

    # Initialize with prefix mappings (positions 0-213 only)
    c2p = {}
    for i in range(0, 214, 2):
        c2p[ct[i:i+2]] = prefix_raw[i:i+2]

    # Content starts at position 215, but we have odd alignment
    # The structure is: prefix_raw[214] + content_double + suffix_double + maybe_padding

    # Suffix raw (double encoding of "}" without padding)
    suffix_raw = double_encode_raw("}")

    # The full structure:
    # [prefix 0-214] [content 215-X] [suffix X+1 - Y] [maybe padding]
    # Total length must be 2158

    # Content length = 2158 - 215 - len(suffix_raw) - (0 or 1 for padding)
    # Since suffix_raw is 81 chars, and prefix is 215:
    # Total raw = 215 + content_len + 81 = 296 + content_len
    # With padding if odd: 297 + content_len (if content_len odd) or 296 + content_len (if even)

    # For total 2158:
    # - If content_len even: 296 + content_len = 2158 -> content_len = 1862
    # - If content_len odd: 296 + content_len + 1 = 2158 -> content_len = 1861

    print(f"Suffix raw length: {len(suffix_raw)}")
    print(f"Possible content lengths: 1861 (odd, with padding) or 1862 (even, no padding)")

    # Backtracking search
    # State: (cipher_to_plain_dict, current_position, flag_content, running_double_len)

    stack = [(c2p.copy(), 215, "", 0)]

    visited = set()
    best_len = 0

    iterations = 0
    while stack and iterations < 5000000:
        iterations += 1
        state = stack.pop()
        c2p, pos, content, double_len = state

        state_key = (tuple(sorted(c2p.items())), pos, content)
        if state_key in visited:
            continue
        visited.add(state_key)

        if iterations % 50000 == 0:
            print(f"  Iter {iterations}: pos={pos}, content={content[:30]}..., best={best_len}")

        # Check if we can add the suffix
        remaining = 2158 - pos

        # Try to add suffix
        if remaining == len(suffix_raw) or remaining == len(suffix_raw) + 1:
            # Check suffix consistency
            new_c2p = c2p.copy()
            conflict = False

            for i in range(0, len(suffix_raw), 2):
                # Position in CT is pos + i, but we need to handle odd alignment
                ct_pos = pos + i
                if ct_pos % 2 == 1:
                    # Odd position, need to look at bigram starting at ct_pos - 1
                    ct_bg = ct[ct_pos-1:ct_pos+1]
                    # We need the char at ct_pos-1 from previous and ct_pos from suffix
                    # This is complex - skip for now
                    continue

                if ct_pos + 2 > len(ct):
                    break

                ct_bg = ct[ct_pos:ct_pos+2]
                pt_bg = suffix_raw[i:i+2]

                if ct_bg in new_c2p:
                    if new_c2p[ct_bg] != pt_bg:
                        conflict = True
                        break
                else:
                    new_c2p[ct_bg] = pt_bg

            if not conflict:
                flag = "lactf{" + content.lower() + "}"
                print(f"\n*** FOUND: {flag} ***")
                return flag

        if remaining < len(suffix_raw):
            continue

        # Try each valid character
        for char in valid_chars:
            char_double = char_to_double[char]
            new_double_len = double_len + len(char_double)

            # Check if this would exceed the limit
            if new_double_len > 1862:
                continue

            new_c2p = c2p.copy()
            conflict = False

            # Add the character's encoding
            for i in range(len(char_double)):
                ct_pos = pos + i

                if ct_pos >= len(ct):
                    conflict = True
                    break

                # Handle bigram alignment
                if ct_pos % 2 == 0:
                    # Even position - this is the start of a bigram
                    if i + 1 < len(char_double):
                        ct_bg = ct[ct_pos:ct_pos+2]
                        pt_bg = char_double[i:i+2]

                        if ct_bg in new_c2p:
                            if new_c2p[ct_bg] != pt_bg:
                                conflict = True
                                break
                        else:
                            new_c2p[ct_bg] = pt_bg
                        i += 1  # Skip next char since we handled it

            if not conflict:
                new_content = content + char
                new_pos = pos + len(char_double)

                if len(new_content) > best_len:
                    best_len = len(new_content)
                    print(f"  New best: len={best_len}, content={new_content}")

                stack.append((new_c2p, new_pos, new_content, new_double_len))

    print(f"Searched {iterations} states, best content length: {best_len}")
    return None

solution = solve()
if solution:
    print(f"\nFLAG: {solution}")

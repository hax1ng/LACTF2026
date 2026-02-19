# Not Just a Hobby - LA CTF 2025 Writeup

**Category:** Misc
**Points:** 241
**Solves:** 54
**Author:** ryan

## The Challenge

We're given a single file called `v.v` - a roughly 5000 line file with a `.v` extension. That's it. No description, no hints, just "It's not just a hobby!!!"

## What Even Is This File?

Opening `v.v`, we see something like this:

```verilog
module v (
    input [6:0] x,
    input [6:0] y,
    output reg [3:0] vga_r,
    output reg [3:0] vga_g,
    output reg [3:0] vga_b
);

    always @(*) begin
        if ((x == 7'd588 && y == 43) || (x == 482 && y == 7'd513) || (x == 7'd279 && y == 617) ||
        (x == 210 && y == 424) || (x == 7'd161 && y == 7'd596) || ...
```

This is **Verilog** - a hardware description language used for programming FPGAs and designing digital circuits. The file defines a VGA display module that takes x,y coordinates and outputs RGB color values.

The code is basically saying: "If the pixel is at any of these specific coordinates, make it black."

There are about **15,000 coordinate pairs** listed. This is clearly encoding an image!

## The Twist: What's With the `7'd` Prefix?

Looking at the coordinates, some have a `7'd` prefix and some don't:

```verilog
(x == 7'd588 && y == 43)      // x has prefix, y doesn't
(x == 482 && y == 7'd513)     // x doesn't, y has prefix
(x == 7'd279 && y == 7'd617)  // both have prefix
(x == 210 && y == 424)        // neither has prefix
```

In Verilog, `7'd588` means "588 as a 7-bit decimal value." But here's the thing - a 7-bit value can only hold numbers from 0 to 127! So `7'd588` would overflow.

Looking at the input declaration: `input [6:0] x` - that's a 7-bit input. The coordinates go up to 640, but the actual signal can only hold values 0-127.

**The key insight:** We need to apply modulo 128 to get the actual pixel positions.

But which coordinates do we use? After some experimentation, it turns out only the coordinates where **BOTH x and y have the `7'd` prefix** are the real pixels!

## The Solution

```python
import re
from PIL import Image

with open("v.v", "r") as f:
    content = f.read()

# Extract coordinates where BOTH have 7'd prefix
pattern = r"\(x == (7'd)?(\d+) && y == (7'd)?(\d+)\)"
matches = re.findall(pattern, content)

coords = []
for x_prefix, x_val, y_prefix, y_val in matches:
    if x_prefix and y_prefix:  # Both must have 7'd prefix
        x = int(x_val) % 128
        y = int(y_val) % 128
        coords.append((x, y))

# Create image
img = Image.new('RGB', (128, 128), color='white')
pixels = img.load()
for x, y in coords:
    pixels[x, y] = (0, 0, 0)

img.save("output.png")
```

## The Result

Running this gives us... a meme!

It's the classic **"Graphic Design Is My Passion"** meme - complete with:
- The iconic text
- A stick figure holding a flag that says "lactf"
- A heart
- "PASSION!!!" at the bottom

The flag is written in the image using leetspeak:

**`lactf{graph1c_d3sign_is_My_PA55i0N!!1!}`**

## Why "Not Just a Hobby"?

The challenge title is a play on words. The author (ryan) is saying that Verilog/FPGA work isn't just a hobby for them - it's their **PASSION**!

The meme perfectly captures this with its deliberately bad graphic design aesthetic, which is fitting since the whole challenge is about drawing pictures using hardware description language.

## Key Takeaways

1. `.v` files are Verilog - a hardware description language
2. The `7'd` prefix means "7-bit decimal" which overflows for large values
3. The presence/absence of the prefix was used to encode which pixels matter
4. Always think about what constraints hardware puts on values (7-bit = 0-127)

## Flag

```
lactf{graph1c_d3sign_is_My_PA55i0N!!1!}
```

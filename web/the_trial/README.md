# The Trial - LACTF 2025 Writeup

**Category:** Web
**Points:** 197
**Solves:** 82
**Author:** aplet123

## The Challenge

> I think the main takeaway from Kafka is that bureaucracy is bad? Or maybe it's that we live in a society.

We're given a link to `the-trial.chall.lac.tf` and told to find a flag.

## First Look

Opening the website, we're greeted with a pretty simple page:

- A title: "The Trial"
- A prompt: "Want the flag? Just fill in the sentence and we'll send it right over."
- The sentence: **"I want the ___."**
- A slider that you can drag around
- A "Submit" button and an "I'm Feeling Lucky" button (spoiler: that one rickrolls you)

Oh, and the buttons are bouncing around the screen like a DVD screensaver. Fun.

## What's Going On?

As you drag the slider, the blank gets filled in with random-looking 4-letter combinations like "kjzh", "ljzh", "zjzh", etc. The idea seems to be: find the right slider position that spells out the word you want.

Looking at the page source, there's some JavaScript doing the heavy lifting:

```javascript
const cm = "kjzhcyprdolnbgusfiawtqmxev";

function update() {
  let s = "";
  let n = val.value;  // slider value
  for (let i = 0; i < 4; i++) {
    s += cm[n % cm.length];
    n = Math.floor(n / cm.length);
  }
  disp.textContent = s;
}
```

This is basically converting the slider number into a 4-letter word using a scrambled alphabet. It's like counting in base-26, but instead of using A-Z, they're using their own custom letter order: `kjzhcyprdolnbgusfiawtqmxev`.

## The "Intended" Way (That We're Not Doing)

If you wanted to be fancy, you could figure out what slider value produces the word "flag":

- 'f' is at position 16 in the cipher
- 'l' is at position 10
- 'a' is at position 18
- 'g' is at position 13

Do some math: `16 + (10 × 26) + (18 × 26²) + (13 × 26³) = 240,932`

So slider position 240,932 would give us "flag". But good luck getting the slider there - it probably doesn't go that high, and even if it did, you'd be dragging forever.

## The Easy Way

Here's the thing about web challenges: just because there's a fancy UI doesn't mean you have to use it.

When you click Submit, the page sends a POST request to `/getflag` with whatever word is displayed. The server doesn't care HOW you got that word - it just checks if it's correct.

So... why not just ask for "flag" directly?

```bash
curl -X POST "https://the-trial.chall.lac.tf/getflag" \
     -d "word=flag" \
     -H "Content-Type: application/x-www-form-urlencoded"
```

And boom:

```
Ah, you want the flag? Well here you go! lactf{gregor_samsa_awoke_from_wait_thats_the_wrong_book}
```

## The Flag

```
lactf{gregor_samsa_awoke_from_wait_thats_the_wrong_book}
```

## The Joke

The challenge is named "The Trial" after Franz Kafka's famous novel about a guy trapped in an absurd, incomprehensible legal system. But the flag mentions "Gregor Samsa" - who's actually from Kafka's OTHER famous book, "The Metamorphosis" (you know, the one where a guy wakes up as a giant bug).

Hence: "wait that's the wrong book"

## Takeaway

Sometimes the solution is simpler than it looks. The bouncing buttons and cipher slider were just distractions. The actual vulnerability? The server blindly trusts whatever word you send it, so you can skip the whole slider mechanism entirely.

Classic web challenge lesson: **always check what's actually being sent to the server, and try sending your own requests directly.**

# ad-note Solution

## TL;DR

XS-Leak via iframe name injection. Inject `name` attribute on ad iframes only, then count them using `window.open()` targeting to detect whether a note matches a search prefix.

## Vulnerability Analysis

### The Bug (ads.js:34-40)

```javascript
setReferrerPolicy(iframe) {
    const params = new URLSearchParams(window.location.search);
    const policy = params.get('referrerPolicy');
    const propName = Array.from(params.keys())[0];  // BUG: First sorted param key!
    const trustedValue = trustedPolicy.createHTML(policy);
    iframe.setAttribute(propName, trustedValue);  // Arbitrary attribute!
    return iframe;
}
```

URL params are sorted alphabetically. The **first param key** becomes the attribute name, and the **`referrerPolicy` value** becomes the attribute value.

**Example:**
```
?name=x&referrerPolicy=leak_frame
```
After sorting: `name`, `referrerPolicy`
- `propName = "name"`
- `trustedValue = "leak_frame"`
- Result: `iframe.setAttribute("name", "leak_frame")`

All **ad iframes** get `name="leak_frame"`. Note iframes don't go through `setReferrerPolicy`, so they don't get the name.

### The Oracle

The number of ad iframes differs based on matching notes:
- **0 matching notes**: 6-12 ad iframes
- **1 matching note**: 5-11 ad iframes (fewer ads when notes exist)

The search uses `startsWith()`, so we can leak the nonce character by character.

## Attack Flow

1. **Inject name attribute** on ad iframes via URL params
2. **Count ad iframes** using `window.open(url, name)`:
   - Navigate each named frame to attacker server
   - Server changes `window.name` and sends `postMessage`
   - Count messages received = count of ad iframes
3. **Binary/linear search** through hex characters to find the nonce
4. **Submit to /guess** to get the flag

### Key Insight

When you call `window.open(url, 'framename')`:
- If a frame with that name exists, it navigates that frame
- After navigation, our page can change `window.name` to something else
- Next `window.open()` targets a different frame
- Repeat until no more frames with original name exist

## Exploit Components

### 1. Main Exploit Page
- Opens notes page in iframe with name injection
- Iterates through possible nonce prefixes
- Uses `window.open()` to count ad iframes for each prefix
- Finds prefix with lowest ad count = correct prefix

### 2. Counter Page (served by attacker)
- Loaded in navigated ad iframes
- Changes `window.name` to prevent re-targeting
- Sends `postMessage` to parent for counting

## Usage

```bash
# Run exploit server
python3 solve.py

# Expose publicly (e.g., ngrok)
ngrok http 8080

# Submit to admin bot
# URL: https://YOUR_NGROK_URL/exploit
# Submit at: https://admin-bot.lac.tf/ad-note
```

## Why This Works

1. **Sandbox doesn't block this**: `sandbox="allow-scripts"` allows scripts in navigated iframes
2. **CSP doesn't block this**: Navigation to external URLs isn't restricted by the page CSP
3. **postMessage works cross-origin**: Designed for this exact use case
4. **Deterministic counting**: Each `window.open` targets one frame, and we change its name after

## Mitigation

The vulnerability could be fixed by:
1. Using the correct param key (`referrerPolicy`) as the attribute name
2. Not using URL params for security-sensitive attributes
3. Validating attribute names before `setAttribute()`

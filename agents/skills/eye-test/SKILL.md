---
name: eye-test
description: Show Kyle a design decision as an eye test — the alternatives rendered from the running app and placed side by side in one labeled collage, or a storyboard when the flow matters — instead of asking in prose. Use for any open UI or design choice (layout, copy, colour, spacing, print sheets), when Kyle says "eye test", "collage", "show me the options", "side by side", or "storyboard", and when reviewing a screen's design.
---

# Eye test

Kyle decides design questions by looking, not by reading options. Any open design choice, however small (a shade, an asterisk, hint copy), gets an eye test.

## 1. Render the options

- Render each option from the running app (dogfooding skill). A quick variant can be injected in the browser (styles or markup through `agent-browser eval`) rather than built.
- Same viewport, same data, and the same scale for every option, so the only difference is the choice.
- When the choice is about a flow, make a storyboard instead: the steps in order, one panel each.

## 2. Crop to what's being decided

Crop each panel to the element under discussion plus enough context to judge it. Take the rect from the page rather than guessing:

```js
const r = document.querySelector("<selector>").getBoundingClientRect();
[r.x, r.y + scrollY, r.width, r.height].map(v => Math.round(v * devicePixelRatio))
```

## 3. Build the collage

Label every panel with the option name and any metric that matters (page count, width). With ImageMagick:

```bash
F=/System/Library/Fonts/Helvetica.ttc   # ImageMagick has no default font
magick \
  \( a.png -crop WxH+X+Y +repage -gravity north -splice 0x60 -font $F -pointsize 32 -annotate +0+12 "A: inline" \) \
  \( b.png -crop WxH+X+Y +repage -gravity north -splice 0x60 -font $F -pointsize 32 -annotate +0+12 "B: below" \) \
  +append -resize '2000x>' .context/screenshots/<branch>/eye-test-<topic>.png
```

Wrap each panel in `\( … \)`, or `-annotate` writes every label on every image. Keep the result at most 2000px wide (`-resize '2000x>'`): wider images are scaled down when you view them, and small text becomes unreadable. Use `-append` for a vertical stack, and split a large set across several images rather than shrinking it.

## 4. Present it

Show the image inline, say which option you'd pick and why in a line, and ask. When Kyle calls one "for now", record it where the project collects provisional calls for a later design review.

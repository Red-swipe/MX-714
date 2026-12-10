# RESEARCH: casio-fx-991es-emulator-main

Date: 11 December 2026. Method: static reading only (text files, screenshot, bitmap, program headers, readable strings). Nothing was executed, installed, unpacked or decompiled. Not legal advice.

## Verdict

**This is not an open source project. It contains no source code.** It is a Casio commercial emulator installer, reuploaded with an activation key. Reuse nothing from it. Delete the zip and the extracted folder, and keep it out of your MX 714 repo and away from your coding agents.

## 1. Which model it copies

**fx 991ES PLUS C**, emulator version 4.00. It is **not** the fx 991EX.

Evidence: the `.exe`, `.ini` and `.bmp` file names, the window title in the screenshot, and the version info inside the `.exe` ("CASIO fx-991ES PLUS C Emulator Ver. 4"). The `.ini` lists locales `en-ca, fr-ca`, so it looks like the Canadian variant.

This matters for your LCD. ES PLUS and EX ClassWiz are different generations. From general knowledge (not from these files), ES PLUS has a 96 × 31 dot matrix and EX has 192 × 63. **Do not use this as your LCD reference.**

## 2. License and what you can reuse

The repo has **no license file** that I found. `README.md` and `doc/instructions.txt` grant no rights.

The `.exe` carries Casio's own license text:

| Clause | Effect |
|---|---|
| Article 1 | Single computer or single school campus use only |
| 2.1 | No reverse engineering, decompiling or disassembly |
| 2.2 | No copying, modifying or adapting |
| 2.3 | No distribution or sublicensing |
| 2.4 | No removing Casio marks |
| 7 | Casio and its licensor own all rights |
| 13 | Japanese law governs |

**What you can legally reuse in a product you sell: nothing from this upload.** Code, fonts, images, DLLs and any ROM data are all off limits. The uploader cannot give you rights he does not have, and a public GitHub page does not make something free.

The upload appears to be an unauthorised redistribution (inferred from 2.3 plus the published key; I cannot see any permission from Casio).

## 3. Stack and structure

```
casio-fx-991es-emulator-main/
  README.md                       short install notes, publishes an activation key
  doc/instructions.txt            near duplicate of the README
  fx-991ES PLUS C ... .exe        14 MB, the installer
  fx-991ES PLUS C ... .ini        installer config (product code, version, locale)
  fx-991ES PLUS C ... .bmp        171 × 24 model name label
  {7BAFBA03-...}.png              screenshot of the running emulator
```

* The `.exe` is a 32 bit InstallShield 2010 launcher wrapping an MSI package. It is not the calculator itself.
* The installer's strings name these payload files: `SimU8.dll`, `SimU8engine.dll`, `fxESPLUS_P.dll`, `fxESPLUS_P16.dll`, `es03.ttf`, `es04.ttf`, `CheckInstallKey.dll`, a user guide PDF and license files in many languages.
* The `.exe` has no code signature, so I cannot confirm it is untampered. **Do not run it.**
* `doc/instructions.txt` refers to `emulator.exe`, which is not in the upload.

## 4. LCD, fonts, symbols, fractions, cursor

**Cannot be determined from these files.** There is no rendering code to read.

What the screenshot shows:

* Pale green grey LCD with dark pixels
* A top status strip with small indicators (here D and Math)
* A solid vertical bar cursor at the left of the input line
* An empty screen, so no fractions, roots, integrals or result alignment are visible

My inference, not confirmed: `SimU8` suggests it emulates Casio's U8 family processor and runs the real calculator firmware. If so, the screen is whatever the firmware writes to a virtual dot matrix, and there is no separate fraction or symbol renderer to learn from. The role of `es03.ttf` and `es04.ttf` is unknown to me.

## 5. Key presses, modes, calculation

**Cannot be determined**, for the same reason. If the inference above holds, key clicks feed a virtual key matrix and the firmware does all modes and maths. That gives your Python engine nothing to borrow.

## 6. Where fonts and assets came from, and Casio flags

| Item | Origin | Flag |
|---|---|---|
| `.exe` and everything inside | Casio Computer Co., Ltd. (version info and license text) | Casio's property |
| `es03.ttf`, `es04.ttf` | Shipped inside Casio's installer | Do not extract or use |
| `.png` screenshot | Capture of Casio's emulator | Shows the CASIO logo, NATURAL V.P.A.M. and the full faceplate |
| `.bmp` label | Appears to come with the Casio package (unsure) | Treat as Casio's |

## 7. Worth borrowing, what to skip, weak points

**Worth borrowing (general ideas, built your own way)**

* Treat the LCD as its own fixed pixel grid, then scale by whole numbers only. No browser font smoothing.
* Keep the status indicator strip separate from the input and result areas.
* Keep the key layout logic as data: each key has a primary, SHIFT and ALPHA action.

**Skip:** every file in the upload.

**Weak points**

* No source, no tests, no license
* Wrong model for you
* Unsigned executable from an unknown uploader
* README and instructions disagree on the file name
* Legal exposure if any of it reaches your product

## What this means for MX 714

**Your LCD route** (my recommendation, not taken from this project)

1. Draw to a canvas at a logical 192 × 63 and scale by 3×, 4× or 5× with image smoothing off. Account for Windows display scaling.
2. Draw every character from a bitmap glyph table. Do not rely on system fonts or text layout.
3. Lay out maths as boxes (width, height, baseline). A fraction, root or integral is a box made of smaller boxes. The cursor is a position in that tree.
4. Have your Python engine send the expression tree and result through pywebview. JavaScript only draws.

**Fonts to check**

* [Wenti-D/ClasswizDisplayFont](https://github.com/Wenti-D/ClasswizDisplayFont) states SIL Open Font License 1.1. OFL allows bundling in paid software if you include the license and do not sell the font by itself. Caveat: it recreates Casio's screen glyphs, and the uploader's license cannot waive any rights Casio may have. Ask a lawyer before selling.
* If you still have `CASIOClassWizCW01.ttf` or the `ClassWizFontSet` folder from the old browser version, **do not ship them** unless you can prove a license.

**Branding**

* Do not use CASIO, ClassWiz, NATURAL V.P.A.M. or the logo in the product.
* Do not copy the faceplate, colours and legend artwork exactly. Matching behaviour is much safer than matching appearance, but not risk free. Give MX 714 its own skin. This conflicts with your "pitch perfect replica" goal if you plan to sell, so decide that before drawing the GUI.
* "fx 991EX" in marketing is a Casio model name. Get advice before using it, even as a comparison.

**Reference safely:** a physical fx 991EX you own or can borrow. Photograph the screen for comparison only, and do not ship the photos or traced artwork.

## Open questions

* Exact payload contents and ROM location: not checked, because unpacking Casio's package was unnecessary.
* Whether Pakistani law changes any of this: not researched.

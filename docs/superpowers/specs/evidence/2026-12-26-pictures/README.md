# Pictures and lettering, tried on 2026-12-26

Before plan 4 was written. One PC (Windows 11, RTX 3070 Laptop, 8 GB), Z-Image-Turbo Q4_K in 8 steps, 896 by 1120 pixels.
A small trial to choose a direction. The counted trial with 50 fresh prompts is task 3 of the plan.

| Question | What happened |
|---|---|
| Does it draw what was asked? | 36 pictures, none failed, 29 to 41 seconds each. All show the subject that was asked for. One bicycle has a slightly wrong frame |
| Does "no text, no letters, no logo" keep lettering away? | No. All four trail shoes carry fake lettering ([sheet](no-text-wording.jpg)) |
| Does "smooth unbranded solid-color sides" work better? | Yes, not always. Of seven shoes, one has tiny fake lettering on the tongue ([sheet](plain-wording.jpg)). Without a color in the description the shoes turn white |
| Can it write words when asked? | Three of three spelled correctly: "Green Crate", "Harbor Roast", "Miller Cycles" ([sheet](asked-words.jpg)) |
| Is a drawing program without NVIDIA's libraries enough? | The 31 MB Vulkan build took 183 seconds for a picture that takes about 30 with CUDA |

**Reading lettering back.** [`reader.py`](reader.py) uses the small PP-OCRv6 models (31 MB) with onnxruntime, SciPy and Pillow. It takes
about 0.7 seconds a picture on the processor. The rule "at least 3 letters with a score of 0.6 or more" was chosen after looking at
these pictures, so only new pictures can test it.

- It read all three requested wordings.
- It stopped three pictures: the shoe with "VAKA", a shoe with "FLAMONER" and a van's number plate. The full RapidOCR library, which needs
  126 MB of OpenCV, stopped the same three. The two sometimes read different letters, because the lettering is nonsense.
- **It missed three shoes** with small fake lettering that is visible up close.
- It can't notice shapes. The first rival shoe had side stripes like a known brand. That picture was drawn again and is not used.

So the check catches lettering a customer would read, not everything. The page says so, and a person can always choose.

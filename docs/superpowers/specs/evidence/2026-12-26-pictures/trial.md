# 50 pictures counted, 2026-12-26

Task 3 of [plan 4](../../../plans/2026-12-26-studio-04-pictures-and-feed.md). **Two of the three marks were missed**, so SocioSim
shows no picture drawn on the person's computer until a person has looked at it and pressed "Use this picture". Until then the ad shows the product's name.

| Mark, set before the first picture was drawn | Result | |
|---|---|---|
| At least 45 of 50 show the right subject without a flaw a customer would notice | 44 of 50 | missed by one |
| At most 5 of 50 with lettering or a brand's shape that can be seen | 14 of 50 | missed |
| At least 9 of 10 with the requested words, spelled correctly | 10 of 10 | met |

**How.** [`scripts/picture_trial.py`](../../../../../scripts/picture_trial.py) holds the 50 descriptions: 25 products to ship, 10
subscriptions, 15 services. None was drawn before the wording was final. 20 others were used to adjust the wording, twice. A third
wording, meant to get rid of badges on cars, put vans into yoga studios and was taken back. One PC (Windows 11, RTX 3070 Laptop,
8 GB), Z-Image-Turbo Q4_K in 8 steps, 896 by 1120 pixels, up to three tries for each, the first that passes the lettering check counts.
Claude, the AI that wrote this software, looked at each picture at full size. No person has counted them.

**Time.** 52 drawings, 31.7 to 39.1 seconds each, 34.3 on average. The check refused two first tries: a smart watch with "FACTOR9" on
it and a craft kit with "whsg". Both second tries passed.

## The 50

[1 to 10](count-1.jpg), [11 to 20](count-2.jpg), [21 to 30](count-3.jpg), [31 to 40](count-4.jpg), [41 to 50](count-5.jpg)

**Wrong or with a flaw (6):** 5 desk lamp, the shade floats above the bulb. 16 laptop stand, looks like a picture frame. 26 meal kit, a
cooked dish instead of ingredients. 42 window cleaning, blinds on chains that make no sense. 43 wedding photography, an office.
44 plumbing, pipes that end in the air.

**Lettering that can be seen (14):** 6 sunglasses, 7 tennis racket, 12 chef's knife, 19 espresso machine, 23 beer (edge of the label),
25 dog food (side), 31 wine (corner of a label), 35 skin care (edge of the labels), 36 lawn mower, 37 dental chair, 40 accounting
(a folder), 43 wedding photography (a sticker), 47 guitar lessons (heads of the guitars), 49 laundry (the machines). Mostly fine print
that shows only at full size.

**Differs from the description in a detail, not counted above:** green sunglasses instead of tortoiseshell, a candle in glass instead of
ceramic, three bottles of wine instead of two, four single socks instead of three pairs, clear skin care bottles instead of white ones,
dog food in plastic instead of paper. The office chair, cat tree, blanket and guitar are cut off at the edge.

## Could the check be stricter?

Tried on these 50: also reading enlarged parts of each picture. It would have caught 3 of the 14, refused 6 pictures that are fine, and
taken 4.5 seconds instead of 0.7. Not added. The page says instead: "Look closely yourself: the check can miss small letters, and
shapes that look like a brand."

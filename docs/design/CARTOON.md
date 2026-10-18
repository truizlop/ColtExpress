# Cartoon visual update — 18 October 2026

The user requested a more cartoonish look and clearly identifiable card background colors. The existing responsive game layout, labels, rules, AI and procedural train remain in place.

## Design target

`cartoon-concept.png` is the Image Gen concept used for this pass. The visual language is a comic western: bold cocoa ink, expressive illustrated characters, a wooden gold title, clear cream panels and sunny turquoise/terracotta scenery. Existing Alfa Slab One headings and Roboto Slab interface text retain the board-game character.

| Action | Full-face background |
| --- | --- |
| Move | Sky blue `#77c9e8` |
| Climb | Lavender `#c3a2e5` |
| Shoot | Coral `#ef8873` |
| Punch | Orange `#f4b064` |
| Loot | Mint `#87c9a1` |
| Marshal | Gold `#f4d26e` |
| Bullet | Gray `#bbc2ce` |
| Hidden | Shared navy star back `#36485b` |

Text is cocoa `#302c28`; paper is `#fff1d5`, surfaces `#fff8e8`. Cards use 2px ink borders, small rounded corners, a light inset and hard offset shadows. Their backgrounds stay fully opaque on hover, selection and while disabled. Card titles and distinct illustrations supplement color. Queue cards use the same palette via the observed action only; concealed cards expose no action attribute or color. Character colors identify ownership separately.

## Asset inventory and generation briefs

All raster art was generated with the native Image Gen tool. PNG masters are in `docs/artwork`; WebP files in `public/art` preserve the dimensions and alpha. Only encoding was performed outside Image Gen.

- **Concept:** edited the previous desktop render into a bright cartoon western, preserving screen architecture, content roles and real tabletop train geometry. Requested full colored card faces with the palette above, bold outlines, expressive portraits and a gold wood-plank wordmark.
- **Actions:** edited the prior six-action transparent atlas into bold cel-shaded comic figures, exact 3×2 order Move/Climb/Shoot then Punch/Loot/Marshal, no labels or frames. Required centered square cells with transparent safe gutters. A refinement increases the margins to prevent neighboring sprite fragments appearing on cards.
- **Portraits:** edited the previous atlas into expressive circular cartoon heads, 3×2 Cheyenne/Django/Belle then Tuco/Doc/Ghost. Preserved identities, accessories and character colors; transparent outside each circle.
- **Desert:** edited the previous panorama into a sunny comic desert with turquoise sky, cream clouds and terracotta mesas; quiet golden ground below the horizon, cacti near the edges, no train or interface.
- **Wordmark:** extracted the concept direction as an original transparent wood-plank “COLT EXPRESS” title with chunky gold outlined letters and a tiny black locomotive.
- **Card back:** native SVG navy-and-gold star, shared by all concealed actions and deck stacks. This is a small interface graphic, not a raster illustration substitute.

## Intentional implementation differences

The train remains interactive Three.js geometry with wood and metal materials, shadows and live character positions. It is not a baked concept image. The new scene and clean UI surround it without adding expensive outline rendering. Production portraits and action illustrations are separate transparent assets rather than crops of the concept. Cream UI panels use flat fills for legibility. Runtime cards, events, car configurations and opponent choices vary with game state. Mobile keeps the existing horizontal plan, scrollable hand and 44px controls.

## Verification

Compared the concept and saved renders with image inspection at 1536×1024 desktop and 390×844 mobile. Also checked 320×740 in the browser. Captures show the duel opening choices so all six action types can be inspected in the scrollable hand.

| Concept feature | Rendered result |
| --- | --- |
| Gold plank wordmark against desert | Dedicated transparent title over the illustrated panorama; compact version fits the mobile header. |
| Bold comic portraits | Six new circular cartoon portraits retain character colors, including paired duel portraits. |
| Sunny train scene | Turquoise sky and terracotta mesas surround the live dimensional train. Geometry and camera controls remain interactive. |
| Full-color action faces | All six computed backgrounds match the palette, with no paper wash. Action text contrast ranges from 5.56:1 to 9.42:1 against the colored faces. |
| Dark ink frames and warm surfaces | Hand, plan, buttons and dialogs share clean outlines, cream panels and hard shadows. |
| Smaller plan cards | Played actions preserve the hand color; tunnel cards all use navy and expose no action attribute. |
| Responsive layout | No page overflow at 390px or 320px; scrollable hands, collapsing plan and 44px train controls verified. |

Browser checks: setup selection, normal card play into the plan, AI responses, disabled hand colors, tunnel concealment, mobile plan collapse/expand, mobile menu/new-game flow, duel opening-card selection. No browser warnings or errors were recorded. A public-art reload confirmed the refined atlas removed neighboring-cell fragments. Bullet gray and selected/hover rules were also reviewed in the shared skin.

Project checks: `pnpm format:check`, all **64 tests**, `pnpm build`, and `git diff --check` pass. Vite retains the existing large Three.js chunk warning. Built CSS uses relative `../art/...` URLs suitable for GitHub Pages.

The shipped model is unchanged: SHA-256 `06cda0d0fd8fa86a3b856e1ee8166368f2031b8738fd050a1005662aa5d3fb00`.

- [Desktop render](cartoon-desktop-render.jpg)
- [Mobile render](cartoon-mobile-render.jpg)

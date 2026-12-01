# Ambient landing background ("Ambient Aquifer"): source and licence record

Status: **approved 2026-12-01** (developed on `experiment/kuan-ambient-background` from `ffe9441`, then merged into the local baseline). Decorative only: this footage is not KUAN data,
not a model output, and not the KUAN study area. KUAN's aquifers are weathered and fractured hard rock, not caves; the shot is
used for atmosphere.

## Original assets

Both clips were downloaded on 2026-11-30 through Pexels' own download link (`https://www.pexels.com/download/video/<id>/`, which
redirects to `videos.pexels.com`). The originals are not stored in the repository.

| Field | Light shaft (base) | Caustics (light layer) |
|---|---|---|
| Title | Underwater Cave with Stunning Light Beam | Peaceful Water Ripple Reflections in Sunlight |
| Creator | JUN HO LEE (Pexels contributor) | dumitru bumbu (Pexels contributor) |
| Asset page | https://www.pexels.com/video/underwater-cave-with-stunning-light-beam-35569728/ | https://www.pexels.com/video/peaceful-water-ripple-reflections-in-sunlight-30796007/ |
| File used | `videos.pexels.com/video-files/35569728/15071520_2160_3840_60fps.mp4` | `videos.pexels.com/video-files/30796007/13171762_2160_3840_24fps.mp4` |
| Original properties (measured) | H.264, 2160 × 3840, 59.94 fps, 8.06 s (483 frames), no audio, 24,369,182 bytes | H.264, 2160 × 3840, 24 fps, 9.38 s (225 frames), no audio, 47,123,660 bytes |
| Original SHA-256 | `e0480c9ac917aa9686fe3f576c2e8338487ba28c83bcad381d6271260ef50f5f` | `5fbdcc6eaa6a10d9650a1e6a9be14f3eaf5dbb273bdf7f9ffc0d5216c328a0b6` |
| Content check | No people in the framing used; no text, logo or watermark | Light pattern on a pool floor only; no people, text, logo or watermark; only the bright light network is used |

## Licence (both clips)

Pexels License, https://www.pexels.com/license/ , with the Pexels Terms of Service, https://www.pexels.com/terms-of-service/ .

* **Commercial use:** permitted ("use, copy, modify or adapt the Content for commercial or non-commercial purposes"; websites and apps are listed uses).
* **Modification:** permitted.
* **Attribution:** not required. Voluntary credit, if wanted: "Videos by JUN HO LEE and dumitru bumbu via Pexels".
* **Restrictions that apply to us:** do not sell or redistribute the footage as standalone files (for example on a stock or wallpaper platform), do not imply endorsement by the creators or Pexels, and no bulk or systematic copying. Self-hosting edited footage inside this website is use within a larger work, not standalone distribution.

How this was checked: the Pexels pages answer automated requests from this build environment with a bot check (HTTP 403), so the licence,
the terms, the creators and the "Free to use" labels were read through search-engine extracts of those pages (2026-11-30). **Before any
public deployment, a team member should open the licence page and both asset pages in a browser and confirm them.**

## What was changed

1. **Light shaft:** slowed to 0.5× (every 59.94 fps frame shown once at 29.97 fps). Desktop: the portrait shot scaled to 2.6 × the frame height, centred at
   64 % of the width, edges feathered into a blurred, darkened extension of the same shot. Phone: the full frame at 720 × 1280.
2. **Caustics:** only the bright light network is kept (luma threshold 120 → full scale), softened (Gaussian blur σ 1.6 desktop, 1.2 phone), slowed
   1.725× with blended frame interpolation to 29.97 fps, and weighted by a spatial mask: present in the open upper and right area, absent
   behind the copy column, the bottom band (legend, caption) and the header strip. Desktop: rotated to landscape and scaled to 1920 × 1080.
   Phone: scaled to 1080 × 1920 and cropped to 720 × 1280, only in the band behind the 3D block.
3. **Blend and grade:** caustics are screen-blended into the shaft at 0.75, then one grade for both: a luminance gradient map built from the design
   tokens (ink-950 → slate → aquifer-700/500/400/300 → mineral-100), 10 % of the source colour kept, highlights rolled off.
4. **Seamless loop:** frames 90–482 with their last 90 frames crossfaded into frames 0–89 → 393 frames, 13.11 s.
5. **Encoding:** no audio, BT.709 tags. VP9 WebM (primary) and H.264 MP4 (fallback). The stills are the loop's first frame (WebP).

| File | Size (bytes) | Properties | SHA-256 |
|---|---|---|---|
| kuan-ambient-aquifer-1080p.webm | 4,866,778 | VP9, 1920 × 1080, 29.97 fps, 13.11 s | `75906953f5bc17794532817a3d5818d3e1afd3ad15a8de25d44b41109bc40371` |
| kuan-ambient-aquifer-1080p.mp4 | 6,517,329 | H.264 High, 1920 × 1080, 29.97 fps, 13.11 s | `0596e899c41f6f1d4ca7c5771ff12ad794aca65b267cfb6077bac9b5b279c035` |
| kuan-ambient-aquifer-1080p.webp | 43,484 | still, 1920 × 1080 | `7f9e409f906c4eccc5e96f553440cbd6d8a8f8c6ed1f07f4ff6cece8e13b0b79` |
| kuan-ambient-aquifer-portrait.webm | 2,105,583 | VP9, 720 × 1280, 29.97 fps, 13.11 s | `085b1cbdf27871ffab0951d0ba3d580ce4ba6a954307d5fb4ad7cfef95c85f92` |
| kuan-ambient-aquifer-portrait.mp4 | 2,195,044 | H.264 High, 720 × 1280, 29.97 fps, 13.11 s | `50adc3b55bd7bacfa86ced0b31024b0c1bd1824f31325c52600b9d49914770a5` |
| kuan-ambient-aquifer-portrait.webp | 34,664 | still, 720 × 1280 | `7056abc6be338b39fc5677e4c2ddb9af8280f1660e40caa5a669e0b782ec504a` |

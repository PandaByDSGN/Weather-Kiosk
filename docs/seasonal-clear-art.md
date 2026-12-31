# Seasonal clear-sky artwork

Clear weather uses Portland's local month to choose a season and the existing solar calculation to choose day or night. Each new image is a single 1920 × 1080 WebP. The generated landscapes use the original Pacific Northwest vista as the composition reference. The edge and foreground details remain visible around the camera panels.

## Spring and summer clear-sky backgrounds

Generated with the built-in ImageGen tool, using the existing clear-day or clear-night background as a landscape/composition reference. Images are opaque 1920 × 1080 WebP stills.

### clear-spring-day

Output: `web/weather-backgrounds/clear-spring-day.webp` (214,630 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-day.webp`. Original: `exec-b6618c02-9b2c-4ed2-a7d3-e179342e6a0e.png`.

Exact generation prompt:

```text
Use case: lighting-weather
Asset for a weather kiosk. Create a premium photorealistic 16:9 Pacific Northwest landscape photograph matching the reference landscape and viewpoint: open meadow in the foreground, fanned-out evergreen Douglas firs and rolling forested foothill ridge, cloudless sky occupying most of frame. Match the horizon position near the lower quarter and clear sky composition, large negative space at upper left, recognizable sky across the top 15%. The kiosk hides the central area behind camera panels; seasonal plant detail must be plainly visible in the lowest 15% and at the extreme left and right edges. No typography, UI, marks, buildings, people, artificial lights, precipitation, clouds, haze, or snow. Opaque horizontal image, clean natural textures and color.
Input image: reference for landscape geometry and composition only. Interpret the same meadow as a crisp clear spring day. In the bottom band, bright fresh emerald growth, low native violet camas and soft cream meadow flowers in loose natural clusters close to the camera, with a few lightweight clusters of pale spring blossoms and new lime-green leaves framing the outer edges. Supple young ferns and dewy new grass can distinguish spring from summer. A soft pale sun glows at x73%, y9% over a saturated cool blue perfectly clear sky. Preserve natural exposure and gentle soft sunlight. Sky is calm and dark enough at upper left for white overlay.
```

### clear-spring-night

Output: `web/weather-backgrounds/clear-spring-night.webp` (149,088 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-night.webp`. Original: `exec-1a615701-7c7e-4da4-ab6f-c422e11a67db.png`.

Exact generation prompt:

```text
Use case: lighting-weather
Asset for a weather kiosk. Create a premium photorealistic 16:9 Pacific Northwest landscape photograph matching the reference landscape and viewpoint: open meadow in the foreground, fanned-out evergreen Douglas firs and rolling forested foothill ridge, cloudless sky occupying most of frame. Match the horizon position near the lower quarter and clear sky composition, large negative space at upper left, recognizable sky across the top 15%. The kiosk hides the central area behind camera panels; seasonal plant detail must be plainly visible in the lowest 15% and at the extreme left and right edges. No typography, UI, marks, buildings, people, artificial lights, precipitation, clouds, haze, or snow. Opaque horizontal image, clean natural textures and color.
Input image: reference for landscape geometry, framing, and moon placement only. Interpret the same meadow as a crisp clear spring night. Deep clear cobalt starry sky and a quietly luminous crescent at x73%, y8%. Bright enough silvery moonlight to reveal emerald dewy new grass, native violet camas flowers and tiny pale blossoms in loose broad clusters across the bottom 12% and at the far edges, with pale spring leaf tips and flower clusters glowing gently. Preserve a convincing deep midnight sky and natural moonlit exposure with legible green and violet seasonal detail even in the lowest band. Start the upper-left with dark quiet sky.
```

### clear-summer-day

Output: `web/weather-backgrounds/clear-summer-day.webp` (222,158 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-day.webp`. Original: `exec-c79ae960-cd7e-4610-872e-0e91c43ecef9.png`.

Exact generation prompt:

```text
Use case: lighting-weather
Asset for a weather kiosk. Create a premium photorealistic 16:9 Pacific Northwest landscape photograph matching the reference landscape and viewpoint: open meadow in the foreground, fanned-out evergreen Douglas firs and rolling forested foothill ridge, cloudless sky occupying most of frame. Match the horizon position near the lower quarter and clear sky composition, large negative space at upper left, recognizable sky across the top 15%. The kiosk hides the central area behind camera panels; seasonal plant detail must be plainly visible in the lowest 15% and at the extreme left and right edges. No typography, UI, marks, buildings, people, artificial lights, precipitation, clouds, haze, or snow. Opaque horizontal image, clean natural textures and color.
Input image: reference for landscape geometry and composition only. Interpret the same meadow at the height of Pacific Northwest summer, unmistakably clear sunny weather. In the bottom band, a wide expanse of tawny golden dry seed-head grasses and only occasional green patches, mature deeply green leaves on each outer edge over summer evergreens, long subtle shadows in sunlit yellow grass. Broad intensely blue sky has strong warm sun rays near x72%, y8%. Keep pronounced gold summer colors close to the bottom edge and around the left and right corners, with natural depth and rich photographic color.
```

### clear-summer-night

Output: `web/weather-backgrounds/clear-summer-night.webp` (130,822 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-night.webp`. Original: `exec-9e344a5c-a8ae-4a96-9d73-b9a644e04907.png`.

Exact generation prompt:

```text
Use case: lighting-weather
Asset for a weather kiosk. Create a premium photorealistic 16:9 Pacific Northwest landscape photograph matching the reference landscape and viewpoint: open meadow in the foreground, fanned-out evergreen Douglas firs and rolling forested foothill ridge, cloudless sky occupying most of frame. Match the horizon position near the lower quarter and clear sky composition, large negative space at upper left, recognizable sky across the top 15%. The kiosk hides the central area behind camera panels; seasonal plant detail must be plainly visible in the lowest 15% and at the extreme left and right edges. No typography, UI, marks, buildings, people, artificial lights, precipitation, clouds, haze, or snow. Opaque horizontal image, clean natural textures and color.
Input image: reference for landscape geometry, framing, and moon placement only. Interpret the same meadow on a clear summer night. Deep clear indigo sky with soft natural stars and a silver crescent at x73%, y8%. Dry golden tan and silvery brown seed heads show distinctly across the lowest 12% and at the far edges, crisp texture of sun-dried summer grasses catching moonlight. Dark dense mature evergreen foliage throughout, subtle blue rim light on leaf edges. Foreground should be moonlit and legible in color with the gold-gray stems, clearly a nighttime exposure and no strong warm lighting. Quiet deep blue upper-left sky.
```

## Fall and winter clear-sky backgrounds

Generated with the built-in ImageGen tool. The existing clear-day or clear-night image served as the matching composition reference. Each variant was generated in a separate call.

Lanczos resizing and WebP encoding prepare the artwork for the kiosk. The content is generated by ImageGen.

### clear-fall-night

Output: `web/weather-backgrounds/clear-fall-night.webp` (1920 × 1080, 173,524 bytes, WebP quality 82).
Composition reference: `web/weather-backgrounds/clear-night.webp`.
ImageGen original: `exec-bd6464bc-96cf-48c0-9935-be59c18a8236.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080, 16:9 background photograph for a Portland weather kiosk.
Input image role: edit target and composition reference. Preserve viewpoint and near-identical horizon, PNW evergreen ridge line and open meadow, with a great expanse of clear sky. Match natural photographic quality.
Framing: center is behind opaque camera panels. Ensure unmistakable seasonal features in the bottom 20 percent and around the outside edges, including the bright top 15 percent where practical. Keep the upper-left text corner quiet and make the sun or moon visible at 72% width and 8% height, clear of the clock in far-right corner. Do not render any interface, lettering, humans, or watermarks.
Constraints: genuinely cloudless clear sky, no visible rain, snow, frost, mist, or artificial lights. Preserve visible natural tree detail and a broad simple sky.
Primary request: transform the existing clear night landscape into a clearly recognizable Pacific Northwest autumn night. Keep a deep indigo cloudless sky, understated stars and a natural bright crescent moon high in the upper-right band. Add small stands of native broadleaf trees with burnt copper, muted orange and rust-red foliage along the outer edges, with a clearly discernible, abundant carpet of fallen copper and orange maple leaves and muted amber grass across the bottom band. Make the autumnal warm leaf colors and textures legible in soft, bright, natural silver-blue moonlight, even under a subtle dark UI scrim. Some sparse branches behind the outer copper leaves. The center remains the existing wide evergreen ridge and open meadow, with the same vista and horizon. It must read unmistakably as a clear night, with no sunset, bright daylight, or flicker.
```

### clear-fall-day

Output: `web/weather-backgrounds/clear-fall-day.webp` (1920 × 1080, 280,214 bytes, WebP quality 80).
Composition reference: `web/weather-backgrounds/clear-day.webp`.
ImageGen original: `exec-ea4fe11c-cef4-4d51-8d50-169d33bba8c0.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080, 16:9 background photograph for a Portland weather kiosk.
Input image role: edit target and composition reference. Preserve viewpoint and near-identical horizon, PNW evergreen ridge line and open meadow, with a great expanse of clear sky. Match natural photographic quality.
Framing: center is behind opaque camera panels. Ensure unmistakable seasonal features in the bottom 20 percent and around the outside edges, including the bright top 15 percent where practical. Keep the upper-left text corner quiet and make the sun or moon visible at 72% width and 8% height, clear of the clock in far-right corner. Do not render any interface, lettering, humans, or watermarks.
Constraints: genuinely cloudless clear sky, no visible rain, snow, frost, mist, or artificial lights. Preserve visible natural tree detail and a broad simple sky.
Primary request: transform the existing clear day landscape into a recognizable Pacific Northwest autumn afternoon. Keep the original uncluttered clear blue sky and evergreen ridge and open meadow. Use low warm pale autumn sunlight and long shadows, natural rich copper and amber foliage on deciduous trees at the extreme outer edges and a visibly abundant carpet of fallen reddish and copper maple leaves across the bottom band over muted straw and moss green grass. Add sparse branches behind the remaining orange leaves. Keep a distinct sun glow high enough in the upper-right band to be visible, with no extra suns. It reads as clear daytime with seasonal detail even under a subtle dark UI scrim.
```

### clear-winter-day

Output: `web/weather-backgrounds/clear-winter-day.webp` (1920 × 1080, 295,310 bytes, WebP quality 80).
Composition reference: `web/weather-backgrounds/clear-day.webp`.
ImageGen original: `exec-180a8e6c-66c2-4881-8c45-9f0a167ca76a.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080, 16:9 background photograph for a Portland weather kiosk.
Input image role: edit target and composition reference. Preserve viewpoint and near-identical horizon, PNW evergreen ridge line and open meadow, with a great expanse of clear sky. Match natural photographic quality.
Framing: center is behind opaque camera panels. Ensure unmistakable seasonal features in the bottom 20 percent and around the outside edges, including the bright top 15 percent where practical. Keep the upper-left text corner quiet and make the sun or moon visible at 72% width and 8% height, clear of the clock in far-right corner. Do not render any interface, lettering, humans, or watermarks.
Constraints: genuinely cloudless clear sky, no visible rain, snow, frost, mist, or artificial lights. Preserve visible natural tree detail and a broad simple sky.
Primary request: transform the existing clear day landscape into unmistakable Pacific Northwest winter sunshine after the leaves have dropped. Keep the original evergreen ridge and wide meadow vista. Replace the lush foreground with a clearly visible bed of dry straw-gray dormant winter grasses and brown leaf litter. Add distinct tall bare deciduous trees and leafless branches along the outermost edges, with several thin branching silhouettes reaching into the very top band alongside the cloudless pale cobalt sky, without crossing the upper-left title area or far-right clock. Use cool pale silver sunshine in the upper-right band and long gentle shadows. It must look clear, crisp, and wintry despite being completely snow-free and frost-free. Preserve evergreen green accents on the ridge and visible color and detail under a dark UI scrim.
```

### clear-winter-night

Output: `web/weather-backgrounds/clear-winter-night.webp` (1920 × 1080, 213,688 bytes, WebP quality 82).
Composition reference: `web/weather-backgrounds/clear-night.webp`.
ImageGen original: `exec-25833609-b88f-41de-add8-174ba8c28743.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080, 16:9 background photograph for a Portland weather kiosk.
Input image role: edit target and composition reference. Preserve viewpoint and near-identical horizon, PNW evergreen ridge line and open meadow, with a great expanse of clear sky. Match natural photographic quality.
Framing: center is behind opaque camera panels. Ensure unmistakable seasonal features in the bottom 20 percent and around the outside edges, including the bright top 15 percent where practical. Keep the upper-left text corner quiet and make the sun or moon visible at 72% width and 8% height, clear of the clock in far-right corner. Do not render any interface, lettering, humans, or watermarks.
Constraints: genuinely cloudless clear sky, no visible rain, snow, frost, mist, or artificial lights. Preserve visible natural tree detail and a broad simple sky.
Primary request: transform the existing clear night landscape into unmistakable Pacific Northwest winter at night. Keep the evergreen ridge and open meadow vista. Use a deep cool navy cloudless sky, restrained stars, and a bright natural crescent moon in the visible upper-right band. Capture tall leafless deciduous trees and an open tracery of completely bare branches at the outer edges, with some dark twig silhouettes reaching into the very top sky band. Leave the text corners free of busy detail. There must be visible gray-brown dormant grasses, brown leaf litter and crisp silhouettes of bare shrubs across the bottom 20 percent, illuminated enough by cool blue-silver moonlight to retain grain and detail under the UI scrim. Ground completely free of snow and frost. Keep the winter stillness and open sky without making the scene look like sunset or cloud cover.
```

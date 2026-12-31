# Seasonal weather artwork

This set adds 48 backgrounds for partly cloudy, overcast, rain, snow, fog, and thunderstorms. The eight clear-sky variants are documented in [seasonal-clear-art.md](seasonal-clear-art.md). Together they cover four seasons and day or night for every weather condition the kiosk illustrates.

Each variant was generated separately with built-in ImageGen and uses the matching seasonal clear sky as a composition reference. The background stays visible across the top, at the sides, and below the camera panels. The files are 1920 × 1080 still WebPs. Runtime selection uses the reported condition, the Portland calendar, and the solar calculation.

## Seasonal partly cloudy and cloudy backgrounds

Generated with the built-in ImageGen tool with the matching seasonal clear-sky image as the edit reference. All files are opaque 1920 × 1080 WebP stills.

### partly-cloudy-spring-day

Output: `web/weather-backgrounds/partly-cloudy-spring-day.webp` (242,196 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-spring-day.webp`. Original: `exec-1343e663-9406-454e-a1a4-dcbbefcd8653.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the spring foreground: fresh emerald meadow growth and native violet camas flowers and pale blossoms, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY DAY. Put bright broken soft white cumulus clusters across the upper edge, particularly the middle and mid-right of the top 15%, with substantial distinct saturated blue gaps between them. Clouds occupy roughly half the visible sky, with rounded white tops and light blue-gray undersides. Replace the bright sun disc with gentle filtered sunlight. Do not make the sky a continuous overcast blanket. Keep the foreground daylight bright and natural.
```

### partly-cloudy-spring-night

Output: `web/weather-backgrounds/partly-cloudy-spring-night.webp` (153,132 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-spring-night.webp`. Original: `exec-d7dfaff0-88f5-47a1-8c2b-2c1f3c8e586e.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the spring foreground: fresh emerald meadow growth and native violet camas flowers and pale blossoms, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY NIGHT. Put distinct silvery-blue clouds with textured rims across the upper edge, especially the middle of the top 15%, with broad deep-indigo gaps and a few distant stars in the gaps. A modest crescent moon is okay if partially obscured by a cloud in the upper-right-center. Cloud coverage is roughly half the sky. This is a photographic night scene with muted moonlit detail in the exposed foreground, where the distinctive seasonal vegetation remains visible.
```

### partly-cloudy-summer-day

Output: `web/weather-backgrounds/partly-cloudy-summer-day.webp` (249,808 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-summer-day.webp`. Original: `exec-5ed096e7-0f6c-424f-bfdb-a81596739c8a.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the summer foreground: warm tawny dried meadow grasses and dense mature Douglas firs, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY DAY. Put bright broken soft white cumulus clusters across the upper edge, particularly the middle and mid-right of the top 15%, with substantial distinct saturated blue gaps between them. Clouds occupy roughly half the visible sky, with rounded white tops and light blue-gray undersides. Replace the bright sun disc with gentle filtered sunlight. Do not make the sky a continuous overcast blanket. Keep the foreground daylight bright and natural.
```

### partly-cloudy-summer-night

Output: `web/weather-backgrounds/partly-cloudy-summer-night.webp` (145,400 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-summer-night.webp`. Original: `exec-3d61a5c5-e97d-466e-b40b-a9cc59020888.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the summer foreground: warm tawny dried meadow grasses and dense mature Douglas firs, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY NIGHT. Put distinct silvery-blue clouds with textured rims across the upper edge, especially the middle of the top 15%, with broad deep-indigo gaps and a few distant stars in the gaps. A modest crescent moon is okay if partially obscured by a cloud in the upper-right-center. Cloud coverage is roughly half the sky. This is a photographic night scene with muted moonlit detail in the exposed foreground, where the distinctive seasonal vegetation remains visible.
```

### partly-cloudy-fall-day

Output: `web/weather-backgrounds/partly-cloudy-fall-day.webp` (254,114 bytes, WebP quality 74). Reference: `web/weather-backgrounds/clear-fall-day.webp`. Original: `exec-8e9f891d-9deb-4ab4-8e6b-eb7bf8fff13f.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the fall foreground: copper, vermilion and golden maple leaves framing the outer edges and recognizably scattered along the bottom 15%, with muted tawny grasses beyond.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY DAY. Put bright broken soft white cumulus clusters across the upper edge, particularly the middle and mid-right of the top 15%, with substantial distinct saturated blue gaps between them. Clouds occupy roughly half the visible sky, with rounded white tops and light blue-gray undersides. Replace the bright sun disc with gentle filtered sunlight. Do not make the sky a continuous overcast blanket. Keep the foreground daylight bright and natural.
```

### partly-cloudy-fall-night

Output: `web/weather-backgrounds/partly-cloudy-fall-night.webp` (195,888 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-fall-night.webp`. Original: `exec-42d19c1c-6f87-45b5-9d97-26e9d929641c.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the fall foreground: copper, vermilion and golden maple leaves framing the outer edges and recognizably scattered along the bottom 15%, with muted tawny grasses beyond.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY NIGHT. Put distinct silvery-blue clouds with textured rims across the upper edge, especially the middle of the top 15%, with broad deep-indigo gaps and a few distant stars in the gaps. A modest crescent moon is okay if partially obscured by a cloud in the upper-right-center. Cloud coverage is roughly half the sky. This is a photographic night scene with muted moonlit detail in the exposed foreground, where the distinctive seasonal vegetation remains visible.
```

### partly-cloudy-winter-day

Output: `web/weather-backgrounds/partly-cloudy-winter-day.webp` (252,382 bytes, WebP quality 76). Reference: `web/weather-backgrounds/clear-winter-day.webp`. Original: `exec-b355548e-e573-4ef4-a4bf-e7dd5796dad2.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the winter foreground: bare deciduous branches framing the outermost edges, dormant silver-brown grasses and dark green evergreens. Seasonal detail should be recognizable across the lowest 15%. Keep the ground snow-free as in the reference.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY DAY. Put bright broken soft white cumulus clusters across the upper edge, particularly the middle and mid-right of the top 15%, with substantial distinct saturated blue gaps between them. Clouds occupy roughly half the visible sky, with rounded white tops and light blue-gray undersides. Replace the bright sun disc with gentle filtered sunlight. Do not make the sky a continuous overcast blanket. Keep the foreground daylight bright and natural.
```

### partly-cloudy-winter-night

Output: `web/weather-backgrounds/partly-cloudy-winter-night.webp` (251,136 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-winter-night.webp`. Original: `exec-353ab3cc-98e9-4cf8-a848-b310c613b887.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the winter foreground: bare deciduous branches framing the outermost edges, dormant silver-brown grasses and dark green evergreens. Seasonal detail should be recognizable across the lowest 15%. Keep the ground snow-free as in the reference.
Change only the weather and corresponding lighting to a recognizably PARTLY CLOUDY NIGHT. Put distinct silvery-blue clouds with textured rims across the upper edge, especially the middle of the top 15%, with broad deep-indigo gaps and a few distant stars in the gaps. A modest crescent moon is okay if partially obscured by a cloud in the upper-right-center. Cloud coverage is roughly half the sky. This is a photographic night scene with muted moonlit detail in the exposed foreground, where the distinctive seasonal vegetation remains visible.
```

### cloudy-spring-day

Output: `web/weather-backgrounds/cloudy-spring-day.webp` (197,354 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-spring-day.webp`. Original: `exec-400fd7db-87f5-460e-8284-251b1e8e973f.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the spring foreground: fresh emerald meadow growth and native violet camas flowers and pale blossoms, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY DAY. Replace all blue with a continuous soft gray and pale slate overcast deck, variably textured across the entire top 15% and all of the sky, absolutely no blue gaps and no visible sun disc. Moderately bright diffuse daylight lights the same plants without harsh shadows. The high cloud deck is plainly textured and distinct from the unobscured distant trees and ridge: no fog, storm darkness, or precipitation.
```

### cloudy-spring-night

Output: `web/weather-backgrounds/cloudy-spring-night.webp` (105,426 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-spring-night.webp`. Original: `exec-c675b562-a15c-4612-920f-2bd00ebf565d.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the spring foreground: fresh emerald meadow growth and native violet camas flowers and pale blossoms, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY NIGHT. Replace the entire sky, including the very top 15%, with an unbroken deep charcoal and slate-blue low cloud deck. Slight natural cloud texture is visible across the upper edge, with no stars, moon disc, or clear gaps. Make this clearly a nocturnal exposure, with dark horizon and cool muted ambient reflected light sufficient to still recognize the same foreground seasonal details. Neither storm clouds nor ground fog.
```

### cloudy-summer-day

Output: `web/weather-backgrounds/cloudy-summer-day.webp` (188,618 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-summer-day.webp`. Original: `exec-bc20ef6c-9d3a-4a29-be05-a0e2c06d33c2.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the summer foreground: warm tawny dried meadow grasses and dense mature Douglas firs, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY DAY. Replace all blue with a continuous soft gray and pale slate overcast deck, variably textured across the entire top 15% and all of the sky, absolutely no blue gaps and no visible sun disc. Moderately bright diffuse daylight lights the same plants without harsh shadows. The high cloud deck is plainly textured and distinct from the unobscured distant trees and ridge: no fog, storm darkness, or precipitation.
```

### cloudy-summer-night

Output: `web/weather-backgrounds/cloudy-summer-night.webp` (102,486 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-summer-night.webp`. Original: `exec-b08c3e35-7bf5-4cc1-8679-393afa972f54.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the summer foreground: warm tawny dried meadow grasses and dense mature Douglas firs, especially across the lowest 15% and along the extreme side edges.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY NIGHT. Replace the entire sky, including the very top 15%, with an unbroken deep charcoal and slate-blue low cloud deck. Slight natural cloud texture is visible across the upper edge, with no stars, moon disc, or clear gaps. Make this clearly a nocturnal exposure, with dark horizon and cool muted ambient reflected light sufficient to still recognize the same foreground seasonal details. Neither storm clouds nor ground fog.
```

### cloudy-fall-day

Output: `web/weather-backgrounds/cloudy-fall-day.webp` (256,452 bytes, WebP quality 78). Reference: `web/weather-backgrounds/clear-fall-day.webp`. Original: `exec-ceff316d-9b6d-4892-881b-4b340c2ac25b.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the fall foreground: copper, vermilion and golden maple leaves framing the outer edges and recognizably scattered along the bottom 15%, with muted tawny grasses beyond.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY DAY. Replace all blue with a continuous soft gray and pale slate overcast deck, variably textured across the entire top 15% and all of the sky, absolutely no blue gaps and no visible sun disc. Moderately bright diffuse daylight lights the same plants without harsh shadows. The high cloud deck is plainly textured and distinct from the unobscured distant trees and ridge: no fog, storm darkness, or precipitation.
```

### cloudy-fall-night

Output: `web/weather-backgrounds/cloudy-fall-night.webp` (159,308 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-fall-night.webp`. Original: `exec-083b4729-5546-4b13-a482-2d496af36ca6.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the fall foreground: copper, vermilion and golden maple leaves framing the outer edges and recognizably scattered along the bottom 15%, with muted tawny grasses beyond.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY NIGHT. Replace the entire sky, including the very top 15%, with an unbroken deep charcoal and slate-blue low cloud deck. Slight natural cloud texture is visible across the upper edge, with no stars, moon disc, or clear gaps. Make this clearly a nocturnal exposure, with dark horizon and cool muted ambient reflected light sufficient to still recognize the same foreground seasonal details. Neither storm clouds nor ground fog.
```

### cloudy-winter-day

Output: `web/weather-backgrounds/cloudy-winter-day.webp` (249,980 bytes, WebP quality 78). Reference: `web/weather-backgrounds/clear-winter-day.webp`. Original: `exec-8ce78684-47a1-469f-9324-5e8f907e8b53.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the winter foreground: bare deciduous branches framing the outermost edges, dormant silver-brown grasses and dark green evergreens. Seasonal detail should be recognizable across the lowest 15%. Keep the ground snow-free as in the reference.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY DAY. Replace all blue with a continuous soft gray and pale slate overcast deck, variably textured across the entire top 15% and all of the sky, absolutely no blue gaps and no visible sun disc. Moderately bright diffuse daylight lights the same plants without harsh shadows. The high cloud deck is plainly textured and distinct from the unobscured distant trees and ridge: no fog, storm darkness, or precipitation.
```

### cloudy-winter-night

Output: `web/weather-backgrounds/cloudy-winter-night.webp` (184,422 bytes, WebP quality 84). Reference: `web/weather-backgrounds/clear-winter-night.webp`. Original: `exec-92a80380-44c0-4327-ab98-ae86b9200b09.png`.

Exact generation prompt:

```text
Use case: lighting-weather. Input image: the matching seasonal clear-sky kiosk landscape, the edit target. Match the photorealistic 16:9 composition exactly: same fixed camera position, meadow and Douglas-fir foothill ridge near the lower quarter, natural color, texture, and foreground plants. The sky across the top 15% is exposed and needs to immediately show the target sky condition; the middle will be covered with opaque camera panels. Preserve legible seasonal cues in the exposed bottom band and extreme edges. Leave quieter sky behind upper-left and upper-right white UI text; no rendered text, watermark, logos, interface, structures, people, fog, lightning, rain, or falling snow. Keep the natural photographic look.
Preserve the winter foreground: bare deciduous branches framing the outermost edges, dormant silver-brown grasses and dark green evergreens. Seasonal detail should be recognizable across the lowest 15%. Keep the ground snow-free as in the reference.
Change only the weather and corresponding lighting to a recognizably OVERCAST CLOUDY NIGHT. Replace the entire sky, including the very top 15%, with an unbroken deep charcoal and slate-blue low cloud deck. Slight natural cloud texture is visible across the upper edge, with no stars, moon disc, or clear gaps. Make this clearly a nocturnal exposure, with dark horizon and cool muted ambient reflected light sufficient to still recognize the same foreground seasonal details. Neither storm clouds nor ground fog.
```

## Seasonal rain and snow backgrounds

Built-in ImageGen generated each background in a separate request. The matching seasonal clear background supplied the composition. The existing rain or snow image supplied the precipitation reference. Lanczos resizing and WebP encoding prepared each generated image for the kiosk.

## rain-spring-day

Output: `web/weather-backgrounds/rain-spring-day.webp` (1920 × 1080, 283,078 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-spring-day.webp`, `web/weather-backgrounds/rain-day.webp`.
ImageGen original: `exec-c4f6e04e-b7ac-4f60-a776-b0c25fe8f19b.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same spring day vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Fresh saturated pale-green leaves, spring meadow grasses, scattered blue and cream wildflowers and pale flowering shrubs. Let clusters of blossoms and shoots stay clearly visible at the bottom edge and along the outer sides.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## rain-spring-night

Output: `web/weather-backgrounds/rain-spring-night.webp` (1920 × 1080, 238,664 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-spring-night.webp`, `web/weather-backgrounds/rain-night.webp`.
ImageGen original: `exec-768260ae-fdaa-4bde-b883-b9e173b44e8e.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same spring night vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Fresh saturated pale-green leaves, spring meadow grasses, scattered blue and cream wildflowers and pale flowering shrubs. Let clusters of blossoms and shoots stay clearly visible at the bottom edge and along the outer sides.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## rain-summer-day

Output: `web/weather-backgrounds/rain-summer-day.webp` (1920 × 1080, 288,488 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-summer-day.webp`, `web/weather-backgrounds/rain-day.webp`.
ImageGen original: `exec-76d4ee59-c20e-44e4-b972-b9ca81334f9f.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same summer day vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Tawny mature summer grass heads, golden meadow and mature full green broadleaf foliage mixed with dark evergreen needles. Keep the tawny grass and deep fresh leaf color obvious at the bottom edge and the outer sides.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## rain-summer-night

Output: `web/weather-backgrounds/rain-summer-night.webp` (1920 × 1080, 220,508 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-summer-night.webp`, `web/weather-backgrounds/rain-night.webp`.
ImageGen original: `exec-c547d741-21b9-4ea5-a737-567655627c3f.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same summer night vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Tawny mature summer grass heads, golden meadow and mature full green broadleaf foliage mixed with dark evergreen needles. Keep the tawny grass and deep fresh leaf color obvious at the bottom edge and the outer sides.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## rain-fall-day

Output: `web/weather-backgrounds/rain-fall-day.webp` (1920 × 1080, 299,510 bytes, WebP quality 78).
References in order: `web/weather-backgrounds/clear-fall-day.webp`, `web/weather-backgrounds/rain-day.webp`.
ImageGen original: `exec-df04b9fe-48d2-4a8f-b8f2-ed52d57201f5.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same fall day vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Copper, orange and russet deciduous foliage framing the sides, and a carpet of saturated copper maple litter mixed with amber grass across the very bottom. Keep some burnt-orange leaves in both the upper corners and bottom band for a strong autumn cue.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## rain-fall-night

Output: `web/weather-backgrounds/rain-fall-night.webp` (1920 × 1080, 276,350 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-fall-night.webp`, `web/weather-backgrounds/rain-night.webp`.
ImageGen original: `exec-18367084-c5da-4067-b50f-10baf31cc1c2.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same fall night vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Copper, orange and russet deciduous foliage framing the sides, and a carpet of saturated copper maple litter mixed with amber grass across the very bottom. Keep some burnt-orange leaves in both the upper corners and bottom band for a strong autumn cue.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## rain-winter-day

Output: `web/weather-backgrounds/rain-winter-day.webp` (1920 × 1080, 298,628 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-winter-day.webp`, `web/weather-backgrounds/rain-day.webp`.
ImageGen original: `exec-190e24f1-d6ae-425b-a1a5-48aa0eec0591.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same winter day vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Bare and clearly visible deciduous branches framing the outside edges and reaching slightly into the upper corners. Gray-brown dormant winter grasses and visible bare shrubs at the very bottom, against the evergreen ridge.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## rain-winter-night

Output: `web/weather-backgrounds/rain-winter-night.webp` (1920 × 1080, 297,064 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-winter-night.webp`, `web/weather-backgrounds/rain-night.webp`.
ImageGen original: `exec-3d8ff317-5861-4119-a4bd-e6800a7e7fe7.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same winter night vista during steady rain. Replace the clear sky with textured dark slate clouds and a naturally continuous field of long, thin, high-contrast slanting rainfall streaks, especially across the TOP 15% and bottom 20%. Fine bright linear streaks should read immediately as liquid rain, with tiny sprays and circular ripples in shallow puddles among shiny wet leaves and grasses along the entire lower edge. No lightning, flurries, fog layer, ice, frost or snowfall. Season cues: Bare and clearly visible deciduous branches framing the outside edges and reaching slightly into the upper corners. Gray-brown dormant winter grasses and visible bare shrubs at the very bottom, against the evergreen ridge.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## snow-spring-day

Output: `web/weather-backgrounds/snow-spring-day.webp` (1920 × 1080, 274,174 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-spring-day.webp`, `web/weather-backgrounds/snow-day.webp`.
ImageGen original: `exec-e4dc34b3-eedb-4254-b951-29c9b154037f.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same spring day vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: A brief wet spring snowfall with uneven white deposits on the grass and evergreen branches. Fresh green shoots, scattered blue wildflowers and pale blossoms remain visibly mixed with the shallow deposits along the bottom and outer edges.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## snow-spring-night

Output: `web/weather-backgrounds/snow-spring-night.webp` (1920 × 1080, 264,582 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-spring-night.webp`, `web/weather-backgrounds/snow-night.webp`.
ImageGen original: `exec-5cd4141f-92a9-4aa3-86ad-8d92cb9d5f2a.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same spring night vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: A brief wet spring snowfall with uneven white deposits on the grass and evergreen branches. Fresh green shoots, scattered blue wildflowers and pale blossoms remain visibly mixed with the shallow deposits along the bottom and outer edges.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## snow-summer-day

Output: `web/weather-backgrounds/snow-summer-day.webp` (1920 × 1080, 247,600 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-summer-day.webp`, `web/weather-backgrounds/snow-day.webp`.
ImageGen original: `exec-b0126a7e-48c3-4606-8e7a-884dc68eb336.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same summer day vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: A short high-country summer snow flurry. Tiny shallow patches of freshly settled white snow in the foreground interspersed with extensive tawny mature gold grasses. Keep mature green broadleaf foliage and dark Douglas fir green visible. No deep snowpack, ice, hail, sleet or frost. Show unmistakable delicate white flakes suspended at several depths for a recognizable snow scene.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## snow-summer-night

Output: `web/weather-backgrounds/snow-summer-night.webp` (1920 × 1080, 160,850 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-summer-night.webp`, `web/weather-backgrounds/snow-night.webp`.
ImageGen original: `exec-d70065c7-2651-465b-863f-fc82ccde5bad.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same summer night vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: A short high-country summer snow flurry. Tiny shallow patches of freshly settled white snow in the foreground interspersed with extensive tawny mature gold grasses. Keep mature green broadleaf foliage and dark Douglas fir green visible. No deep snowpack, ice, hail, sleet or frost. Show unmistakable delicate white flakes suspended at several depths for a recognizable snow scene.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## snow-fall-day

Output: `web/weather-backgrounds/snow-fall-day.webp` (1920 × 1080, 311,896 bytes, WebP quality 78).
References in order: `web/weather-backgrounds/clear-fall-day.webp`, `web/weather-backgrounds/snow-day.webp`.
ImageGen original: `exec-42014def-6bad-42b6-a982-00d7de814faf.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same fall day vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: Thin new snow deposited on parts of the meadow, copper-red deciduous branches and richly colored leaf litter. Put real visible red and copper fallen leaves amid white snow at the bottom and leaf clusters along outer sides. Snow is obvious while fall remains distinctive.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## snow-fall-night

Output: `web/weather-backgrounds/snow-fall-night.webp` (1920 × 1080, 263,638 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-fall-night.webp`, `web/weather-backgrounds/snow-night.webp`.
ImageGen original: `exec-f0892bb5-c552-4d8a-baca-80db4290fa18.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same fall night vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: Thin new snow deposited on parts of the meadow, copper-red deciduous branches and richly colored leaf litter. Put real visible red and copper fallen leaves amid white snow at the bottom and leaf clusters along outer sides. Snow is obvious while fall remains distinctive.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## snow-winter-day

Output: `web/weather-backgrounds/snow-winter-day.webp` (1920 × 1080, 278,768 bytes, WebP quality 78).
References in order: `web/weather-backgrounds/clear-winter-day.webp`, `web/weather-backgrounds/snow-day.webp`.
ImageGen original: `exec-eebb19a1-d352-4068-b668-a02327a8cdd5.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same winter day vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: Thick continuous fresh white snow blankets the meadow across the entire bottom. Snow-capped evergreen branches and bare deciduous branches frame the sides and reach into upper corners. Subtle exposed dry stalks and shrubs for foreground depth.
Daylight: diffuse natural daylight through precipitation clouds, with clearly visible foreground details. The blue sky and direct sun of image 1 should be fully covered.
```

## snow-winter-night

Output: `web/weather-backgrounds/snow-winter-night.webp` (1920 × 1080, 294,176 bytes, WebP quality 82).
References in order: `web/weather-backgrounds/clear-winter-night.webp`, `web/weather-backgrounds/snow-night.webp`.
ImageGen original: `exec-70d73211-21a7-4a1a-a60a-6d1577e35f8a.png`.

```text
Use case: lighting-weather.
Asset type: 1920 × 1080 landscape photograph for a weather kiosk, opaque, 16:9.
Input image roles: image 1 is the exact season and time composition reference and edit target. Preserve its perspective, horizon height, PNW evergreen ridge, open meadow, edge vegetation and recognizably matched time of day. Image 2 illustrates precipitation from the same kiosk, with weather and atmosphere as reference only. Rebuild the weather naturally in image 1 rather than copying image 2 scenery.
Framing: the central region is behind large opaque camera panels. The weather must be recognizable in the exposed TOP 15% and bottom 20%, extending all the way to the frame edges. Keep the top-left relatively calm and legible under a dark UI overlay. Keep foreground seasonal details large enough to remain apparent after darkening.
Render: realistic Pacific Northwest landscape photograph with natural detail and depth. Single still, no text, no interface, no people, wildlife, buildings or artificial lights.
Primary request: photograph the same winter night vista during active snowfall. Fill the TOP 15% and bottom 20% with obvious separate opaque white snowflakes at several depths, sharply defined soft white flecks with some irregular six-point flake detail. Snowflakes are discrete and slow-looking, not long thin rain streaks or tiny star points. Use softly textured snowy overcast, an airy composition and clearly accumulated snow in the foreground. No rain, ice pellets, lightning or fog. Season cues: Thick continuous fresh white snow blankets the meadow across the entire bottom. Snow-capped evergreen branches and bare deciduous branches frame the sides and reach into upper corners. Subtle exposed dry stalks and shrubs for foreground depth.
Night: readable navy/slate sky with silvery moonlight filtered through precipitation clouds, with dim but legible seasonal colors and foreground texture. Hide the moon disc and stars behind clouds. Preserve blue nighttime exposure rather than daylight, black silhouettes or urban illumination.
```

## Fog and thunderstorms

Generated using separate built-in ImageGen calls with the corresponding clear seasonal still as the edit target. The assets use the same landscape perspective and expose weather and seasonal cues around the camera panels. The original PNGs were prepared as 1920 x 1080 WebP stills using Lanczos resizing and WebP encoding.

### fog-spring-day

Reference: `web/weather-backgrounds/clear-spring-day.webp`. Built-in ImageGen original: `exec-91242ab9-c478-46de-8fa2-fff7a2aaeb24.png`. Output: `web/weather-backgrounds/fog-spring-day.webp` (1920 x 1080, 113,298 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: spring fog during day in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Fresh green open meadow, soft violet wildflowers and pale blossoms, split leafy small branches. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-spring-night

Reference: `web/weather-backgrounds/clear-spring-night.webp`. Built-in ImageGen original: `exec-4a9be3ed-9c82-4871-9701-d1a9fb38ccdf.png`. Output: `web/weather-backgrounds/fog-spring-night.webp` (1920 x 1080, 94,304 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: spring fog during night in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Fresh green open meadow, soft violet wildflowers and pale blossoms, split leafy small branches. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-summer-day

Reference: `web/weather-backgrounds/clear-summer-day.webp`. Built-in ImageGen original: `exec-9b8e5a28-70d5-42ee-b117-18ff648a73b5.png`. Output: `web/weather-backgrounds/fog-summer-day.webp` (1920 x 1080, 112,440 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: summer fog during day in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Dry honey-gold grasses filling the bottom edge with deep evergreen conifers and a few tiny seedheads. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-summer-night

Reference: `web/weather-backgrounds/clear-summer-night.webp`. Built-in ImageGen original: `exec-60039413-f276-415b-af06-37e3ba6f7e6d.png`. Output: `web/weather-backgrounds/fog-summer-night.webp` (1920 x 1080, 71,896 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: summer fog during night in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Dry honey-gold grasses filling the bottom edge with deep evergreen conifers and a few tiny seedheads. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-fall-day

Reference: `web/weather-backgrounds/clear-fall-day.webp`. Built-in ImageGen original: `exec-c1105d15-6355-4d72-bd3b-8eb92c1c5eb9.png`. Output: `web/weather-backgrounds/fog-fall-day.webp` (1920 x 1080, 229,956 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: fall fog during day in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Copper and scarlet maple foliage at both outside edges and russet fallen leaves intermingled in the bottom edge meadow. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-fall-night

Reference: `web/weather-backgrounds/clear-fall-night.webp`. Built-in ImageGen original: `exec-d8baabbf-e3d4-42ef-9f2b-b2665427cc36.png`. Output: `web/weather-backgrounds/fog-fall-night.webp` (1920 x 1080, 117,656 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: fall fog during night in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Copper and scarlet maple foliage at both outside edges and russet fallen leaves intermingled in the bottom edge meadow. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-winter-day

Reference: `web/weather-backgrounds/clear-winter-day.webp`. Built-in ImageGen original: `exec-25b16f07-9975-4ce5-8fd8-91361754a2f5.png`. Output: `web/weather-backgrounds/fog-winter-day.webp` (1920 x 1080, 230,214 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: winter fog during day in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Leafless twigs on both sides and across the very top edges, tawny dormant meadow grass below, evergreen foliage at the rear. No snow coverage or frost. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### fog-winter-night

Reference: `web/weather-backgrounds/clear-winter-night.webp`. Built-in ImageGen original: `exec-a7d84c38-bb83-4e69-81a1-e9a17a5f479e.png`. Output: `web/weather-backgrounds/fog-winter-night.webp` (1920 x 1080, 159,878 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: winter fog during night in the Pacific Northwest. Render a visibly fog-bound scene. Make the very top 15% a low-contrast soft vaporous mass of pearl gray or soot-blue very diffuse sky, with no delineated high clouds or distinct celestial objects. Clearly identifiable low fingers of ground fog weave between the deep wooded ridge and meadow; softened and nearly disappearing distant trees in several layers under fog, moist medium-contrast near leaves along the frame edges, wisps within the bottom 20% among the grasses; relative distance and clear nearby vegetation should reveal the fog. No rain streaks, snow, or lightning.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Leafless twigs on both sides and across the very top edges, tawny dormant meadow grass below, evergreen foliage at the rear. No snow coverage or frost. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-spring-day

Reference: `web/weather-backgrounds/clear-spring-day.webp`. Built-in ImageGen original: `exec-8321525d-552b-418a-bf93-b4259c4b75d2.png`. Output: `web/weather-backgrounds/storm-spring-day.webp` (1920 x 1080, 202,270 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: spring storm during day in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Fresh green open meadow, soft violet wildflowers and pale blossoms, split leafy small branches. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-spring-night

Reference: `web/weather-backgrounds/clear-spring-night.webp`. Built-in ImageGen original: `exec-48da452a-50b3-4680-a8c4-95bd37c57833.png`. Output: `web/weather-backgrounds/storm-spring-night.webp` (1920 x 1080, 128,172 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: spring storm during night in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Fresh green open meadow, soft violet wildflowers and pale blossoms, split leafy small branches. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-summer-day

Reference: `web/weather-backgrounds/clear-summer-day.webp`. Built-in ImageGen original: `exec-940b2189-02dc-43f4-bba4-88f6f6243ed7.png`. Output: `web/weather-backgrounds/storm-summer-day.webp` (1920 x 1080, 161,344 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: summer storm during day in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Dry honey-gold grasses filling the bottom edge with deep evergreen conifers and a few tiny seedheads. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-summer-night

Reference: `web/weather-backgrounds/clear-summer-night.webp`. Built-in ImageGen original: `exec-16ee7ad4-c694-41a1-8d12-adf1835302e0.png`. Output: `web/weather-backgrounds/storm-summer-night.webp` (1920 x 1080, 118,432 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: summer storm during night in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Dry honey-gold grasses filling the bottom edge with deep evergreen conifers and a few tiny seedheads. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-fall-day

Reference: `web/weather-backgrounds/clear-fall-day.webp`. Built-in ImageGen original: `exec-f585c786-a48f-46d4-ac61-afa65ee006cd.png`. Output: `web/weather-backgrounds/storm-fall-day.webp` (1920 x 1080, 258,782 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: fall storm during day in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Copper and scarlet maple foliage at both outside edges and russet fallen leaves intermingled in the bottom edge meadow. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-fall-night

Reference: `web/weather-backgrounds/clear-fall-night.webp`. Built-in ImageGen original: `exec-3b228c35-2e0f-4b15-976b-c68202372837.png`. Output: `web/weather-backgrounds/storm-fall-night.webp` (1920 x 1080, 158,098 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: fall storm during night in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Copper and scarlet maple foliage at both outside edges and russet fallen leaves intermingled in the bottom edge meadow. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-winter-day

Reference: `web/weather-backgrounds/clear-winter-day.webp`. Built-in ImageGen original: `exec-39cbd51d-eb20-4ff4-a2b3-b69922c1cc6e.png`. Output: `web/weather-backgrounds/storm-winter-day.webp` (1920 x 1080, 251,502 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended day exposure rather than mimicking the original clear sky.
Primary request: winter storm during day in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine daytime, enough diffused luminance to read as daytime even in thick atmosphere, no golden hour or blue-sky sun.
Season details: Leafless twigs on both sides and across the very top edges, tawny dormant meadow grass below, evergreen foliage at the rear. No snow coverage or frost. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

### storm-winter-night

Reference: `web/weather-backgrounds/clear-winter-night.webp`. Built-in ImageGen original: `exec-f2d89582-5a15-4cd2-b488-c99f16158a9b.png`. Output: `web/weather-backgrounds/storm-winter-night.webp` (1920 x 1080, 186,984 bytes, WebP quality 84).

```text
Use case: lighting-weather
Asset type: 1920 × 1080 opaque 16:9 realistic photographic background for a kiosk.
Input image role: reference and edit target for its precise landscape, season, and viewpoint. Preserve the deep evergreen ridgeline with the horizon around the lower quarter, middle-distance trees, meadow covering the bottom edge, and the existing scene geometry. Match the intended night exposure rather than mimicking the original clear sky.
Primary request: winter storm during night in the Pacific Northwest. Render a clearly recognizable active thunderstorm. Dark charcoal/navy and muted violet convoluted cumulonimbus storm ceiling spans all of the top 15%, with one narrow naturally branched lightning discharge starting in the upper right at about x74% and y3%, visible along the top band before it fades further down. Keep the extreme corners relatively lower contrast for white interface type. Far streak of muted slanted rain and wet windblown foliage and grass in the lower edge; realistic thunderstorm lighting, not dramatic fantasy, no moon, stars, rainbow, or flooding.
Lighting: Genuine nighttime with darker slate/navy exposure and restrained natural dim cool light. Brighten nearby foreground vegetation enough to retain realistic texture and season color amid the dark; no direct moon disc, stars, city lights or halos.
Season details: Leafless twigs on both sides and across the very top edges, tawny dormant meadow grass below, evergreen foliage at the rear. No snow coverage or frost. Keep them visible near both outer edges and in the lowest 15% of the photograph.
Composition: Three large panels cover the middle of the frame in use. Place the most recognizable weather cue in the exposed upper 15%, and seasonal depth, colors, and light in the exposed sides and bottom 20%. Keep the upper-left reasonably calm and darker than white for foreground legibility. Preserve broad, natural scenery in the full frame. No text, marks, logos, interface, buildings, people, or artificial lights.
```

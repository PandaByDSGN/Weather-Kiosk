# Full-screen weather background artwork

Generated on November 12, 2026 with the built-in ImageGen tool. Each of the 14 condition/time-of-day assets used a separate generation call. No CLI/API fallback was used.

These are illustrative generated weather photographs, not live camera views or evidence of weather at a particular place. The application selects an illustration using an independently sourced, timestamped PDX weather observation.

The deliverables live in `web/weather-backgrounds/`. All 14 are opaque RGB, single-frame WebPs at **1920 × 1080**. Their combined size is **2,108,902 bytes**; the largest is **322,802 bytes**. Only the selected still is loaded by the kiosk. Original generated PNGs remain in the local ImageGen output directory, separate from project runtime assets.

Export uses Lanczos fitting/resizing to 1920 × 1080 and WebP compression with method 6, quality 82 except snow-night at quality 80. This is export sizing and compression only; all scene content comes from ImageGen. The original narrow header images in `web/weather-scenes/` remain intact.

The photographs deliberately place clear weather cues in the top 15 percent and bottom 20 percent: those areas remain visible around the opaque camera panels. The day/night pairs use stronger blue, gray, white, wet slate, and storm-violet palettes so conditions are distinguishable from across the room. Bright day scenes require the application's dark text gradients for legibility.

## Deliverables

| Asset | Bytes | WebP quality |
| --- | ---: | ---: |
| [clear-day](../web/weather-backgrounds/clear-day.webp) | 184,246 | 82 |
| [clear-night](../web/weather-backgrounds/clear-night.webp) | 106,714 | 82 |
| [partly-cloudy-day](../web/weather-backgrounds/partly-cloudy-day.webp) | 184,606 | 82 |
| [partly-cloudy-night](../web/weather-backgrounds/partly-cloudy-night.webp) | 116,790 | 82 |
| [cloudy-day](../web/weather-backgrounds/cloudy-day.webp) | 56,624 | 82 |
| [cloudy-night](../web/weather-backgrounds/cloudy-night.webp) | 35,452 | 82 |
| [rain-day](../web/weather-backgrounds/rain-day.webp) | 236,458 | 82 |
| [rain-night](../web/weather-backgrounds/rain-night.webp) | 224,452 | 82 |
| [snow-day](../web/weather-backgrounds/snow-day.webp) | 283,814 | 82 |
| [snow-night](../web/weather-backgrounds/snow-night.webp) | 322,802 | 80 |
| [fog-day](../web/weather-backgrounds/fog-day.webp) | 26,358 | 82 |
| [fog-night](../web/weather-backgrounds/fog-night.webp) | 19,604 | 82 |
| [storm-day](../web/weather-backgrounds/storm-day.webp) | 153,884 | 82 |
| [storm-night](../web/weather-backgrounds/storm-night.webp) | 157,098 | 82 |

## Exact prompt set

Each call's exact prompt is the shared prompt below followed immediately by that asset's variant prompt. The selected original filename is listed for local traceability.

### Shared prompt

```text
Use case: photorealistic-natural.
Asset type: a static full-screen 16:9 background photograph for a Portland weather kiosk, final 1920 by 1080 pixels.
Scene/backdrop: a wide Pacific Northwest Oregon landscape with a low distant evergreen ridge and an open foreground, sky dominant. Realistic editorial landscape photography with natural textures and pronounced readable weather.
Composition/framing: full landscape 16:9, not a narrow banner. The middle of the photograph will be covered by opaque camera panels; the sky across the TOP 15 PERCENT and ground/atmosphere across the BOTTOM 20 PERCENT remain visible. Make the weather immediately unmistakable in BOTH these visible bands. Keep the upper-left sky composition calm enough for a white condition title. Do not put the only weather cue in the center. Allow broad simple shapes, low detail in center, weather atmosphere spanning the whole frame.
Constraints: one continuous realistic photograph, no words, no logos, no watermark, no interface, no borders, no collage, no people, no vehicles, no buildings. Strong differentiation among weather types; avoid a uniformly dark green grade.
```

### clear-day

Output: `web/weather-backgrounds/clear-day.webp`

Selected original: `exec-3d86153a-54b0-463f-b93c-d52e23c13297.png`

```text
Primary request: unmistakably CLEAR SUNNY DAY. Rich azure blue sky with absolutely no clouds; bright warm sun glow near x72%,y7%, clearly within the visible top band. Sunlit fresh green evergreen ridge, warm golden highlights on simple meadow foreground visible at the bottom. Clean high visibility. Distinct palette of saturated natural blue sky, warm sunlight, fresh meadow green.
```

### clear-night

Output: `web/weather-backgrounds/clear-night.webp`

Selected original: `exec-6cfa7bd1-39cf-4c8a-b5f7-2cddd55027e1.png`

```text
Primary request: unmistakably CLEAR NIGHT. Deep cobalt and navy cloudless sky with a visible crescent moon near x72%,y7% and a modest scattering of stars across the visible top band. Cool moonlit evergreen ridge and blue-silver moonlit meadow foreground, dark but readable rather than black. Distinct clear-night blue palette; no clouds, no rain, no snow.
```

### partly-cloudy-day

Output: `web/weather-backgrounds/partly-cloudy-day.webp`

Selected original: `exec-ddaeca8b-aed7-4348-aa3f-2c174107799c.png`

```text
Primary request: unmistakably PARTLY CLOUDY DAY. A strong blue sky interrupted by large brilliant white fair-weather cumulus cloud masses ACROSS the top edge and visible top 15%, with generous clearly blue gaps. Dappled warm sunlight over evergreen ridge and meadow foreground, patches of sunshine visible at bottom. Bright natural blue and white palette, no rain or storm.
```

### partly-cloudy-night

Output: `web/weather-backgrounds/partly-cloudy-night.webp`

Selected original: `exec-37a4f486-00a3-44a5-87fa-167cea4c8f41.png`

```text
Primary request: unmistakably PARTLY CLOUDY NIGHT. Deep blue sky with large distinct silver moonlit cumulus clouds ACROSS the top edge and visible top 15%, generous clear navy gaps and a partial crescent moon near x72%,y7%. Moonlight and shadow across evergreen ridge and cool meadow foreground. Readable silver-and-navy palette, no rain.
```

### cloudy-day

Output: `web/weather-backgrounds/cloudy-day.webp`

Selected original: `exec-5e0e1398-8138-4864-95bc-0fea4b8efa2c.png`

```text
Primary request: unmistakably FULLY OVERCAST CLOUDY DAY. Thick continuous textured gray cloud ceiling extending all the way to the top edge, no blue sky and no direct sun. Soft cool gray daylight on muted evergreen ridge and calm foreground meadow, visible texture in clouds in the top band and soft gray-green foreground at bottom. No visible falling rain, snow, or fog. Dense neutral cool-gray palette clearly distinct from blue partly-cloudy sky.
```

### cloudy-night

Output: `web/weather-backgrounds/cloudy-night.webp`

Selected original: `exec-3e112a3c-d256-4392-8596-8599a98e7fb8.png`

```text
Primary request: unmistakably FULLY OVERCAST CLOUDY NIGHT. Continuous dense slate-gray cloud ceiling extending all the way to the top edge, no clear-sky gaps, no moon, no stars. Broad soft bluish nighttime ambient light makes heavy clouds visibly readable in the top band. Low evergreen ridge, subdued dark slate meadow foreground visible at bottom. No rain or fog. Graphite and desaturated blue-gray palette, not solid black.
```

### rain-day

Output: `web/weather-backgrounds/rain-day.webp`

Selected original: `exec-adb9760a-03d9-4fd9-b963-2136ab427647.png`

```text
Primary request: unmistakably RAINING IN DAYLIGHT. Numerous large clearly visible slanted rain streaks span the ENTIRE frame including the TOP 15% and BOTTOM 20%; some close-lens raindrops are crisp enough to recognize at a glance. Heavy slate-blue rain clouds reach top edge, wet evergreen ridge, visibly wet foreground meadow and shallow reflective puddles along the bottom band with circular raindrop ripples. Steel-blue and wet gray palette. No sun, no lightning, no snow.
```

### rain-night

Output: `web/weather-backgrounds/rain-night.webp`

Selected original: `exec-94857076-750b-4ec9-8c27-39635e721496.png`

```text
Primary request: unmistakably RAINING AT NIGHT. Numerous bright silvery diagonal rain streaks span the ENTIRE navy-blue frame including TOP 15% and BOTTOM 20%, strongly illuminated by soft off-camera ambient light, with a few realistic near-lens raindrops. Heavy navy storm-free rain clouds reach top edge; dark wet evergreen ridge, blue-silver wet foreground and reflective puddles with ripples visible at bottom. Rain must be readable, not lost in blackness. No lightning, no snow.
```

### snow-day

Output: `web/weather-backgrounds/snow-day.webp`

Selected original: `exec-8b1a0d7b-fb27-4563-8175-9a66563fd743.png`

```text
Primary request: unmistakably SNOWING IN DAYLIGHT. Large bright white snowflakes of varied sizes fall across the ENTIRE scene, clearly present within TOP 15% against a cool blue-gray sky and within BOTTOM 20%. Evergreen ridge branches are heavily snow-covered; foreground is a broad clean WHITE blanket of snow visible all along bottom band. Soft cold daytime light, white and icy pale blue palette. The snow covering the foreground should instantly distinguish this scene from rain or fog.
```

### snow-night

Output: `web/weather-backgrounds/snow-night.webp`

Selected original: `exec-18070221-38f7-4ccb-b395-74dada64871c.png`

```text
Primary request: unmistakably SNOWING AT NIGHT. Large luminous white snowflakes of varied sizes across the ENTIRE scene, visible in TOP 15% against deep indigo sky and in BOTTOM 20%. Evergreen ridge branches heavily snow-covered; foreground broad bright blue-white snow blanket reflecting ambient moonlight, visible across bottom edge. No moon disk necessary; flakes and white snowy ground must be instantly legible, no near-black result. Midnight indigo and luminous blue-white palette, no rain.
```

### fog-day

Output: `web/weather-backgrounds/fog-day.webp`

Selected original: `exec-14bd06db-d907-4ffa-a6ed-b9c4b6b11810.png`

```text
Primary request: unmistakably DENSE FOG IN DAYLIGHT. White and pale pearl-gray fog fills the full scene including the TOP 15%, obscuring the sky and fading the low evergreen ridge into ghostly soft layers. Bottom foreground meadow also disappears into rolling low white mist, with soft dewy silvery grass barely visible. Very low visibility, diffuse daylight, pale milky gray-white palette; no clear clouds with edges, no sun, no falling rain, no snowflakes, no snow cover.
```

### fog-night

Output: `web/weather-backgrounds/fog-night.webp`

Selected original: `exec-e3d4382a-4499-4aa9-9608-99e0b5140c4a.png`

```text
Primary request: unmistakably DENSE FOG AT NIGHT. Thick luminous blue-gray fog fills the full scene including the TOP 15%, sky almost featureless and soft, ridge silhouettes fading into ghostly horizontal mist layers. Bottom foreground dark meadow also disappears into rolling silver-blue ground fog, barely visible soft grass. Readable moonlit haze without a visible moon or stars. Desaturated silver-blue and smoky midnight gray palette, no falling rain, no snowflakes, no snow cover.
```

### storm-day

Output: `web/weather-backgrounds/storm-day.webp`

Selected original: `exec-78b3e1f7-18cf-4287-a9a6-28a63065c07d.png`

```text
Primary request: unmistakably THUNDERSTORM IN DAYLIGHT. Dramatic towering dense charcoal and violet-gray thunderclouds extend all the way to the top edge. A small natural bright branching lightning bolt starts in the UPPER RIGHT QUARTER at y3% and continues downward near x78%, ensuring part of it is in the visible top band. Sweeping diagonal rain across the whole frame and visibly storm-wet foreground with windblown grass and puddles along the bottom. Intense dark violet/slate palette with a faint warm storm horizon. Realistic weather photograph, not fantasy or disaster.
```

### storm-night

Output: `web/weather-backgrounds/storm-night.webp`

Selected original: `exec-b9301ab5-f4c1-4f45-9d74-b9b4238d8fb8.png`

```text
Primary request: unmistakably THUNDERSTORM AT NIGHT. Deep purple-navy dense thunderclouds extend to the top edge, dramatically illuminated by a bright natural branching lightning bolt near x78%, starting at y3% so the bolt and violet-white cloud glow remain obvious in TOP 15%. Diagonal wind-driven rain spans entire frame. Low evergreen ridge and reflective puddles, windblown grass, violet-white reflections visible along BOTTOM 20%. Strong readable violet and blue-black palette, realistic photograph, no fantasy or disaster.
```


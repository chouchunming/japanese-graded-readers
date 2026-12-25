# Batch 0001 visual style bible

## Intent

The images are original adult lifestyle editorial illustrations for complete Japanese beginners.
They should feel warm, quiet and contemporary without becoming childish, photorealistic, or tied
to an identifiable artist or existing graded-reader series.

## Fixed visual language

- Soft natural colors: warm ivory, pale oak, muted navy, moss green, blue-gray and restrained red.
- Subtle paper grain, clean edges and modest line variation; no glossy 3D finish.
- Mature simplified adult proportions: roughly seven heads tall, natural shoulders and hands.
- Eye-level or gently elevated camera; one readable action per scene; limited background clutter.
- Lighting follows the location record. Weather and time may change only when the story says so.
- Use approved character and location reference images in every applicable generation.

## Composition and comprehension

- Canvas is 16:9. Scene masters must be at least 1920×1080 after approved upscaling or crop.
- Keep the main face, hand action and comprehension object above the lower 20% subtitle-safe area.
- The picture must make the line understandable without relying on translation or tiny text.
- Keep recurring room geometry, clothing, carried objects, weather direction and object counts stable.
- Use medium-wide views for action/location, medium views for object exchange, and close-ups only when
  the object itself is the learning anchor.

## Prompt prefix

> Original warm Japanese lifestyle editorial illustration, soft natural palette, subtle paper
> grain, mature simplified adult proportions, clear readable action, 16:9 composition, key subject
> above the lower subtitle-safe area.

Every scene-specific continuation names the exact visible action, comprehension cues, camera
distance, continuity IDs and approved reference images.

## Always avoid

- Childlike or chibi proportions, anime franchise cues, copied layouts or living-artist imitation.
- Extra fingers or limbs, fused hands, implausible object grips, duplicate people or drifting faces.
- Logos, trademarks, brand-specific packaging, watermarks and decorative text.
- Dense signage or phone screens. Only story-critical numerals or a specifically approved short word
  may appear, and the picture must remain understandable if that text is imperfect.
- Key objects or faces in the bottom 20%, severe crops, Dutch angles and cinematic darkness.

## Review gates

Inspect every full-resolution image, not just a filename. Confirm character identity, clothing,
location geometry, visible meaning, object count, anatomy, forbidden text, 16:9 framing and subtitle
safe area. A different hash at an already registered logical path is a collision, never an overwrite.
Apply the [living illustration review checklist](illustration-review-checklist.md) to every scene
and its rendered frames. Record each newly discovered defect category and its acceptance criteria
in the checklist during the same review, then recheck relevant images in the current batch.

### Body placement and occlusion

- During prompt writing, specify where the character stands or sits and which foreground object, if
  any, naturally covers part of their body. Keep hands, feet, or other body parts that explain the
  action visible within the intended framing.
- At full resolution, trace the visible outline of every person, including people in the background.
  Check ankles, feet, wrists, hands, and lower bodies where they meet floors, stairs, platforms,
  counters, furniture, door frames, luggage, and other objects. Reject limbs or torsos that
  disappear into a surface, end abruptly inside the frame, or appear through a solid object.
  Intentional close-ups and foreground occlusion are acceptable when the pose and depth remain
  physically plausible and the main action stays readable.
- Check the resulting video frames wherever each illustration appears, including the guided and
  listening passes and any cover or vocabulary crops. Verify that the framing and text overlays
  preserve the main action and that the visible outline still reads naturally. Repair or regenerate
  failed images, or adjust the framing if the issue comes from the render, then check the new image
  and its rendered frames before release.

Use scenes 2, 4, and 6 of Level 0A reader 0187 as regression examples. In `s02` and `s06`, the
paving appears to cut across the character's coat and lower body. In `s04`, check where the torso
meets the stone counter and whether the counter clearly sits in front of the character. See the
[storyboard](../../books/level-0a/batch-0019/0187-kouban-kouban-e-ikimashou/storyboard.yaml).

# Books 0001, 0011, and 0013 v9 visual corrections

Status: owner-approved design, pending written-spec review before implementation.

## Goal

Create new immutable v9 local prepublication editions for books 0001, 0011,
and 0013 that correct four owner-reported visual-continuity or composition
defects without changing the story, Japanese text, romanization, Traditional
Chinese subtitles, narration cast, pacing, or existing v7/v8 artifacts.

YouTube mutations remain paused until the owner explicitly reports that the
upload quota has reset.

## Selected approach

The owner selected targeted image editing with whole-scene continuity. Each
problem illustration is edited from its current source and adjacent accepted
scenes are used only as continuity references. This preserves the established
character and editorial-illustration style while allowing the composition to
change enough to solve the actual defect.

Two alternatives were rejected:

- Canvas-only outpainting would retain the current framing too strongly and
  would not reliably repair the bus perspective.
- Redrawing complete scene sequences would provide more freedom but would
  create unnecessary character, prop, and color drift.

## Image corrections

### Book 0001, scene s02

The current s02 bed placement does not read as the same sleeping area shown
from s03 onward. Edit only s02 so that the bed occupies the established rear
right sleeping alcove, with its headboard against the same wall and a clear
walkway on the left. Preserve Mina, her white sleepwear, her seated drinking
action, morning light, kitchen, blue curtains, yellow cardigan, brown bag, and
the warm apartment palette. Do not add another bed, door, window, character,
or readable text.

Acceptance criteria:

- the room can be read as the same apartment layout used in s03-s07;
- Mina's body, hands, and drinking glass remain anatomically natural;
- the bed, kitchen, and circulation path do not overlap or contradict one
  another;
- no important content enters the subtitle-safe lower area.

### Book 0011, scenes s05 and s06

Edit both consecutive postbox scenes with a wider full-body composition. Mina
must have two complete, naturally posed legs and shoes, with visible ground
below the soles and additional lower-frame space for subtitles. Preserve her
mustard cardigan, dark trousers, brown shoulder bag, the single letter, the
same red postbox, covered shopping street, daylight, and action continuity.

In s05, Mina is taking the single letter from the bag and checking the slot.
In s06, the same letter is halfway through the same slot. Do not create extra
mail, extra limbs, cropped feet, readable signage, or a second postbox.

Acceptance criteria:

- both shoes and the complete outline of both legs are visible in both scenes;
- shoe soles remain above the subtitle-safe lower band with visible pavement
  below them;
- s05 and s06 depict the same Mina, bag, postbox, location, and letter;
- the hand-letter-slot interaction is physically plausible.

### Book 0013, scene s08

Replace the frontal, skewed boarding composition with a curbside three-quarter
view. The blue bus is stopped parallel and close to the curb, with its open
passenger door facing the pavement. Mina boards from the pavement with one
foot naturally on the first step and her weight supported by the handrail;
Yuki waits behind her on the pavement. Preserve the established blue bus,
blue stop sign and bench, clock, autumn afternoon palette, clothing, bags, and
the absence of readable route text or logos.

Acceptance criteria:

- the bus, curb, open door, steps, handrail, and both characters share one
  coherent perspective and scale;
- Mina is boarding from the pavement rather than the road and her pose is
  anatomically balanced;
- both characters have complete, unclipped bodies and natural hands and feet;
- important action remains above the subtitle-safe lower area.

## Asset handling

The current source images are immutable evidence and must not be overwritten.
Image edits use the built-in image editing path and are saved externally under
new versioned locations:

- generation originals: `.imagegen-originals/<book-id>/v9/`;
- normalized production images: `images/<book-id>/v9/<scene-id>.webp`.

Only the four affected `book.yaml` scene image references change among the
canonical learning-content inputs. Generated raster assets remain outside Git;
v9 manifests record their stable relative URIs, sizes, and SHA-256 hashes.
Existing v7/v8 media, images, manifests, subtitles, reports, bundles, and
inventories must remain byte-identical.

Every candidate is inspected at original resolution before it can enter a
media build. A rejected candidate remains unreferenced and cannot silently
replace an accepted asset.

## Immutable v9 support

The media and YouTube-bundle code gains explicit v9 support rather than
reusing a prior namespace.

- `MediaArtifactVersion` and relevant CLI allowlists include v9.
- v9 requires a schema-3 canonical book.
- v9 selects `manifest-v8.json` as predecessor when it exists; otherwise it
  selects `manifest-v7.json`. This gives books 0011 and 0013 a v8 predecessor
  and book 0001 its accepted v7 predecessor.
- The predecessor must use build-manifest schema 2 and match the same book ID,
  exact artifact version, and `final_qc_passed` state. Missing, substituted,
  or changed predecessor bytes fail before VOICEVOX or output creation.
- All audio, frames, subtitles, thumbnails, videos, QA reports, manifests,
  and bundles use the v9 namespace. A different hash at an existing v9 path is
  an immutable collision.
- Bundle construction supports v9 so corrected videos are upload-ready later.
  Each corrected book receives v9 title and description files copied from its
  already accepted public metadata; disclosure text must remain unchanged.
  The current workflow performs only credential-isolated dry runs.
- This local prepublication workflow does not modify catalog tracking. Book
  0001 remains `final_qc_passed` on `manifest-v7.json`; books 0011 and 0013
  remain `youtube_public` on their accepted `manifest-v8.json` files. A later
  owner-authorized publication and remote read-back step may advance each
  entry to its accepted v9 manifest.

The v9 implementation must include deletion-resistant tests for the schema,
book, version, predecessor, and final-state predicates so removing any one of
those checks fails the suite.

## Build and verification flow

1. Capture pre-change hashes and filesystem identities for all protected v7
   and v8 artifacts.
2. Edit and inspect the four new source illustrations non-destructively.
3. Update only the four scene image references in the three canonical books.
4. Implement v9 support test-first and run the code-quality, schema, batch
   validation, and export-drift gates.
5. Build books 0001, 0011, and 0013 sequentially with the pinned VOICEVOX Nemo
   engine and the approved narrator/character voice configuration.
6. Review full-resolution guided, listening, and vocabulary frame evidence,
   with special checks for the four corrected scenes and subtitle-safe space.
7. Validate video/audio streams, loudness, black frames, subtitles, manifest
   input/output hashes, predecessor lineage, and complete decode.
8. Stop the engine and prove exact immutable reuse without changing inode,
   size, modification time, or SHA-256 of the completed v9 namespaces.
9. Build exact eight-file v9 YouTube bundles and perform credential-isolated
   dry runs that report `remote_mutations: false` and create no receipts.
10. Rehash protected predecessor inventories and obtain a fresh independent
    review for each book before checkpointing it.

## Failure behavior

- An edit that changes character identity, clothing, props, story action, or
  subtitle-safe composition is rejected before build.
- A predecessor mismatch, protected-artifact drift, immutable collision,
  failed media gate, or failed visual review stops the affected book.
- A failure in one corrected book does not authorize changing another book's
  accepted artifacts.
- No upload, replacement, deletion, visibility change, or remote YouTube
  read-back occurs during this correction workflow.

## Out of scope

- Japanese content rewriting or professional language review;
- changes to voices, speed, music, pacing, subtitles, or learning sections;
- correction of any scene other than 0001 s02, 0011 s05/s06, and 0013 s08;
- YouTube publication before the owner explicitly resumes uploads;
- deletion or in-place replacement of any accepted historical artifact.

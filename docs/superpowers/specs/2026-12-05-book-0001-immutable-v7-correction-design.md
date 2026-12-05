# Book 0001 Immutable v7 Correction Design

Date: 2026-12-05

## Decision

Book `0001` will receive a new immutable `v7` media revision. Existing legacy,
v4, v5, and v6 manifests and external artifacts remain byte-for-byte
unchanged. The catalog will point to v7 only after a complete live build,
automated QA, original-resolution visual review, offline fast-reuse proof, and
independent review all pass.

The owner selected this approach after the v6 artifact review found that its
input snapshot omitted `src/jgr/alignment.py` and
`src/jgr/alignment_render.py`. The v6 pixels and media passed QA, but the
omission means v6 cannot be the final reproducible revision. The immutable
namespace contract correctly prevents amending v6 in place.

## Considered approaches

1. **Create v7 and preserve v6 — selected.** This keeps the audit history,
   makes the provenance correction explicit, and exercises the same collision
   protections used for earlier revisions.
2. **Stop at v6.** This would retain visually correct media but accept an
   incomplete reproducibility snapshot. It was rejected by the owner.
3. **Overwrite v6.** This would violate the project's immutable artifact
   contract and was rejected without implementation.

## Architecture

`MediaArtifactVersion` and the CLI gain `v7`. Both v6 and v7 require book
schema 3. V6 continues to supersede the exact tracked v5 manifest; v7
supersedes the exact tracked v6 manifest. Predecessor validation reads one
bytes buffer, validates the expected book, batch, final state, and artifact
version, and hashes that same buffer.

All artifact paths remain derived from the artifact version, so v7 writes only
to `audio/0001/v7/`, `video/0001/v7/`, `subtitles/v7/`, v7 frame and QA paths,
and `manifest-v7.json`. The v7 input snapshot includes the v6 predecessor and
both alignment source files in addition to the existing renderer, timeline,
voice, font, illustration, content, and build inputs.

No content, voice assignment, speed, cue order, duration contract, visual
layout, subtitle semantics, or encoding target changes. The same pinned Nemo
image is used:

`voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`

## Data and error flow

1. Validate schema 3 before any Nemo request.
2. Read and validate `manifest-v6.json` once, then bind its exact SHA-256 as
   `supersedes_manifest_sha256` and as an input snapshot entry.
3. Compute the complete v7 input snapshot, including both alignment modules.
4. If a v7 manifest already exists, permit reuse only when identity, lineage,
   inputs, namespace, inventory, hashes, QA, and canonical frame inspection all
   match. Any mismatch fails closed without engine calls or mutation.
5. Otherwise synthesize and render only book `0001`, validate all outputs, and
   install the v7 manifest last.

Existing v4, v5, and v6 artifacts are hashed before and after the live build.
Any difference aborts acceptance. Books `0002`–`0010` remain schema 2 and are
not rendered.

## Verification and acceptance

Source tests must prove v7 CLI acceptance, schema gating, exact v6 predecessor
binding, same-buffer predecessor validation and hashing, complete alignment
input tracking, v7-only paths, immutable collision behavior, and unchanged
v4/v5/v6 behavior.

The live gate independently verifies every manifest output's existence, size,
and SHA-256; 1920×1080 H.264/yuv420p video at 30 fps; AAC 48 kHz stereo;
faststart; loudness; duration; full decode; forbidden black intervals;
semantic frame and subtitle inventories; and all guided-story and vocabulary
prompt/reveal alignment states at original resolution. Nemo is then removed,
and an identical v7 command must reuse the immutable result offline without
changing any v7 byte.

The final documentation states that v6 is an immutable historical candidate
superseded by v7 because its source snapshot was incomplete. Owner hearing
approval remains pending. No YouTube upload occurs.


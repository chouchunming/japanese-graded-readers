# Post-batch visual correction queue

Status: captured from owner feedback; design and implementation are deferred until books 0014–0020 finish local production. YouTube mutations remain paused until the owner explicitly reports that the upload quota has reset.

## Owner-reported corrections

- Book 0013: the final illustration showing the character boarding the bus uses an unnatural viewing angle.
- Book 0011: the illustration where the character takes a letter from the bag crops the character's feet.
- Book 0011: the illustration where the character puts the letter into the mailbox crops the character's feet.
- Book 0001: the owner included this book in the post-batch correction request but did not yet identify a specific frame or defect. Inspect the current video after books 0014–0020 finish, then obtain or derive an exact correction target before implementation.

## Constraints

- Finish local production and prepublication verification for books 0014–0020 first.
- Do not overwrite immutable v8 artifacts. Any accepted correction must use a new immutable version and preserve predecessor hashes.
- Do not upload, replace, unlist, or otherwise mutate YouTube while uploads are paused.
- Before implementation, inspect the exact source illustrations and rendered frames, define the intended composition, and obtain owner approval for any ambiguous correction.

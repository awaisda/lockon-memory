"""The two test-time memory interventions of docs/protocol_robomme.md. Not used by the spike.

    python memory_intervention.py <robomme_policy_learning folder>

patches that checkout; the server then reads ROBOMME_MEMORY = masked | shuffled (unset: unchanged).
The anchors were copied through a web reader, not from a clone: patch() stops if one is not found.
"""

import sys
from pathlib import Path

import numpy as np


def shuffle_frames(img, state, mask, tokens_per_frame, seed):
    """Reorder the content of the real frames; slots keep their time embedding, padding stays put."""
    frames = len(mask) // tokens_per_frame
    real = np.flatnonzero(mask[::tokens_per_frame][:frames])
    order = np.arange(frames)
    order[real] = np.random.default_rng(seed).permutation(real)
    index = (order[:, None] * tokens_per_frame + np.arange(tokens_per_frame)).ravel()
    return img[index], state[index]


PATCHES = [
    # masked: drop the memory-dependent scale and shift, leaving a plain RMSNorm. static_mask cannot
    # do this in modulation mode (all False gives uniform attention over the memory, not no memory).
    ("src/mme_vla_suite/models/integration/history_gemma.py",
     "scale, shift = jnp.split(modulation, 2, axis=-1)",
     "scale, shift = jnp.split(modulation, 2, axis=-1)\n"
     "{i}if __import__('os').environ.get('ROBOMME_MEMORY') == 'masked':\n"
     "{i}    scale, shift = scale * 0, shift * 0"),
    ("src/mme_vla_suite/policies/policy.py",
     'inputs["static_image_emb"] = static_image_emb',
     "if __import__('os').environ.get('ROBOMME_MEMORY') == 'shuffled':\n"
     "{i}    from memory_intervention import shuffle_frames\n"
     "{i}    static_image_emb, static_state_emb = shuffle_frames(\n"
     "{i}        static_image_emb, static_state_emb, static_mask,\n"
     "{i}        self.config.token_per_image * self.mem_buffer.num_views, self.step_idx)\n"
     '{i}inputs["static_image_emb"] = static_image_emb'),
]


def patch(root):
    edits = []
    for file, anchor, new in PATCHES:
        path = Path(root) / file
        text = path.read_text(encoding="utf-8")
        if text.count(anchor) != 1:
            raise SystemExit(f"{file}: expected the anchor once, found {text.count(anchor)}: {anchor}")
        line = text[:text.index(anchor)].rsplit("\n", 1)[-1]
        edits.append((path, text.replace(anchor, new.replace("{i}", line))))
    for path, text in edits:  # write only after every anchor matched
        path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    patch(sys.argv[1])
    print("patched; put this folder on PYTHONPATH for the server")

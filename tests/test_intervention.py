"""The shuffle and the patcher, without the RoboMME code (not available on this machine)."""

import importlib.util

import numpy as np
import pytest

from lockon_memory.eval.run import ROOT

spec = importlib.util.spec_from_file_location("intervention", ROOT / "kaggle" / "memory_intervention.py")
intervention = importlib.util.module_from_spec(spec)
spec.loader.exec_module(intervention)


def test_shuffle_moves_whole_frames_and_leaves_padding():
    img = np.arange(12).reshape(12, 1)  # 6 frames of 2 tokens, the last 2 are padding
    mask = np.repeat([True, True, True, True, False, False], 2)
    out, state = intervention.shuffle_frames(img, img * 10, mask, 2, seed=0)
    frames = out.reshape(6, 2)
    assert (frames[:, 1] == frames[:, 0] + 1).all()  # tokens of a frame stay together
    assert sorted(frames[:4, 0]) == [0, 2, 4, 6] and list(frames[4:, 0]) == [8, 10]
    assert (state == out * 10).all() and not (out == img).all()


def test_patch_keeps_indentation_and_writes_nothing_when_an_anchor_is_missing(tmp_path):
    for file, anchor, _ in intervention.PATCHES:
        path = tmp_path / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"def f(self):\n    if 1:\n        {anchor}\n", encoding="utf-8")
    intervention.patch(tmp_path)
    for file, _, _ in intervention.PATCHES:
        compile((tmp_path / file).read_text(encoding="utf-8"), file, "exec")
    (tmp_path / intervention.PATCHES[0][0]).write_text("changed upstream\n", encoding="utf-8")
    second = (tmp_path / intervention.PATCHES[1][0]).read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        intervention.patch(tmp_path)
    assert (tmp_path / intervention.PATCHES[1][0]).read_text(encoding="utf-8") == second

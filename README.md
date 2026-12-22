# LockOn Memory

Vision-language agents ke liye chhoti, jaanchne laayak memory: verify kar ke likhna, saboot, tazaad, "nahi pata".
Camera adapter sirf input hai; asal kaam memory core aur us ki imandar paimaish hai. Trained model ya robot nahi.

```
uv sync
uv run pytest
uv run python -m lockon_memory.eval.run          # synthetic dev report
uv run python scripts/record_clip.py moved --colors red blue
uv run python -m lockon_memory.eval.clips        # report on your own clips
uv run python -m lockon_memory.eval.experiments  # experiments to reports/lockon_*.csv
```

- Plan: `PLAN.md`; har phase: `docs/phase_*.md`
- Daawe aur un ki hadein: `docs/reporting_checklist.md` (pehle ye parhein)
- `data/clips/` ki gini jane wali clips private repo mein hain (`git add -f`). Repo public karne se pehle inhein history samet hatayein.

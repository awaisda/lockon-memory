# Phase 0: Bunyaad (design note)

## Maqsad
Ek command se environment bane aur camera/mic check pass ho. Memory ka koi code is phase mein nahi.

## Ek command

```powershell
uv run python scripts/check_env.py
```

`uv run` khud Python 3.12 ka `.venv` banata hai, `uv.lock` se libraries lagata hai, phir check chalata hai. Alag setup script ki zaroorat nahi. Shart sirf itni hai ke `uv` pehle se laga ho.

## Libraries
| Library | Kis liye | Kis phase mein kaam |
|---|---|---|
| `opencv-python` | camera, tasveer | 3 |
| `numpy` | arrays | 3, 5 |
| `sounddevice` | mic | 5 |
| `rapidocr` + `onnxruntime` | OCR | 4 |
| `vosk` | speech to text | 5 |
| `pytest` (dev) | tests | 1 se |

SQLite Python ke andar hai. PyTorch local nahi (VLM Colab par). Vosk ka language model Phase 5 mein download hoga; abhi sirf library ka import test hai.

OCR aur speech abhi zaroorat nahi, phir bhi yahin test ho rahe hain taake koi install masla Phase 4/5 par achanak na nikle.

## Check kya dekhta hai
1. Har library import ho.
2. OCR ek khud banayi tasveer se "LOCKON 123" parhe.
3. SQLite memory mein table bana kar parhe.
4. Camera khule, frame aaye aur bilkul kala na ho.
5. Mic 2 second record kare aur awaaz bilkul sifar na ho.

Koi ek bhi fail ho to exit code 1. **Camera ka frame aur mic ki awaaz disk par save nahi hoti**, sirf number print hote hain (size, roshni, level).

Check ye nahi dekhta ke tasveer saaf hai ya awaaz samajh aati hai; sirf ye ke dono device data de rahe hain.

## Folder structure
```
lockon_memory/
  PLAN.md
  docs/                 har phase ka design note
  src/lockon_memory/
    memory/             Phase 1: schema, write gate, store, retriever
    adapters/           Phase 3-5: vision, OCR, speech
    agent/              Phase 6
    eval/               Phase 2
  scripts/              check_env.py
  tests/                Phase 1 se
  data/                 images, awaaz, database (git se bahar)
```

## Git
Local repo. `.gitignore`: `.venv`, `data/`, tasveerein, video, awaaz, database, models, `.env`. GitHub par push sirf aap ke kehne par.

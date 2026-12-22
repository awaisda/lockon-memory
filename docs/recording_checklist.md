# Nayi clips: recording checklist

**Sirf protocol freeze ke baad record karein.** Pilot: 30 clips, `moved`, `returned`, `removed` 10-10
(har aik 44 s). `twins` alag, aik jaisi do cheezon se. Aakhri tadaad pilot ke farq aur MDD se tay hogi.

## Har session se pehle

- [ ] Laptop mez par pakka, recording ke darmiyan na chhuein.
- [ ] Mez khali, roshni aik jaisi, camera ke samne saaf.
- [ ] Do cheezein, mez se mukhtalif rang (`twins` ke liye aik jaisi do).

## Har clip

- [ ] Preview mein khali mez dikhayein, haath bahar, phir SPACE.
- [ ] Screen ki hidayat par amal karein: kaun si cheez hilani hai aur kahan, ye **har clip mein qurandazi** se hai.
- [ ] Haath foran hata lein.
- [ ] Ghalti ho jaye to `q` dabayein (kuch save nahi hota) aur dobara chalayein.
- [ ] Sirf is wajah se clip na hatayein ke nateeja ghalat aaya. Hatayi gayi har clip aur wajah likhein.

## Commands (`--tag p1` = pehla pilot)

```powershell
uv run python scripts/record_clip.py moved --colors red blue --tag p1
```
```powershell
uv run python scripts/record_clip.py returned --colors red blue --tag p1
```
```powershell
uv run python scripts/record_clip.py removed --colors red blue --tag p1
```
```powershell
uv run python scripts/record_clip.py twins --colors red red --tag p1
```
```powershell
uv run python -m lockon_memory.eval.experiments --tag p1
```

## File naming

Recorder khud naam deta hai, haath se na badlein:

`data/clips/<scenario>_<tag>_<YYYYMMDD-HHMMSS>.mp4` aur usi naam ki `.json` (sahi jawab ki script).

Misal: `moved_p1_20261220-101500.mp4`. Gini jane wali clips sirf private repo mein jati hain (`git add -f`).

# LockOn Memory: Memory for Vision-Language Agents

Phase plan, version 2 (8 December 2026). Ek waqt mein ek phase.

## 1. Asal contribution

Ek **external memory layer** (paper ki M2 family) jo vision-language agent ko dekhi, parhi aur suni hui cheezein yaad rakhne deti hai, aur ye **naap kar dikhati hai** ke memory se farq para ya nahi.

Object recognition sirf ek input adapter hai. Usay badal dein to bhi memory ka core wahi rahe.

### Memory ke usool
1. **Verify before write:** ek jhalak se yaad nahi banti; kai observations milen tab.
2. **Har yaad ka saboot:** crop/frame, waqt, source (vision, OCR, speech), confidence.
3. **Event par update:** naya, hila, ghayab, wapas aaya, badla.
4. **Purani baat mitti nahi:** nayi state purani ko "superseded" karti hai, history rehti hai.
5. **"Mujhe nahi pata":** saboot na ho to agent andaza na lagaye.

### Memory ki qismein
| Qism | Kya rakhti hai | Misaal |
|---|---|---|
| Working | abhi ke kuch second | "mere saamne cup hai" |
| Episodic | waqt wale events | "10:02 par chabi baayen taraf rakhi" |
| Semantic | cheez ka record | "chabi: rang, shape, naam, aakhri jagah" |

### Project ke sawal
| # | Sawal | Paper se link |
|---|---|---|
| Q1 | Verify-before-write ghalat yaadein kam karta hai? | memory update ka tareeqa; Section 9 timing |
| Q2 | Same model par structured memory, sirf current frame aur aakhri N frames se behtar hai? | checklist item 5 |
| Q3 | Agent memory sach mein use karta hai? (memory mask ya badal kar) | RQ3, inference test |
| Q4 | Latency aur storage ka kharcha kitna? | checklist item 7 |

Is project ki research value features ki ginti se nahi, is se sabit hogi ke structured external memory, verification aur evidence-based retrieval baselines ke muqable mein **naapi ja sakne wali behtri** dete hain ya nahi. Jawab "nahi" bhi aaye to wo bhi result hai. Ise "naya tareeqa" tab tak na kahein jab tak related work check na ho.

## 2. Architecture

```
Camera / Mic / Text
      |  adapters (badle ja sakte hain)
  Observation  (kya, kahan, kab, source, confidence, saboot)
      |
  Write gate   (verify, duplicate, contradiction)
      |
  Memory store (working, episodic, semantic) - SQLite
      |
  Retriever    (waqt, cheez, qism ke hisaab se)
      |
  Agent        (sawal -> yaadein -> jawab + saboot)
      |
  Evaluator    (memory modes ka muqabla)
```

## 3. Phases

Har phase ka usool: pehle chhota design note (`docs/phase_N.md`), phir code, phir test, phir aap ka review. "Khatam" ki shart poori hue bagair agla phase shuru nahi. Phase shuru hote waqt uske chhote tasks tafseel se likhe jayenge.

### Phase 0: Bunyaad
- Steps: git repo; `uv` Python 3.12 venv; libraries ka install test; camera aur mic ek dafa kholna; `.gitignore` (images, awaaz, database bahar); folder structure.
- Khatam: ek command se environment bane aur camera/mic check pass ho.

### Phase 1: Memory core (camera ke bagair)
- Steps: `Observation` ka schema; SQLite tables; write gate; events; superseded history; **contradiction handling** (do yaadein takrayen to dono saboot ke saath, faisla darj); **memory confidence** (har yaad ka score, nayi tasdeeq ya takrao par badle); retriever; "nahi pata".
- Test: hath se likhe scripted episodes (cheez rakhi, hati, wapas aayi, milti julti cheez aayi).
- Khatam: saare scripted episodes pass; har jawab ke saath saboot ki id.
- GitHub: `v0.1`

### Phase 2: Evaluation harness
Perception se pehle, taake har aage ki behtri naapi ja sake.
- Steps: **dataset design** (kaunse scenarios, kitne episodes, development/test ki taqseem, sahi jawab ke usool); **ablation experiments** (verification, confidence, contradiction handling, retrieval ek ek karke band karne ke switch); episode file format; sawalon ki qismein (aakhri jagah, tarteeb, ginti, kya badla, kya suna, kya parha, "kabhi dekha hi nahi"); modes: memory nahi, aakhri N, poori memory, masked, badli hui memory; metrics: sahi jawab, ghalat yaad, "nahi pata", latency, storage.
- Khatam: ek command se report; statistics ke functions ka apna test.
- GitHub: `v0.2`

### Phase 3: Vision adapter
- Steps: 3a box mein cheez, shape, rang, points, coordinates; 3b multi-frame verify aur lock; 3c re-identification aur **object identity confidence** (ye wahi cheez hai ya milti julti, score ke saath); 3d events (hila, ghayab, wapas).
- Test: recorded clips; roshni, angle, milti julti cheez.
- Khatam: Q1 ka pehla naap (gate on vs off) aur nakaamiyon ki list.
- GitHub: `v0.3` + pehla LinkedIn demo

### Phase 4: Parhna (OCR)
- Steps: text pakarna, kai frames par confirm, cheez ke record se jorna.
- Khatam: "kya parha tha, aur kis cheez par?" ka jawab saboot ke saath.

### Phase 5: Sunna
- Steps: speech to text (pehle English); sunee baat ka event; vision ke saath waqt se jorna ("ye meri chabi hai" = saamne wali cheez ka naam).
- Khatam: bol kar naam dena aur baad mein poochna chale.

### Phase 6: Vision-language agent
- Steps: 6a rule-based sawal-jawab (laptop); 6b chhota VLM Colab par, jo **evidence-grounded jawab** de: sirf retrieved yaadon se, har daawe ke saath saboot id, saboot na ho to inkaar; 6c wahi VLM teeno modes mein.
- Khatam: Q2 aur Q3 chalane ke liye system tayyar.
- GitHub: `v0.6`

### Phase 7: Experiments (Colab notebook)
- Steps: episodes record karna; sawal aur sahi jawab pehle likhna; development aur test set alag; test set par aakhir mein ek dafa; paired muqabla (McNemar), interval episode ke hisaab se; **ablation study**; **confidence calibration** (0.8 wali yaadein waqai ~80% sahi hain?); **latency aur storage analysis**; nakaamiyan qism wise.
- Khatam: Q1 se Q4 ki tables aur paper ki 10-item checklist bhari hui. Training seeds wale items "lagu nahi" wajah ke saath.

### Phase 8: Release
- Steps: README (daira aur hadd saaf), architecture diagram, demo video, LinkedIn post, AI-use ka zikr.
- Khatam: koi ajnabi README se chala sake.
- GitHub: `v1.0`

### Mustaqbil
Action: simulated arm jo yaad ki hui jagah par jaye, phir LeRobot/SmolVLA. Us se pehle ise VLA na kahein; "vision-language agent memory" kahein.

## 4. Hadd (laptop)
- i5-5200U, 7.7 GB RAM, NVIDIA GPU nahi; D: 4.6 GB, C: 16.1 GB khali. PyTorch local nahi; VLM Colab par.
- Ek camera: coordinates pixel mein, depth nahi.
- Saadi bina nishaan wali cheezein shuru mein mushkil.
- `rapidocr`, `vosk` waghera abhi install karke test nahi kiye (Phase 0).

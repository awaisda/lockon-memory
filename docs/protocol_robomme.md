# Protocol: RoboMME independent re-evaluation

**Status: DRAFT, freeze nahi hua.** Freeze spike ke baad hoga (git tag), aur freeze ke baad koi tuning
nahi. 17 Dec 2026 ko likha; is waqt tak koi episode nahi chala.

## Sawal (v24 §7)

Kya RoboMME ke released memory model ka faida doosri team ke chalane par bhi milta hai, aur kya model
test ke waqt memory ke **mawaad aur tarteeb** par waqai tika hua hai?

## Pehle se kya ho chuka hai (dobara daawa nahi karna)

| Kaam | Kis ne |
|---|---|
| 16 tasks x 50 episodes, aakhri 3 checkpoints x 3 seeds (9 runs) | RoboMME paper (arXiv 2603.04639) |
| Context / modul / expert aik hi 512-token budget par; token budget 64-1024 | RoboMME paper |
| Null events ke frames memory se chhupana, clock rescaling, null-slot controls | v24 [116] (arXiv 2611.14488) |

[116] ke parhe gaye hisson (taqreeban 80% matn, baqi summary) mein poori memory hatana aur frames ki
tarteeb shuffle karna **nahi mila**. Wahi hamari nayi cheez hai, saath mein independent reproduction aur
failure coding.

## Conditions

| Condition | Model | Test ke waqt |
|---|---|---|
| baseline | pi05_baseline (`--args.no-use-history`) | asal |
| context | perceptual-framesamp-context | asal |
| modul | perceptual-framesamp-modul | asal |
| modul + masked | wahi weights | memory ka asar band |
| modul + shuffled | wahi weights | memory frames ki tarteeb badli |

**Masked.** Modulation model mein `static_mask` sab False karna memory **band nahi karta**: attention
memory tokens par barabar bat jata hai, aur encoder mask dekhta hi nahi. Is liye intervention ye hai:
`history_gemma.py` mein memory se bane `scale` aur `shift` ko zero karna, yani sirf sada RMSNorm.
Had: is se training mein seekha hua bias bhi hat-ta hai, is liye girawat ko "sirf maloomat gayi" na
kaha jaye.

**Shuffled.** Asli frames ka image aur state embedding aapas mein badla jata hai; har slot ka time/position
embedding aur padding apni jagah rehte hain. Seed = us waqt ka step index, `numpy.default_rng`.

Code: `kaggle/memory_intervention.py`. **Freeze se pehle lazmi jaanch** (Kaggle par): aik hi
observation par (a) masked mein memory frames badalne se actions **na** badlein, (b) `ROBOMME_MEMORY`
na lagane par actions patch se pehle wale jaise hon. Ye jaanch abhi nahi hui.

## Tasks (pehle se tay)

Har suite se aik, `random.Random(24).choice` se, Counting → Imitation ki tarteeb mein:
**StopCube, ButtonUnmask, VideoRepick, InsertPeg.** BinFill sirf spike ke liye hai aur un 4 mein nahi.
Nateeja dekh kar task nahi badlega.

## Episodes aur seeds

- Benchmark ka test split: har task ke 50 fixed episodes; har condition mein wahi episodes (paired).
- Policy seed 7, checkpoint 79999. Hub par yehi aik checkpoint hai, is liye paper ke 9-run ausat ki
  **hoobahoo reproduction mumkin nahi**. Daawa sirf evaluation episodes tak, training variance par nahi.
- Tadaad spike ke waqt se: `ghante = episodes x conditions x second-per-episode / 3600`, plus har
  session ka server start. Haftawar quota Kaggle ke apne page se dekhna hai.

MDD (§4.4 ka formula, `lockon_memory.audit.mdd`, baseline p = 0.4451, RoboMME ka modul average):

| episodes har condition | MDD (points) |
|---|---|
| 50 | 19.5 |
| 100 | 13.8 |
| 200 (4 tasks x 50) | 9.7 |

4 tasks par ziada se ziada 200 episodes hain. 9.7 points se chhota farq is design mein sabit nahi hoga.
[116] ne aik hi condition ke do runs mein 50 mein se 8 ka farq report kiya hai, is liye per-task
farq ko ehtiyat se parhna hai.

## Metrics aur analysis

- Success rate, Wilson 95% interval, task-wise aur 4 tasks ka jama.
- Paired farq: McNemar exact (same episode), aur Newcombe interval.
- Pehle se tay muqable: modul vs baseline; modul vs context; modul vs masked; modul vs shuffled.
  Chaar muqable hain, is liye Holm correction.
- `error` wale episode alag gine jayenge aur dobara aik dafa chalenge; phir bhi error ho to fail, ginti
  report mein.
- Latency: server `infer_time_ms` deta hai, magar eval script use save nahi karti. Client mein logging
  freeze se pehle add karni hai.
- Failure coding: nakaam videos par do insaan alag alag, categories pehle se likhi hui, agreement report.

## Rukne ki shartein

Simulator headless na chale; server 16 GB GPU mein fit na ho; aik episode 30 minute se zyada le; ya
quota mein 4 conditions x 50 episodes mumkin na hon (tab episodes kam karke MDD saath likhein, ya parat
1 aur 3 par rukein).

## Licence

| Cheez | Licence |
|---|---|
| robomme_benchmark code | Apache-2.0 (GitHub page) |
| Weights (`Yinpei/mme_vla_suite`, `pi05_baseline`) | Hub tag apache-2.0, uploader ka elaan |
| pi0.5 / PaliGemma base | [Gemma Terms](https://gemma.ai/resources/terms) aur Prohibited Use Policy |

Gemma Terms mein PaliGemma shamil hai, aur fine-tuned weights ghaliban "Model Derivative" hain (ye
hamari samajh hai, qanooni raaye nahi), is liye Apache tag un shartein ko khatam nahi karta. Hum weights
**taqseem nahi** karenge. Nataij chhapne par alag pabandi parhe gaye matn mein nahi mili. Policy-learning
repo ke code ka licence is draft mein alag se jaancha nahi gaya.

## Sources

- https://github.com/RoboMME/robomme_policy_learning
- https://github.com/RoboMME/robomme_benchmark
- https://huggingface.co/Yinpei/mme_vla_suite
- https://arxiv.org/html/2603.04639
- https://arxiv.org/html/2611.14488

Ye web reader se parhe gaye; code abhi clone nahi kiya gaya, is liye lines ki tasdeeq spike par hogi.

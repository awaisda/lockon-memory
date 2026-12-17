# Paper Master Plan — REVIEW_PAPER_v24 + Project

17 Dec 2026. Ye aik hi plan hai. Is se pehle ki teen alag files
(strong foundation plan, teen parat jaanch, Kaggle checklist) is mein
combine ho gayi hain, ab sirf yehi file chalegi. "Jaanch:" wali lines
baad ki tasdeeq hain.

## Maqsad

Paper ke saath aisa project jodna jo normal na ho, paper ko strong base
de, aur Masters / PhD application mein research readiness sabit kare.
Hadd: jo cheez v24 ke kisi section, table ya §10 checklist nukte se nahi
judti, wo nahi banegi. LinkedIn demo, OCR, awaaz, VLM agent, robot action
bahar hain.

## Project kya sabit kar sakta hai, kya nahi

| Kar sakta hai | Nahi kar sakta |
|---|---|
| Paper ke apne numbers codes se dobara nikal kar jaanchna | 79 papers ke nataij sahi ya ghalat sabit karna |
| §10 checklist ko asal system par laga kar dikhana | LockOn se VLA policies par daawa (na VLA hai, na robot) |
| §7 aur §9 ke masle (history control, masking, shortcut, identity) asal mein dikhana | Ye kehna ke hamari memory baqi methods se behtar hai |
| Aik released memory VLA ko checklist ke mutabiq dobara aazmana | Training variance par baat (sirf aik training seed release hua) |

Khatra: systematic review mein apna experiment jodne par reviewer "scope
se bahar" keh sakta hai. Is liye paper mein ye chhota worked example
rahega, naya method nahi. Aakhri faisla supervisor ka hai: worked example
paper ke andar, ya project alag companion aur paper mein sirf link. Kaam
dono sooraton mein aik hi hai, is liye kaam rukta nahi.

## Teen parat

| Parat | Kya | Paper ko kya milta hai | Haalat |
|---|---|---|---|
| 1. Audit toolkit | Codes (CSV) + aik command jo tables aur intervals dobara gine; doosre coder ka ittefaq (Cohen's kappa) | Har number dobara nikal sakta hai | Ban gayi (Tables 3-7, Appendix F), commit baqi; figures aur kappa baqi |
| 2. Independent re-evaluation | RoboMME MME-VLA suite (pi0.5), simulation, checklist ke mutabiq | §7 mein apna saboot, sirf doosron ke numbers nahi | Kaggle par chalna abhi sabit nahi |
| 3. LockOn testbed | Mojooda rule-based project, laptop par | Checklist ki sasti, laptop wali misaal | Bana hua |

Laptop: i5-5200U, 7.7 GB RAM, GPU nahi, D: 2.4 GB khali. Asal memory
model laptop par nahi chalega, sirf free cloud GPU par chal sakta hai.
Laptop par audit, LockOn aur likhai hogi.

## Marhala 1: Numbers theek karna (sab se pehle)

Audit ho chuki hai: 139 values appendices se dobara ginin, 22 nahi milin,
1 gini nahi ja saki (training seeds), sab ghaltiyan Table 6 aur 7 mein.
Tables 3, 4, 5 aur Appendix F ke intervals/MDD sahi nikle. Misal: 3+
seeds §8 mein 16, Table 7 mein 27; memory test 23 banaam 25.

Lekin audit wale numbers seedha table mein nahi daalne. Ye sirf Appendix D
ke codes se milte hain, codes ka source papers se sahi hona is se sabit
nahi hota. Pehle ye definitions lock hongi:

1. **C2a legend:** legend T/U/eval/N kehta hai, data mein sirf Y=16, N=63
   hai. Ya legend Y/N karein aur "training seeds stated" row hatayein, ya
   source se T/U/eval dobara code karein.
2. **C5 denominator:** codes mein Y=19, N=60 (koi NA nahi). Matn 19/78
   kehta hai, Table 7 24/78. NA wala method kaun sa hai, wajah likhein ya
   denominator 79 karein.
3. **C7 ginti:** repo 18 + page 27 + anon 1 = 46.
   Jaanch: Appendix C ka rule pehle hi kehta hai ke anonymous link nahi
   gina jata, is liye sahi ginti 45 hai. Table 7 mein 44 likha hai.

Phir: Table 6/7 audit numbers se theek, abstract aur §8 mila kar poora
audit dobara, supervisor wale 20-paper sample ka kappa report (agar record
mojood hai), audit script commit. AI declaration aur contributions bilkul
sach par rahenge, project is masle ko chhupa nahi sakta.
Jaanch: paper mein 20-paper second coding likhi hai, kappa ya agreement ka
koi number nahi, aur supervisor ke codes project mein nahi hain.

Gate: aik hi sahi number set, Awais approve kare, tab agla marhala.

## Marhala 2: Supervisor proposal

One-page proposal: teen parat, scope wala sawal (worked example paper mein
ya alag companion), target journal. Supervisor ka jawab aane tak baqi kaam
rukta nahi, kyunke project ka kaam dono sooraton mein aik hi hai.

## Marhala 3: Kaggle account (Awais khud, 5 minute)

Account Aimen nahi bana sakti, phone aur code Awais ke hain. Password ya
code kisi ko nahi bhejna.

1. kaggle.com par Register, Google ya email se. Username saaf rakhein.
2. Email confirmation link kholein.
3. Settings mein phone verification, SMS code wahi likhein. GPU is ke
   baghair nahi milta.
4. New Notebook, Accelerator GPU T4 x2, Internet On.
5. `!nvidia-smi` chalayein, do Tesla T4 (16 GB har aik) nazar aana
   chahiye. Output Aimen ko bhej dein.

Quota taqreeban 30 ghante haftawar, session zyada se zyada 12 ghante, GPU
session khula rehne se bhi quota kat-ta hai. Doosra account bana kar quota
barhane ki koshish nahi karni, account band ho sakta hai.
Jaanch: quota aur session ke numbers sirf blogs se hain (session 9 ya 12
ghante), Kaggle ke apne page par dekhne hain.

## Marhala 4: Spike (aik din ki hadd)

Maqsad sirf ye jaanna hai ke asal model free GPU par chalta hai ya nahi.

- Nishana: RoboMME MME-VLA suite, code Apache-2.0, checkpoints public,
  pi05_baseline (baghair memory) bhi mojood. Weights ki upstream
  (pi0.5/Gemma) shartein parhni hain, weights dobara taqseem nahi karne.
- Official evaluation do GPU maangti hai: policy server aik par,
  simulator doosre par. Kaggle 2x T4 isi shakal se milta hai.
- Sirf aik checkpoint (framesamp-modul, 11.5-12.3 GB zip), aik task, aik
  episode. Teen checkpoints aik saath nahi, disk nahi bachegi.
- Naapein: download waqt/size, khulne ke baad disk, dono GPU memory,
  episode ka waqt, error aaye to poora error.
- Rukne ki shartein: ManiSkill rendering headless na chale, JAX inference
  16 GB se barh jaye, ya episode itna lamba ho ke haftawar quota mein
  munasib tadaad mumkin na ho. Tab parat 1 aur 3 par ruk jayein, koi
  nuqsan nahi. Backup LIBERO (MuJoCo) abhi jaancha nahi, plan B hi hai.

Gate: spike ka naapa hua waqt, tab budget bane ga.

## Marhala 5: Parat 2 ki asal evaluation

Ahem nuqta: RoboMME ke asal paper ne pehle hi 50 episodes x 16 tasks, 3
seeds x aakhri 3 checkpoints report kiye hain. Sirf seeds aur intervals
dobara karna nayi cheez nahi.

Jaanch: us paper ne framesamp-context banaam modul banaam expert bhi aik
hi 512-token budget par kar rakha hai (30.68 / 44.51 / 36.25), aur token
budget 64-1024 bhi badla hai. Ye nayi cheez nahi, sirf reproduction hai.
Test ke waqt memory masked ya shuffled wala koi tajurba paper ke parhe
gaye hisson mein nahi mila (Appendix ka kuch hissa nahi parha gaya).

Asal qeemat ye hai:

- **Independent reproduction:** doosri team, doosra hardware, wohi
  protocol, numbers milte hain ya nahi (context banaam modul shamil).
- **Checklist interventions jo asal paper mein nahi mile:** memory masked,
  memory shuffled.
- **Failure coding:** nakaamiyon ki categories counts ke saath, do insaan.

Conditions: pi05_baseline, framesamp-context, framesamp-modul, modul +
masked, modul + shuffled. Masking ka tareeqa protocol mein pehle likhein.
Tasks pehle se tay: har suite (Counting, Permanence, Reference,
Imitation) se aik, kul 4, cherry-picking nahi. Har condition mein wohi
environment seeds (paired design). Episodes ki tadaad spike ke waqt aur
MDD (§4.4) se tay hogi. Metrics: success, Wilson intervals, paired farq,
MDD, latency. Daawa sirf evaluation seeds tak. Pehle [116] wala RoboMME
shortcut kaam parhein taake wahi cheez dobara na ho. Protocol data se
pehle freeze, git tag, us ke baad koi tuning nahi.

## Marhala 6: LockOn testbed (laptop, saath saath)

System paper ki zaban mein: M2 jaisi external memory, stored object
records, read retrieval, update verified events. Saaf likha jaye ke
rule-based hai, VLA nahi.

- Protocol pehle, data baad mein (§10 nukte 1-4, 6, 8). Adapter code aur
  thresholds freeze, git tag, phir koi tuning nahi.
- Clips: jagah aur hilne wali cheez dono qurandazi se. Abhi hamesha A
  hilti hai, ye shortcut band karna hai. 30 clips pilot hain
  (moved/returned/removed 10-10, 44 s har aik), final tadaad pilot ke
  farq aur MDD se tay hogi. Synthetic test split aik dafa.
- Experiments, har aik kisi section se juda: lambi raw history banaam
  memory (§7, bana hua), masked/altered memory (§7, bana hua), tarteeb
  shuffle (Appendix C MT, naya), verification band (§7, bana hua), blind
  shortcut probe (§8 nukta 8, bana hua), identity twins aur ginti (§9,
  naya), sequence length banaam latency/KB (§9, naya synthetic), Wilson/
  Newcombe/MDD (§4.4-4.5, naya), failure coding do insaan (nukta 9).
- Metrics: correct answer, false-memory aur stale-memory error, identity
  swap, correction ke baad recovery, latency, memory KB.

## Marhala 7: Paper mein jodna

- §10 ke baad chhota section "Worked example: applying the checklist",
  aik table, aik figure. Poora protocol aur results supplementary mein,
  repo link data availability mein. Ya supervisor kahe to alag companion.
- Saath badlenge: abstract, contributions, §4 method, §11 limitations,
  data availability, AI declaration.
- Likhai Awais ki voice mein, har number report file se, haath se type
  nahi.

## Marhala 8: Release (sirf Awais ke kehne par)

GitHub, licence, version tag, README, one-command run, results CSV,
script se bani figures, data card, demo video admissions ke liye. Clips
private. Weights dobara taqseem nahi.

## Tarteeb aik nazar mein

1. Definitions lock, Table 6/7 theek, audit dobara, commit.
2. Supervisor proposal.
3. Kaggle account aur phone verification (Awais khud).
4. Aik din ka spike, naap tol.
5. Budget aur protocol freeze, phir parat 2 evaluation.
6. LockOn clips aur experiments saath saath.
7. Paper integration.
8. Release, sirf Awais ke kehne par.

Har marhale ke baad Awais dekhega, phir agla shuru hoga.

## Kaun kya karega

**Awais:** definitions/Table 6-7 ka faisla ya corrected draft approve
karna, Kaggle account aur phone verification, clips record karna (protocol
freeze ke baad), supervisor se baat, release ki ijazat.

**Aimen:** corrected Table 6/7 draft, supervisor one-page proposal, spike
ki tayyari aur budget, protocol aur analysis script, paper integration ke
drafts, har marhale ki jaanch aur report.

## Faislay jo baqi hain

1. Worked example paper mein ya alag companion (supervisor).
2. Table 6/7 ki definitions (C2a legend, C5 denominator). C7 Appendix C se
   tay hai: anon nahi gina jata.
3. Clips kab record hongi, protocol freeze ke baad.

## Sources (17 Dec 2026)

- RoboMME paper: https://arxiv.org/html/2603.04639
- Code: https://github.com/RoboMME/robomme_policy_learning
- Checkpoints: https://huggingface.co/Yinpei/mme_vla_suite
- Baseline: https://huggingface.co/Yinpei/pi05_baseline

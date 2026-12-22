# LockOn testbed: system aur protocol

**FROZEN: 22 Dec 2026, git tag `lockon-protocol-v1`.** Ye code aur 17 Dec tak ki 7 clips dekhne ke **baad**
likha gaya, is liye un clips aur synthetic dev ke numbers development nataij hain, saboot nahi.

## Protocol clips (`--tag p1`, freeze ke baad record)

- `moved`, `returned`, `removed`, `twins`: har aik 10, kul 40.
- Clip sirf tab hataein jab recording hidayat ke mutabiq na ho (cheez ghalat jagah, ghalat cheez hili, `twins`
  aik jaisi nahi, cheez tasveer se bahar). Ye frames aur script dekh kar tay hota hai, memory ke jawab se nahi.
- Har hatayi gayi clip aur wajah `data/clips/rejected/WHY.txt` mein, aur ginti nataij ke saath likhi jayegi.
- 22 Dec ko freeze se pehle ki koshishein (`practice` aur pehli `p1` clips) ginti mein nahi.
- Freeze ke baad adapter, memory core aur sawal nahi badlenge; badlein to naya tag aur nayi clips.

## System, review ki zuban mein (section 5)

| Axis | LockOn |
|---|---|
| Kya store hota hai | Cheezon ke records: rang, shape, jagah, mojoodgi; har record ke saath observation saboot |
| Kahan | M2 jaisi **external memory**, policy ke bahar (SQLite) |
| Kaise parha jata hai | Retrieval: cheez aur attribute se query |
| Kaise update hota hai | Verified events: kai observations milne par; purani state superseded, mitti nahi |

LockOn **rule-based** hai: koi trained model, robot ya action nahi. Ye **VLA nahi** hai aur review ke 79
methods mein shamil nahi. Kisi method par bartari ka koi daawa nahi.

## Experiments

Chalane ka tareeqa: `uv run python -m lockon_memory.eval.experiments`

| Experiment | CSV mein variant / subset | Review se jur |
|---|---|---|
| Lambi raw history banaam memory | `raw_history` banaam `full` | §10 nukta 5, §7 |
| Masked / badli hui memory | `masked`, `altered` | §7, Appendix C (MT) |
| Frames ka order shuffle | `shuffled`, `shuffled_raw` | Appendix C (MT) |
| Verification band | `no_verification` | §5 "How it is updated" |
| Sirf taaza hissa | `current_frame`, `last_10` | §10 nukta 5 |
| Blind shortcut probe | `blind_probe` | §10 nukta 8 |
| Identity twins | subset `twins` | §9 |
| Ginti | subset `counting` | §9 |
| Sequence length banaam latency aur KB | `lockon_length.csv` | §9, §10 nukta 7 |

Data: `lockon_synthetic_dev.csv` (35 episodes), `lockon_clips.csv` (mojooda clips), `lockon_length.csv`
(`reports/` mein). Synthetic **test split kabhi nahi chala** aur ye script usay chhoo nahi sakti.

## Metrics

| Column | Matlab |
|---|---|
| `correct`, `accuracy` | Jawab sahi jawab ke barabar |
| `unknown` | "Nahi pata" jab jawab mojood tha |
| `stale_memory` | Jagah ya mojoodgi ka ghalat jawab jo pehle kabhi sach tha |
| `false_memory` | Jawab jo kabhi sach nahi tha, ya na dekhi cheez ke bare mein koi jawab |
| `other_wrong` | Ginti, tarteeb ya "kya badla" ka ghalat jawab |
| `swaps` / `swap_asked` | Aik cheez ki jagah poochne par doosri ki jagah batana |
| `right_after_wrong_glimpse` | Aakhir mein aik ghalat observation ke baad bhi jagah sahi (`probed_objects` mein se) |
| `recovered_after_correction` | 3 ghalat phir 3 sahi observations ke baad jagah sahi |
| `ms_per_observation`, `ms_per_question`, `memory_kb` | Is laptop par median; har run mein thore badalte hain |

Correction ke dono probes nakli observations se hain, aur gate ke usool se in ka nateeja bari had tak
**design se tay** hai. Ye behaviour ki tasdeeq hai, naapi hui khoobi nahi.

## Statistics (§4.5)

- Har rate par Wilson 95% interval.
- `full` minus variant par Newcombe interval, aur MDD = 1.96 x sqrt(p(1-p)(1/n + 1/n)), p = us variant ki rate.
- Sawal paired hain, is liye exact McNemar p bhi.
- **Had:** intervals sawalon ko azaad maante hain aur episode ke andar ka rishta nazar andaz karte hain (§4.5
  wali hi had). Chhote data par interval bohat tang lag sakte hain.

## Had jo nataij ke saath likhni hai

- Synthetic mein cheez ki id generator deta hai, is liye identity swap sirf noise se aa sakta hai. Asal
  identity ka imtihan sirf `twins` clips se hoga, aur wo abhi record nahi hui.
- Counting subset chhota hai.
- Memory KB mein `full` apne saare observations aur index samet hai; `raw_history` sirf JSON list.
- Store mein `t` par index nahi, is liye likhne ka waqt history ke saath barhta hai.

## Failure coding (§10 nukta 9)

Nakaam jawab `reports/clips.md` ki list se; author khud, categories pehle se: perception (cheez nahi dikhi),
identity (ghalat cheez), stale update, ghalat likhi yaad, reading (yaad sahi, jawab ghalat).

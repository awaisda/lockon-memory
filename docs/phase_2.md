# Phase 2: Evaluation harness (design note)

## Maqsad
Perception se pehle naapne ka aala: ek command se report, taake har aage ki behtri ya kharabi nazar aaye.

```powershell
uv run python -m lockon_memory.eval.run
```

## Dataset (synthetic)
Camera abhi nahi, is liye episodes ek seeded generator banata hai: pehle duniya ki sachai (cheez kahan thi, kab hili), phir us par shor wali "perception". **Ye nateeje asal camera ke bare mein kuch sabit nahi karte**; ye sirf memory logic aur harness ko naapte hain.

| Scenario | Kya hota hai |
|---|---|
| `stays` | cheez wahin rehti hai |
| `moved` | ek ya do dafa hilti hai |
| `returned` | hatai jati hai, wapas aati hai |
| `removed` | hatai jati hai, wapas nahi |
| `twins` | do bilkul milti julti cheezein, ek hilti hai |
| `misread` | rang kai frames tak ghalat parha jata hai |
| `labelled` | naam ek dafa bola jata hai, text kai frames parha jata hai |

- Har episode 90 frames (1 frame/s), 2 cheezein, aur 1 jhooti detection (`ghost`, 1-2 frames).
- Shor: har frame mein 10% observation ghaib, 5% ghalat value. `misread` mein 2-5 frames ke ghalat rang ke dore.
- Ye numbers meri mafrooza hain; **report dekhne ke baad inhein badal kar nateeja behtar nahi karna**.
- `episodes/dev.jsonl`: har scenario ke 5 (35). `episodes/test.jsonl`: har scenario ke 10 (70). Test set par sirf aakhir mein ek dafa (`--split test`).
- Files seed se banti hain aur git mein nahi; `tests/test_eval.py` un ka hash check karta hai.

Pehli dev report ke baad gate badla (bola hua naam ek dafa). Ye badlaao dev dekh kar hua hai; test set ab bhi andekha hai. Generator bola hua naam kabhi ghalat nahi sunata, is liye `heard` ka score speech-to-text ki ghaltiyon ke bare mein kuch nahi batata.

## File format
Har line ek episode: `id`, `scenario`, `observations` (Phase 1 wale `observe` ke fields), `world` (har cheez ki jo values kabhi sach thin), `questions` (`type`, `ask`, `answer`). Recorded episodes (Phase 7) isi format mein.

## Sawal aur sahi jawab ke usool
Sahi jawab duniya ki sachai se, memory se nahi.

| `type` | Jawab |
|---|---|
| `location` | aakhri jagah (cheez hat chuki ho tab bhi) |
| `presence` | `present` / `absent` |
| `order` | jagahon ki tarteeb |
| `count` | us rang aur shape ki kitni cheezein abhi mojood |
| `changed` | waqt `since` ke baad kaunsi cheezein hili, hati ya wapas aayin |
| `heard` / `read` | naam / text; kabhi na suna ya parha ho to `null` |
| `unseen` | kabhi na dekhi (ya jhooti) cheez: `null` ("nahi pata") |

`changed` ka `since` kisi asal badlaao se kam az kam 5 s door hota hai. Jawab bilkul barabar ho tab sahi.

## Variants
Sab ko wahi observations aur wahi sawal milte hain.

| Variant | Kya badalta hai |
|---|---|
| `full` | poori memory |
| `current_frame` | sirf aakhri frame |
| `last_10` | sirf aakhri 10 frames, wahi memory logic |
| `masked` | memory bani, phir sab yaadein chhupa din |
| `altered` | yaadon ki values badal din (Q3 ka tareeqa) |
| `no_verification` | ek observation kaafi |
| `no_confidence` | har observation ka confidence 1 |
| `no_contradiction` | takrao ka faisla band; nayi tasdeeq shuda value jeet jati hai |
| `no_retrieval` | talash band; sirf 5 sab se nayi yaadein nazar aati hain |

`current_frame` aur `last_10` history ki lambai ka asar naapte hain. Ye frames dekhne wale VLM ke barabar nahi (wo Phase 6).

## Metrics
- `accuracy` (95% interval, episodes ko resample karke)
- `wrong`: jawab diya aur ghalat tha
- `unknown`: "nahi pata" kaha
- `false facts`: jo yaadein sach maani gayin magar duniya mein kabhi sach nahi thin (Q1)
- `differs`: `full` ke diye jawabon mein se kitne badle (Q3)
- McNemar exact (full ke muqable, sawal ba sawal) aur farq ka episode wala interval. McNemar sawalon ko azaad maanta hai jab ke ek episode ke sawal jure hote hain, is liye interval par zyada bharosa karein.
- latency (ms per observation, per sawal) aur database size. Database RAM mein hai; disk par waqt zyada hoga.

Dev par bohat se muqable hain aur koi correction nahi; ye khoj ke liye hain, daawe ke liye nahi.

## Core mein ek tabdeeli
`Memory(contradiction=False)` switch, ablation ke liye. Baaqi ablations harness ke andar hain.

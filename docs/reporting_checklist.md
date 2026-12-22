# Reporting checklist

Ye project us 10 nukaati checklist par khud ko parakhta hai jo memory wali policies ke daawon ke liye
banayi gayi hai (Muhammad Awais, VLA memory systematic review, abhi taiyari mein, section 10).
Project VLA policy nahi hai (koi robot, koi trained model nahi), is liye jahan nukta lagta nahi wahan saaf likha hai.

Numbers: `reports/dev.md`, `reports/clips.md`, `reports/lockon_*.csv`, 17 Dec 2026. Protocol: `docs/protocol_lockon.md`.

| # | Nukta | Haalat | Tafseel |
|---|---|---|---|
| 1 | Tasks, episodes, initial states | poora | Neeche "Protocol" |
| 2 | 3+ seeds aur variance | juzvi | Koi training nahi, is liye training seeds nahi. Synthetic: 3 **evaluation** seed sets (`reports/dev.md`). Recorded clips: har clip aik hi baar; variance sirf episode bootstrap |
| 3 | Sab se mazboot baseline par gain ka interval | poora | Paired bootstrap 95% CI aur McNemar |
| 4 | Har baseline re-run ya copied | poora | Sab **re-run**, aik hi observations par, aik hi protocol. Koi number kisi paper se nahi liya |
| 5 | Lambi raw history wala control aur masking test | poora | `raw_history` (poori history, memory module nahi), `masked` |
| 6 | Checkpoint / selection rule | lagta nahi | Model nahi. Magar adapter ke thresholds development clips dekh kar chune gaye: recorded numbers azaad saboot nahi |
| 7 | Latency, memory, training cost | poora | ms/observation, ms/question, KB, adapter ms/frame. Training cost: sifar. Laptop: i5-5200U, 7.7 GB RAM, bina GPU |
| 8 | Shortcut ki jaanch | poora, aur **masla mila** | Neeche "Shortcut" |
| 9 | Nakaamiyan ginti ke saath, coders | juzvi | Neeche "Nakaamiyan". Qism bandi ki author ki jaanch abhi baqi |
| 10 | Code aur evaluation scripts release | juzvi | Private GitHub repo; clips sirf private repo mein hain, public release nahi hongi; licence abhi nahi chuna |

## Protocol

- **Synthetic:** 7 scenarios; dev 5 episodes har aik (35, 335 sawal), test 10 har aik (70). Test split **kabhi nahi chala**.
  World har episode ki seed se banti hai (`eval/episodes.py`).
- **Recorded:** 44 s, khali mez se shuru, do cheezein. 7 theek clips (5 `moved`, 1 `returned`, 1 `removed`), 8 sawal har aik.
  2 clips bahar: recording ke darmiyan camera hila. In 7 clips mein initial jagah **har dafa aik hi** thi (A left, B right) aur hilne wali cheez hamesha A. Sawal ab dono cheezon ki tarteeb poochte hain, is liye ginti pehle se zyada hai.
- Har variant ko wahi observations milti hain.

## Shortcut

`eval/run.py:blind_probe` kisi clip ko dekhe baghair, baqi clips ke aam jawab se jawab deta hai:

Recorded clips par andaza (`blind_probe`) utna hi ya lagbhag utna sahi hai jitna memory
(`reports/lockon_clips.csv`), kyunke un ka script har dafa aik jaisa tha. Is liye un par **accuracy se kuch
sabit nahi hota**. Synthetic par andaza kaafi neeche hai (`reports/lockon_synthetic_dev.csv`).

Ab recorder jagahein aur **hilne wali cheez** dono har clip mein qurandazi se chunta hai; yehi nayi clips
protocol ke liye chahiyen (`docs/recording_checklist.md`). Waqt ab bhi har clip mein aik hi hai, andaze ke qabil.

## Nakaamiyan (full memory)

| Qisam | Ginti | Haalat |
|---|---|---|
| Rakhi hui cheez ko jhoota `absent` | 2 jawab, 1 clip | khula |
| Haath + cheez aik shakal ban kar pehchan kho di | 3 jawab, 1 clip | theek (usi data par) |
| Faltu cheez yaad ho gayi | 1 jawab, 1 clip | ab nazar nahi aati |
| Camera hil gaya | 2 clips | recorder ab rokta hai |
| Camera check ki ghalat "harkat" (haath) | 1 clip mein 3 checks | khula, khatra |

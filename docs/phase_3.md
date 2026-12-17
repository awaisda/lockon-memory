# Phase 3: Vision adapter (design note)

## Maqsad
Camera ki tasveer se Phase 1 wali observations banana, aur Q1 (gate on vs off) asal clips par pehli dafa naapna. Sirf OpenCV; koi trained model nahi.

## Mafrooze (setup ki shartein)
Camera **apni jagah se na hile**, shuru mein table khali ho (background), roshni zyada na badle, cheezein ek doosre par na hon.

## 3a. Dekhna
Khali table ki tasveer se jo hissa alag ho, wo cheez. Har cheez ka: box (pixel coordinates), rang (HSV), shape (`round`, `square`, `rectangle`, `triangle`, `other`), ORB points. Jagah memory mein teen hisson mein jati hai: `left`, `center`, `right` (tasveer ke hisaab se).

## 3b. Lock
Nayi cheez ko id (`obj1`, `obj2`) tab milti hai jab wo 3 processed frames (2 frames/s) saakin rahe aur tasveer ke kinare ko na chhue. Is se hilta haath cheez nahi banta. Ye **pehchaan** ki tasdeeq hai; yaadon ki tasdeeq alag, memory ke gate mein.

## 3c. Wahi cheez ya milti julti?
- Apni jagah par ho to wahi (continuity).
- Hil kar ya wapas aaye to **rang** asal saboot hai (0.6, ya rang ka naam wahi ho), aur size mein bohat bara farq na ho (0.3). Shape yahan radd nahi karti, kyunke asal cheez har taraf se alag shakal dikhati hai.
- Tasveer ke kinare se judi hui aur yaad shuda size se 1.3 guna bari blob (cheez + haath) se na pehchan hoti hai na shakal update.
- Do cheezein rang mein barabar milti hon to shape aur ORB points faisla karte hain; wo bhi na karein to confidence aadha. Wo 0.5 se neeche rehta hai, to **memory mein likha nahi jata**.

## 3d. Events
Aakhri jagah par background nazar aaye to `absent`. Wahan koi aur cheez ya haath ho (occlusion) to kuch nahi kaha jata. Poori tasveer badal jaye (roshni, camera hila) to wo frame chhor diya jata hai. `moved`, `disappeared`, `returned` memory khud banati hai.

## Test
1. `tests/test_vision.py`: banayi hui tasveerein (sahi jawab maloom).
2. Asal clips: guided recorder screen par hidayat dikhata hai; sahi jawab usi script se banta hai.

| Scenario | Kya karna hai |
|---|---|
| `stays` | A aur B rakhein |
| `moved` | A ko hilayein |
| `returned` | A hatayein, phir wapas |
| `removed` | A hatayein |
| `twins` | A aur B ek jaisi; A ko hilayein |

Roshni aur angle ke liye wahi scenarios `--tag dim` ya `--tag angle` ke saath.

```powershell
uv run python scripts/record_clip.py moved --colors red blue
```
```powershell
uv run python -m lockon_memory.eval.clips
```
Recorder pehle preview dikhata hai (SPACE se shuru), andhere mein record nahi karta, ek waqt mein ek hi chalta hai, aur camera 8 px se zyada khisak kar 2 s tak waisa rahe to ruk jata hai (kuch save nahi hota).

Doosri command Phase 2 wali tables aur har ghalat jawab ki list `reports/clips.md` mein likhti hai. Clips aur crops `data/` mein hain, git se bahar.

## Pehli live koshish ke baad (14 Dec 2026)
Asal cheezon par chala kar ye badla; had ke numbers ab bhi tune shuda nahi:
- Rang ka darmiyan ab daire par nikalta hai (laal 0 aur 180 dono taraf hai); halka pink `white` ke bajaye `pink`.
- Apni jagah par cheez ke liye sirf rang aur size milna kaafi hai; chamak se shakal hil jati hai.
- `absent` ke liye khali jagah 2 dafa lagataar dikhni chahiye; saakin hone ki overlap had 0.8 se 0.7.
- Nayi id milne ki wajah `data/live.log` mein likhi jati hai.

14 Dec ki doosri live koshish mein 3 cheezon ki 15 id bani, is liye pehchan rang wali hui. **Had:** ek hi rang ki do alag cheezein (jab dono saath nazar mein na hon) ek samjhi ja sakti hain. Ye adapter ki had hai; memory core is se alag hai.

## Pehla asal nateeja (14 Dec 2026)
6 clips record huin (laal spray, neela dabba), report code badle bina chali (`reports/clips.md`).

| | Gate on | Gate off |
|---|---|---|
| Sab 6 clips (48 sawal) | 39 | 37 |
| Camera na hila, 5 clips (40 sawal) | 37 | 35 |
| Jhooti yaadein (6 clips) | 8 / 58 | 17 / 74 |

Farq 2 sawal ka hai (McNemar p = 0.5): **Q1 ka jawab is data se nahi milta.** 5 clips wali satar report ke baad nikali gayi hai, is liye poora 6 wala number saath likhein.

### Nakaamiyan
| Clip | Kya hua | Wajah |
|---|---|---|
| `returned` | 6/8 ghalat | laptop recording ke darmiyan hila (~17 s par 94 px), khali-table tasveer bekaar ho gayi |
| `removed` | kuch nahi mila, clip chhori gayi | camera ~8 s par 26 px hila; har cheez kinare se jur gayi |
| `moved` (pehli) | dabba jhoota `absent` | abhi nahi jaancha |
| `moved` (dim) | ek faltu gray cheez (`obj3`) | abhi nahi jaancha |

`dim` clip asal mein dim nahi (roshni 135-149, baaqi clips jitni ya zyada), is liye kam roshni **abhi test nahi hui**. `twins` record nahi hui.

## Doosra nateeja (17 Dec 2026)
`returned` aur `removed` dobara record huin. Camera hilne wali do purani clips `data/clips/rejected/` mein hain. Report code badle bina.

| | Gate on | Gate off |
|---|---|---|
| 7 clips, camera theek (56 sawal) | 50 | 48 |
| Kharab `returned` samet (64 sawal) | 52 | 50 |
| "Tarteeb" wale sawal (7 clips) | 6 / 7 | 4 / 7 |
| Jhooti yaadein (7 clips) | 11 / 76 | 22 / 97 |

McNemar p = 0.62: Q1 ka jawab abhi nahi milta. Ek hi jodi cheezein, ek hi jagah, banane wale ne khud record ki huin; ye development data hai.

Nayi nakaamiyan:
- `returned`: wapas aaye spray ko nayi id (`obj3`). Haath aur spray ek blob ban kar `obj1` ki yaad shuda shakal ban gaye (area 53341, spray akela 14841), is liye size 0.23 < 0.3. Rang mil raha tha (0.79). Abhi theek nahi kiya.
- `removed` (8/8 sahi): 8-9 s par camera check ne 110 px "harkat" naapi, shayad haath ki wajah se. Recording is liye nahi ruki ke 4 ke bajaye 3 checks thay; ghalat rok ka khatra mojood hai.

### Haath wali ghalti theek karne ke baad (usi data par)
7 clips: gate on 54/56, gate off 52/56, tarteeb wale sawal 7/7 banaam 5/7, jhooti yaadein 6/73 banaam 11/87 (McNemar p = 0.5). Ye fix in hi clips ko dekh kar bani, is liye **ye numbers azaad saboot nahi**; nayi, na dekhi hui clips chahiyen. Baqi do ghaltiyan `moved_..033646` mein dabbe ka jhoota `absent` hai.

### Shortcut jaanch ke baad (17 Dec 2026)
Upar ke recorded numbers ko saboot na samjhein: clips dekhe baghair andaza bhi 52/56 laata hai. Tafseel `docs/reporting_checklist.md`.

17 Dec ke baad: recorder hilne wali cheez bhi qurandazi se chunta hai aur "tarteeb" dono cheezon ki poochi jati hai, is liye `reports/clips.md` ke sawal upar wali ginti se zyada hain.

## Hadein
- Q1 mein sirf memory ka gate band hota hai; lock aur saakin wali shart adapter mein dono taraf chalu rehti hai. Is liye farq kam nazar aa sakta hai.
- Pehchaan sirf ek run tak: program band ho to `obj1` ki pehchaan bhool jati hai.
- Saya, chamakdar satah, table jaisa rang, aur haath jo cheez ke saath ruka rahe: ghalti ke jaane pehchane raaste.

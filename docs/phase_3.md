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
Recorder pehle preview dikhata hai (SPACE se shuru), andhere mein record nahi karta aur ek waqt mein ek hi chalta hai.

Doosri command Phase 2 wali tables aur har ghalat jawab ki list `reports/clips.md` mein likhti hai. Clips aur crops `data/` mein hain, git se bahar.

## Pehli live koshish ke baad (14 Dec 2026)
Asal cheezon par chala kar ye badla; had ke numbers ab bhi tune shuda nahi:
- Rang ka darmiyan ab daire par nikalta hai (laal 0 aur 180 dono taraf hai); halka pink `white` ke bajaye `pink`.
- Apni jagah par cheez ke liye sirf rang aur size milna kaafi hai; chamak se shakal hil jati hai.
- `absent` ke liye khali jagah 2 dafa lagataar dikhni chahiye; saakin hone ki overlap had 0.8 se 0.7.
- Nayi id milne ki wajah `data/live.log` mein likhi jati hai.

14 Dec ki doosri live koshish mein 3 cheezon ki 15 id bani, is liye pehchan rang wali hui. **Had:** ek hi rang ki do alag cheezein (jab dono saath nazar mein na hon) ek samjhi ja sakti hain. Ye adapter ki had hai; memory core is se alag hai.

## Hadein
- Q1 mein sirf memory ka gate band hota hai; lock aur saakin wali shart adapter mein dono taraf chalu rehti hai. Is liye farq kam nazar aa sakta hai.
- Pehchaan sirf ek run tak: program band ho to `obj1` ki pehchaan bhool jati hai.
- Saya, chamakdar satah, table jaisa rang, aur haath jo cheez ke saath ruka rahe: ghalti ke jaane pehchane raaste.

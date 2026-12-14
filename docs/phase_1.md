# Phase 1: Memory core (design note)

## Maqsad
Camera ke bagair memory ka core: observations andar, sawal par jawab aur saboot ki id bahar. Test hath se likhe episodes se.

## Observation
`entity` (kis cheez ki baat), `attribute`, `value`, `t` (second), `source` (`vision` / `ocr` / `speech`), `confidence` (0..1), `evidence` (frame/crop/audio ka hawala).

`entity` adapter deta hai. "Ye wahi cheez hai ya milti julti" ka faisla Phase 3c ka kaam hai; core mein do milti julti cheezein do alag entity hain, aur sawal dono par lage to dono wapas aati hain, andaza nahi.

## Attribute do qism ke
| Qism | Attributes | Nayi value ka matlab |
|---|---|---|
| Badalne wali | `presence` (`present`/`absent`), `location` | halat badli; purani **superseded** |
| Pakki | baaqi sab (`color`, `shape`, `name`, `text`) | **takrao**; saboot ka wazan faisla kare |

## Tables (SQLite)
- `observations`: har aane wali observation. Abhi kisi yaad se na juri ho to wo sirf working memory hai.
- `facts`: tasdeeq shuda yaadein. Status: `active`, `superseded`, `rejected`. Kuch mitta nahi.
- `events`: `new`, `learned`, `moved`, `disappeared`, `returned`, `changed`.
- `conflicts`: dono facts, kaun jeeta, dono ka wazan.

## Write gate
1. Ek hi `evidence` + entity + attribute dobara aaye to ginti nahi.
2. `min_confidence` (0.5) se kam wali record hoti hai magar ginti nahi.
3. Nayi value yaad tab banti hai jab `window` (10 s) mein `min_observations` (3) milen. Istisna: bola hua naam (`source=speech`, `attribute=name`) ek dafa kaafi hai, kyunke insaan ka jaan boojh kar bataya naam ek jhalak nahi (faisla 8 Dec 2026, Phase 2 ki report ke baad). Hadein: ghalat suna naam seedha yaad banta hai; aur kam confidence wali bol kar di gayi tasheeh purane naam se haar sakti hai.
4. Badalne wale attribute mein purani value dobara dikh jaye to nayi ki ginti shuru se. Is se jhilmil (A, B, A, B) yaad nahi banti.
5. Pakke attribute mein takrao: jis value ka kul saboot zyada ya barabar ho wo `active`, doosri `rejected`/`superseded`. Barabar par nayi jeetti hai (taake insaan ki tasheeh chale).
6. Jo cheez kabhi `present` tasdeeq nahi hui, us ki `absent` yaad nahi banti.
7. Observations waqt ki tarteeb se aani chahiyen, warna error.

## Memory confidence
`apna saboot / (apna saboot + mukhalif saboot + 1)`; saboot = observation confidences ka jor. Mukhalif sirf pakke attributes mein (doosri tasdeeq shuda values). Ye **score hai, probability nahi**; Phase 7 mein calibration naapi jayegi.

## Retriever
- `ask(entity, attribute, at=None)`: abhi ya kisi pichle waqt par jawab.
- `find(color="red", shape="cup")`: kaunsi cheezein.
- `history(entity, attribute)`, `events(...)`, `conflicts(entity)`, `working(seconds)`, `observation(id)`.
- Tasdeeq shuda yaad na ho to `known=False` ("nahi pata"). Har maloom jawab ke saath observation ids.

## Hadein (jaan boojh kar)
- Pakki value badalne ke liye purane saboot jitna naya saboot chahiye. Bohat dekhi cheez ka rang waqai badle to der se manega.
- Ablation ke switches Phase 2 mein. Gate aaj bhi `min_observations=1` se band ho sakta hai.
- Cheez na dikhne se `absent` khud nahi banta; adapter ko bolna parta hai (Phase 3d).

## Tasks
1. Episode tests (rakhi, hili, hati, wapas, milti julti, jhilmil, takrao, nahi pata).
2. `memory/schema.py`, `memory/store.py` (gate), `memory/retriever.py`.
3. Tests pass, review.

# lipu lawa LBTAS — sona pi jan li toki awen, li nanpa wan ala (toki pona)

> **toki lili pi lipu ni:** lipu ni li lipu pi kulupu, li tan nasin NTARI "P2-002". lipu suli li lipu Inli "SPEC.md" (tenpo pi 2026-12-31). ilo sona li pali e lipu ni; kulupu li wile lukin e ona kepeken nasin "P2-002" kipisi "3.1".
>
> **Note:** This is a community rendering under NTARI policy P2-002. The authoritative document is the English original SPEC.md (snapshot 2026-12-31). Machine-assisted draft pending community review per P2-002 section 3.1.
>
> sina lukin e pakala lon toki ni la o pona e ona: o pali e "fork" lon
> <https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale>, o pana e "pull request". pana sina
> li pona tawa mi mute.
>
> **lipu Inli li lawa.** lipu ni li tawa lukin, li tawa ala sona pi nasin lawa: lipu ni li ante tan `SPEC.md` la lipu Inli li lawa. nimi lawa (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY), nimi pi poki sona, nimi sitelen en nimi ilo li awen lon toki Inli, tan ni: ona li lipu lawa pi nasin sama.

---

**kulupu Network Theory Applied Research Institute**
nimi nanpa lipu: P3-014 · nanpa: 0.1 (lipu pi pini ala) · tenpo June 2026
*lipu lawa (normative specification) pi nasin Leveson-Based Trade Assessment Scale. ona li
lipu poka tawa lipu P3-011 v2 (Janus Facing Applications), tawa lipu P3-012 (Agrinet Protocol
Specification), tawa lipu P3-013 (Mycelium). ona li awen lon lawa pi lipu*
nasin JFA (Janus-Facing Architecture) *(lipu nasin pi jan pali, v2.0) en lipu*
Building JFA Software *(v1.0).*

lipu ni li kepeken nimi lawa **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, **MAY**
sama lipu RFC 2119.

---

## 0. nasin LBTAS li seme

nasin LBTAS li **kipisi pi jan sama / kipisi pi sona jan** lon kulupu ilo pi nasin JFA. ona
li **toki awen** — toki ni pi tenpo ale: "mi ike ala e sina" — **ona li nanpa wan ala**.
nasin sona ona li nasin pi jan sona pi awen jan (jan Nancy Leveson): tomo waso li pakala tu
lon tawa 73 la tomo waso ale pi kulupu ni li awen lon ma. mute li toki e sona, taso pana
nanpa pona li mute seme la ona li ken ala weka e ike wan, li ken ala ante e ona tawa nanpa
meso pona.

lon ni la sona pi jan li jo e nasin tu taso lon ijo suli: jan kulupu li **lon nasin pona**
anu **lon pakala pi toki awen**. pana nanpa pi anpa ale lon nasin nanpa, `−1`, **li pakala
sama pi toki awen** — ona li weka lili ala tan nanpa ale pi tenpo ale.

lipu ni li toki e nasin nanpa, e nasin lukin (read model), e nasin awen (invariants):
ilo pali ale pi nasin sama li MUST awen e ona. lipu README li jo e tan; lipu ni li jo e wile.
ilo pali lawa (reference implementations: `lbtas.py`, `.ts`, `.go`, `.rs`) li awen lon lawa
pi lipu ni.

---

## 1. nasin nanpa

pana nanpa li nanpa pi kipisi ala (integer) lon **nasin nanpa pi nanpa 6**,
tan `−1` tawa `+4`:

| nanpa | nimi | kon |
|---|---|---|
| `+4` | Delight | ona li sona e ni lon tenpo open: esun li pini la nasin pali pi jan kepeken en pilin ona li kama ante seme. |
| `+3` | No Negative Consequences | jan li pali e ona tawa ni: ijo li kama ala weka; pona ona li lon sewi pi pona open. |
| `+2` | Basic Satisfaction | ona li lon nasin pona pi kulupu jan; nasin ni li lon sewi pi wile toki. |
| `+1` | Basic Promise | ona li pana e wile toki ale, li pana ala e ijo ante. |
| `0` | Cynical Satisfaction | ona li pali e toki pana open, taso nasin wawa tawa pilin pona li lili anu lon ala. |
| `−1` | No Trust | jan li ike e jan kepeken, anu jan li kepeken ona lon nasin ike, anu ona li kama jo e ijo/pali pi nasin wawa ala anu pi wile ike. |

kule pi nanpa `−1` li ante tan kule pi nanpa `0…+4`: kipisi pona li lukin e *pona ijo*; `−1`
li sitelen e *ike*. ilo pali li MUST lukin e `−1` sama pakala pi toki awen, li lukin ala e
ona sama "wan anpa ala" lon tenpo ale.

---

## 2. mute ale pi pana, li nanpa meso ala lon tenpo ale

sona pi jan li **mute ale pi pana**: mute pi pana nanpa lon nanpa ale (`−1, 0, +1, +2,
+3, +4`) lon poka pi mute ale.

- ilo pali li **MUST NOT** pali anu pana e nanpa meso (average, mean), e nanpa meso pi suli
  ante (weighted score), e nanpa wan taso ale tan pana nanpa, lon ma ale: lon lukin, lon
  lipu pana, lon sitelen lili (badge), lon ilo API.
- mute li lon *poka* pi ijo ike; ona li weka ala e ike lon tenpo ale. ike li awen lon lukin
  lon tenpo ale, lon poka pi mute pana.
- lukin li **SHOULD** pana kin e **nanpa esun**, e **tenpo lon** (tenpo pi pana nanpa open /
  pini): nanpa en tenpo lon li toki kin e sona pi pilin pona.

lukin pi nasin sama: o alasa e ni lon ilo pali: nanpa ale pi pana nanpa li kipisi kepeken
nanpa mute anu seme? poki sona pi nimi `score`/`average`/`rating` li wan e mute ale pi pana
anu seme? ilo pali pona li jo ala e ni. (ilo pali lawa li pana e pakala (throwing error) lon
ma ni: ilo ante li pali e nanpa wan lon ma ni.)

---

## 3. kipisi tan pali jan

sona pi jan li awen **kipisi tan pali jan** — ni li pali pi jan pi kama jo nanpa lon esun
(sama `market_seller`/`market_buyer`, `service_provider`/`service_client`,
`plan_producer`/`plan_backer`), li kama tan kule esun, tan poka pi jan ni. `−1` lon pali wan
li **MUST NOT** jaki e mute ale pi pana lon pali ante. jan wan li ken jo e sona jan mute pi
kipisi tan pali jan lon tenpo sama.

---

## 4. ike li jo e toki; ike li len ala lon tenpo ale

- `−1` li **MUST** jo e **toki pi nimi ≤ 500**; toki ni li pana e tan ona. `−1` li jo ala e
  toki la ona li pona ala tawa lawa; ilo li MUST kama jo ala e ona.
- toki li **lon ma pi jan pi ilo suli taso** (operator-local): ona li awen lon lupa lukin;
  lipu pi nasin insa li toki e nimi ona (li jo ala e ona); ona li awen **ala** lon lipu suli
  pi jan ale lon tenpo ale; ona li tawa **ala** ma ante (federated) lon tenpo ale; jan pi
  lipu ni en jan lawa utala pi jan pi ilo suli taso li ken lukin e ona (P3-013 §6).
- **ijo** pi pana nanpa li **ken ala ante, li kama sin taso** (append-only). ante li lon ala,
  weka tan lipu li lon ala.
- **weka (dismissal) li pana e toki poka, li weka ala e ijo tan lipu lon tenpo ale** (§6):
  ona li weka e ijo tan mute ale pi pana *pi tenpo ni*, taso ijo li awen lon lukin lon monsi
  (downstream), li jo e toki poka ni: **jan seme li weka e ona, li weka tan seme**. lupa
  lukin li **MAY** weka e pilin ike tan ike; ona li **MUST NOT** ken len e ike.

---

## 5. sama tawa poka tu — jan pi poka tu li ken utala

toki awen li **tawa poka tu**. jan pali li pana e `−1` tawa jan kepeken la jan li **ken utala
e ona sama** poka ante.

- jan ale pi kama jo nanpa li **MAY** utala e pana nanpa tawa ona, lon poka **wan anu poka
  ante**.
- ilo li **MUST NOT** sitelen e ni: jan li ken pilin pona tawa kulupu wan (sama jan pi pana
  ijo), taso kulupu ante (sama jan pi pana mani) li ken ike. poka pi wawa suli li lon ala.
- pana ala li ike kin, li lon toki awen (ijo seme li lon *ala* toki awen la o lukin e §8).

---

## 6. lawa utala: weka = toki poka

jan lawa utala (pali ona li **lon ma pi jan pi ilo suli taso**, li lawa ala e poki ale pi jan
ale lon tenpo ale) li lukin e pana nanpa, li sona e ni: ona li tan wile ike. ni la jan lawa
utala li **MAY** weka e pana nanpa ni.

- weka li kama **toki poka sin** lon lipu; ona li ante ala e ijo, li weka ala e ijo tan lipu
  lon tenpo ale (§4, P3-013 §7). ijo weka en toki poka la ona tu li awen lon tenpo ale, li
  lon lukin.
- lukin li pali e mute ale pi pana **pi tenpo ni**, *li kepeken ala* ijo weka, taso ona li
  **pana kin e ijo weka ale**, e jan pi weka ona, e tan ona tawa lukin; jan li utala e pana
  nanpa, taso pana ni li awen la lukin li pana e ni: ona li awen.

---

## 7. nanpa open pi pini tenpo li jo e sitelen

esun li pini, taso jan wan li pana ala e nanpa lon **tenpo pi pana nanpa** ona la ilo li pana
e **nanpa open `+2`** ("Basic Satisfaction"): ilo li lukin e kalama ala sama esun pini pi
toki ike ala — ona li toki pona **ala**, li ike **ala**.

- nanpa open pi pini tenpo li **MUST** jo e ijo tu ni: ona li **tan ilo**
  (`rater_role = system`), li jo e **sitelen pi nanpa open pi pini tenpo**.
- ona li **MUST** jo e **ante pi ken lukin lon mute ale pi pana** tan pana nanpa pi jan toki,
  lon lukin ale (sama weka). ni la kipisi pi sona jan li kama tan kalama ala la jan li pilin
  pakala ala e ni lon tenpo ale: sona ni li kama tan toki jan. lukin li **SHOULD** pana e
  nanpa `defaulted`.
- `+2` li nanpa open awen (ona li suli ala e sona pi jan); `+3` li nanpa ante pi toki lipu.
  ni taso li nanpa pi ken ante lon nasin nanpa.

---

## 8. ona li lawa e ken anu ken ala, li lawa ala e mute

nasin LBTAS li lawa e ni taso: jan kulupu li ken esun kepeken pilin pona **anu seme** — ona
li lawa **ala e mute** lon tenpo ale.

- toki awen li awen e **toki lon, li awen ala e ken pali**: "mi ike ala e sina" li sama ala
  "mi ken pana e ijo pi toki mi."
- jan pi toki lon li ken kama jo e toki pana pi suli seme? **lawa pi suli ni** li **selo**
  (limit), li lon **kipisi esun en sona**, li lon ala nasin LBTAS. selo li **MUST** kama tan
  ijo *ante* tan mute ale pi pana ike (mute esun pona, ken pali pi toki jan, linja open sama).
- ilo pali li **MUST NOT** pali e selo anu sewi pini (ceiling) pi pana mani / pi mani pana
  (credit) tan mute ale pi pana pi nasin LBTAS. nasin pona li ken esun e sewi pini suli la
  mute ale pi pana ike li kama nanpa pi mani pana (credit score) — tomo mani li kama insa
  kepeken lupa monsi. toki awen li lawa e lupa; selo li lawa e suli tomo; o wan ala e ona tu.

---

## 9. linja tawa pini esun

nasin LBTAS li lawa e pana pi mani awen (escrow) la (P3-012 §7): pana nanpa pi jan kepeken li
open e pana mani. `0…+4` li pana e mani awen; `−1` li pana **ala** — ona li awen e mani, li
open e lukin lawa (audit). jan pali li pana e nanpa tawa jan kepeken lon tenpo pi esun pini
la mani li tawa ala. ni li lawa pi *pini esun*; ona li kepeken nasin LBTAS, li kipisi ala pi
nasin nanpa.

---

## 10. ijo awen (guarantees) en ijo awen ala

**ijo awen.** nasin LBTAS pi nasin sama li pana e ike tawa lukin lon tenpo ale, li weka ala e
ike kepeken nanpa meso lon tenpo ale, li awen e ike lon kipisi tan pali jan, li pana e ken pi
toki sin lon poka tu tawa toki utala ale, li ante e pana nanpa pi jan toki tan kalama ala,
tan weka.

**ijo awen ala.** nasin LBTAS li toki e **toki lon, li toki ala e ken pali** (§8), li toki
ala e toki lon pi pali nanpa (computation) pi kama esun (sama: jan li ike e kama wan esun anu
e mani esun) — ni li lon ala pali pi lipu ni; jan li lukin e ona kepeken ken lukin pona,
kepeken weka pi pali lili taso (P3-013 §9).

---

## 11. nasin sama

ijo ni **ale** li lon la ilo pali li lon nasin sama; ante la ona li lon ala nasin sama (iff):

1. pana nanpa li nanpa pi kipisi ala `−1…+4`; ilo li lukin e `−1` sama pakala pi toki awen,
   li lukin ala e ona sama nanpa anpa (§1).
2. sona pi jan li lon lukin sama mute ale pi pana **taso** — nanpa meso (average, mean) li
   lon ala, nanpa wan taso li lon ala, lon ma ale (§2).
3. sona pi jan li **kipisi tan pali jan** (§3).
4. `−1` li wile e toki pi nimi ≤ 500; toki li lon ma pi jan pi ilo suli taso, li lon ala
   poki pi jan ale lon tenpo ale (§4).
5. ijo pi pana nanpa li kama sin taso; weka li **pana e toki poka, li weka ala e ijo tan
   lipu lon tenpo ale**, li awen lon lukin (§4, §6).
6. toki awen li **sama tawa poka tu** — jan li ken utala lon poka tu, kulupu pi wawa suli li
   lon ala (§5).
7. nanpa open pi pini tenpo li `+2`, li **tan ilo, li jo e sitelen**, li jo e ante pi ken
   lukin lon mute ale pi pana (§7).
8. selo anu sewi pini li kama ala tan mute ale pi pana — ona li **lawa e ken anu ken ala, li
   lawa ala e mute** (§8).

---

## 12. lon pi ilo pali (sona taso, lawa ala)

| ijo | lon |
|---|---|
| nasin nanpa pi nanpa 6, nimi (§1) | **Implemented (lon ilo)** (`lbtas.py`/`.ts`/`.go`/`.rs`; lipu README) |
| mute ale pi pana, li nanpa meso ala lon tenpo ale (§2) | **Implemented (lon ilo)** (ilo pali lawa; lon ilo Agrinet la `services/lbtas.js` + `utils/reputation.js` li pana e pakala (throws) lon tenpo ni: jan li wile e nanpa wan) |
| kipisi tan pali jan (§3) | **Implemented in Agrinet (lon ilo Agrinet)** (`ratingRepository.getUserReputation` tawa pali jan wan wan); **delta (ante):** o pana e kipisi tan pali jan tawa ilo pali lawa pi wan taso |
| toki pi nimi ≤ 500 tawa `−1`, lon ma pi jan pi ilo suli taso (§4) | **Implemented in Agrinet (lon ilo Agrinet)** (`rating_narratives`); **delta (ante):** o sitelen e ona lon ilo pali lawa |
| kama sin taso; weka = toki poka (§4, §6) | **Implemented in Agrinet (lon ilo Agrinet)** (`voidById`/`upholdContest`, ijo weka li lon lukin); **delta (ante):** ilo pali lawa |
| utala pi poka tu (§5) | **Implemented in Agrinet (lon ilo Agrinet)** (`contestRating` lon poka tu) |
| nanpa open pi pini tenpo `+2`, li jo e sitelen (§7) | **Implemented in Agrinet (lon ilo Agrinet)** (`applyRatingTimeouts`, nanpa `defaulted`) |
| lawa e ken anu ken ala, li lawa ala e mute (§8) | **Conformant by absence (lon nasin sama tan lon ala)** — selo tan pana nanpa li lon ala lon ma ale |

ilo pali lawa pi wan taso lon ni li pali pona e nasin nanpa, e mute ale pi pana; tenpo lon
ale pi toki awen (lifecycle: kipisi tan pali jan, toki, utala/weka, nanpa open pi pini tenpo)
li pini pona nanpa wan lon ilo monsi (backend) pi ilo Agrinet lon tenpo ni, li kama sama sin
lon ilo pali lawa. o lukin e [CONFORMANCE.md](CONFORMANCE.md) tawa lipu leko pi ilo pali wan
wan (lukin lawa li pini: pakala lawa li lon ala; kipisi tan pali jan li lupa wan taso lon
sitelen ilo pi ilo pali lawa pi wan taso).

---

*kulupu Network Theory Applied Research Institute, Inc. — 501(c)(3) — info@ntari.org*
*lipu pi jan ale (free documentation) lon poki AGPL-3.0 pi jan ale pi pali kulupu ni — ona li tawa lukin, tawa pali sin, tawa utala.*

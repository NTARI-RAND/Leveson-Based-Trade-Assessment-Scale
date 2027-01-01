# lipu pi nasin sama — nasin JFA (Janus-Facing Architecture) (toki pona)

> **toki lili pi lipu ni:** lipu ni li lipu pi kulupu, li tan nasin NTARI "P2-002". lipu suli li lipu Inli "CONFORMANCE.md" (tenpo pi 2026-12-31). ilo sona li pali e lipu ni; kulupu li wile lukin e ona kepeken nasin "P2-002" kipisi "3.1".
>
> **Note:** This is a community rendering under NTARI policy P2-002. The authoritative document is the English original CONFORMANCE.md (snapshot 2026-12-31). Machine-assisted draft pending community review per P2-002 section 3.1.
>
> sina lukin e pakala lon toki ni la o pona e ona: o pali e "fork" lon
> <https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale>, o pana e "pull request". pana sina
> li pona tawa mi mute.
>
> **lipu Inli li lawa.** lipu ni li tawa lukin, li tawa ala sona pi nasin lawa: lipu ni li ante tan `CONFORMANCE.md` la lipu Inli li lawa. nimi lawa (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY), nimi pi poki sona, nimi sitelen en nimi ilo li awen lon toki Inli, tan ni: ona li lipu lawa pi nasin sama.

---

lipu ni la poki lipu li toki e ona sama kepeken nimi pi nasin JFA. ona li toki e ni **lon open**, li toki ala e ijo pi ilo ni taso lon open, tan lawa pi nanpa toki pi nasin JFA. toki ale pi nasin sama li jo e linja tawa ilo, tawa lukin: ilo ni en lukin ni li wawa e toki ni. linja li lon ala la sitelen li toki e ni: toki ni li ijo pi tenpo lili (stand-in). toki pi linja ala li toki esun.

nasin ni li **nasin JFA (Janus-Facing Architecture)** — lipu wan pi nasin ilo pi kulupu NTARI. ona li lipu pi jan ale (free documentation) lon poki AGPL-3.0 pi jan ale pi pali kulupu ni.

## toki pi pali

nasin LBTAS li **nasin nanpa lukin** (assessment scale) lon **kipisi pi toki awen** (covenant layer) pi nasin JFA: sona pi jan li toki awen ni: "mi ike ala e sina." sona ni li awen kepeken mute ale pi pana — ona li nanpa wan ala lon tenpo ale. nasin sona ona li nasin pi jan sona pi awen jan (jan Leveson): ike li ijo wan pi tenpo wan, li mute nanpa ala: jan o pana e ona tawa lukin, o lili ala e ona kepeken nanpa meso. tomo waso li pakala tu lon tawa 73 la tomo waso ale pi kulupu ni li awen lon ma. nasin nanpa ni li tawa ma ale: esun pi kepeken ona li kama jo e ona, li sona e kon ona lon ma pi esun ni.

| nimi pi poki lipu ni | pali lon nasin JFA |
|---|---|
| nasin nanpa pi sewi anpa (ordinal) pi nanpa 6 (−1..+4) | nimi pi pana nanpa lon toki awen; nimi ale li jo e kon; **−1 li pakala sama pi toki awen** |
| `{distribution, total}` | sona pi jan li awen kepeken nasin ni, tan wile pi nasin JFA: mute lon nanpa ale li lon poka pi mute ale |
| pana nanpa tawa poka tu (bidirectional rating) | toki awen li sama tawa jan tu pi esun wan |
| mute ale pi pana lon kulupu wan wan (per-category distributions) | lukin lon linja jan wan (relation-scoped reads) (ona li kama ala nanpa wan lon tenpo ale) |

## nasin awen (invariants) en linja ona — lon `main` (v2.0.0)

| nasin awen (nasin JFA) | ilo lon ni | lukin |
|---|---|---|
| sona pi jan li MUST NOT kama nanpa wan kepeken nanpa meso | ilo API lukin (read API) pi nanpa v2.0.0 li pana e `{distribution, total}` tawa kulupu wan wan; `system_average` en `category_averages` en lipu nimi pi jan pali lon nasin pi nanpa meso li **weka** | lipu CHANGELOG 2.0.0 (ante pakala, breaking); toki lili (comment) lon sitelen ilo li toki e wan pi sona jan; nasin pi nanpa meso li lon ala tawa kepeken |
| **pana nanpa pi anpa ale li pakala sama pi toki awen** | −1 ("No Trust") li ijo ike wan pi tenpo wan; ona li awen lon lukin lon tenpo ale lon mute ale pi pana, lon poka pi mute ante ale | sijelo pi mute ale pi pana; pali nanpa pi weka ike li lon ala |
| toki awen li **sama tawa poka tu** pi esun wan | ona li tawa poka tu tan nasin: esun wan li ken pana e pana nanpa tu, jan pali↔jan kepeken, nasin nanpa sama li lon poka tu | toki kon pi nasin nanpa; ilo API |
| nasin nanpa li **jo e kon, li nasin pi sewi anpa** — ona li ni ala: linja nanpa pi lupa ala (continuous axis) | nanpa ale li jo e toki kon wan; nanpa pi kipisi ala (integers) −1..+4 | lipu leko lawa lon lipu CLAUDE.md; lukin pi pona nanpa (validation) |
| sona pi jan li lawa e **ken anu ken ala**, li lawa ala e **mute** lon tenpo ale | poki ilo li pali ala e selo pi mani pana (credit limit), e nanpa wawa (weight), e sewi pini (ceiling) tan mute ale pi pana — ilo API pi pali ni li lon ala | sinpin API (API surface) |
| **ona li ken ala tawa ma ante, tan nasin open** | sona li lon ma ilo wan wan; poki ilo li jo ala e nimi jan pi ma ilo mute, li jo ala e nasin pi kama insa | sinpin API |
| **lukin mute ante lon ilo pali mute** | ilo pali lawa tu tu (reference implementations: Go, Python, Rust, TypeScript) li wile awen sama — sitelen ilo ante li pali e nasin wan; sitelen wan li wile ala e sitelen ante | lawa pi awen sama lon lipu CLAUDE.md; o lukin e ijo pi tenpo lili |

## ijo li lon ala pali ni tan wile

nasin pi utala toki — pana pi toki utala, lawa utala, weka kepeken toki poka (dismissal-as-annotation), pini awen (seal) — li ijo pi **kipisi sona en kipisi pi utala toki** lon ma ilo pi kepeken ona, li ijo ala pi poki ilo ni. nasin LBTAS li pana e nimi, e mute ale pi pana; kipisi sona li pana e ken pi toki sin. ma ilo pi kepeken ona li kama jo e nasin nanpa, taso ona li jo ala e linja pi toki utala pi ken toki sin la ona li pali ala e toki awen.

## ijo pi tenpo lili en ijo awen pi pini ala

- **kulupu nanpa lukin pi ilo pali ale (golden vectors) li wile, li lupa awen ala lon tenpo ni.** sama pi ilo pali tu tu li lawa toki; lukin jan li wawa e ona. kulupu wan pi nanpa lukin tawa ilo pali ale li pakala e ilo CI lon tenpo pi tawa ante (nasin pi poki lipu pi nasin insa); ni li lukin pi wile awen. ona li lon ala la lukin jan taso li wawa e sama; sitelen li toki e ni.
- **ken pi toki sin tawa jan lawa utala** li pakala pi poka tu sama (symmetry breach) pi nasin JFA, li jo e nimi — jan li kama jo e pana nanpa, taso ona li ken ala toki sin. ona li lawa e kipisi pi utala toki lon ma ilo pi kepeken ona; poki ilo ni o len ala e ona kepeken nasin pi pana nanpa pi ken ala toki sin.
- **nasin kule pi linja jan** (trade / adjudication-conduct / verdict-satisfaction) li lon ni kepeken mute ale pi pana lon kulupu wan wan taso; nasin wawa ale pi linja jan kule li lawa lon kipisi sona pi ma ilo pi kepeken ona.

## toki pi ijo wile

poki ilo pi pini linja (leaf library): ona li wile ala e ilo insa (coordinator), e lupa lukin (front end), e ilo pali pi kipisi sona. esun pi kepeken ona li wile e ona; ona li wile ala e esun ni.

## toki pi ilo ni taso (lon pini, tan lawa pi nanpa toki)

esun wan wan li kama jo e ona lon supa esun (economic level). ma ilo pi kepeken ona li awen e nanpa pi ilo pana (released version); nasin v2 pi mute ale pi pana li supa anpa tawa kama jo sin ale.

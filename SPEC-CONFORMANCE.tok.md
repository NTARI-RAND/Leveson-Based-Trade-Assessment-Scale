# lipu awen pi nasin sama pi linja nanpa LBTAS (toki pona)

> **toki lili pi lipu ni:** lipu ni li lipu pi kulupu, li tan nasin NTARI "P2-002". lipu suli li lipu Inli "SPEC-CONFORMANCE.md" (tenpo pi 2026-12-31). ilo sona li pali e lipu ni; kulupu li wile lukin e ona kepeken nasin "P2-002" kipisi "3.1".
>
> **Note:** This is a community rendering under NTARI policy P2-002. The authoritative document is the English original SPEC-CONFORMANCE.md (snapshot 2026-12-31). Machine-assisted draft pending community review per P2-002 section 3.1.
>
> sina lukin e pakala lon toki ni la o pona e ona: o pali e "fork" lon
> <https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale>, o pana e "pull request". pana sina
> li pona tawa mi mute.
>
> **lipu Inli li lawa.** lipu ni li tawa lukin, li tawa ala sona pi nasin lawa: lipu ni li ante tan `SPEC-CONFORMANCE.md` la lipu Inli li lawa. nimi lawa (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY), nimi pi poki sona, nimi sitelen en nimi ilo li awen lon toki Inli, tan ni: ona li lipu lawa pi nasin sama.

---

lon pi tenpo ni (status) pi ilo wan wan (implementation), tawa lipu [`SPEC.md`](SPEC.md)
(P3-014). tan nasin JFA la lipu ni li pana e lon ni kepeken toki pi len ala (plainly), li
pali ala sama ni: lupa li lon ala (performing the absence of a gap).

**lukin pini (audited):** 2026-07-01, tawa lipu SPEC v0.1. **pini lukin (result):** pakala
lawa (violation) li lon ala — nanpa meso li lon ma ala, nimi nanpa (label) li tawa ala
tan nasin ona (drift), selo (limit) li kama ala tan mute pi pana ike (harm distribution).

sona sitelen (legend): **yes** = ona li lon ilo (implemented) · **no** = ona li lon ala
lon tenpo ni (lon kipisi pi lipu ilo, code-level) · **app** = ijo pi ilo kepeken pi jan pi
ilo suli (operator-app concern); lipu li toki e ona, taso ona li lon ala ilo pi lipu sama
pi ona taso (standalone reference impl).

## lipu leko (matrix)

| # | nasin awen (SPEC §) | py | ts | go | rs | Agrinet¹ |
|---|---|:--:|:--:|:--:|:--:|:--:|
| 1 | linja nanpa (scale) −1..+4 li jo e nimi nanpa pi ante ala (§1) | yes | yes | yes | yes | yes |
| 2 | mute pana (distribution); nanpa meso ala lon tenpo ale (§2) | yes | yes | yes | yes | yes² |
| 3 | sona jan (reputation) lon ma pi nasin pali wan wan (role-scoped) (§3) | no | no | no | no | yes |
| 4 | −1 li jo e toki suli (narrative) ≤500w; toki ni li lon poka pi jan pi ilo suli taso (operator-local) (§4) | app | app | app | app | yes |
| 5 | kama suli taso (append-only); toki weka (dismissal) li pana e toki lon poka, li weka ala e sitelen lon tenpo ale (§4, §6) | app | app | app | app | yes |
| 6 | sama lon poka tu (symmetric) — poka tu li ken utala (contestable) (§5) | app | app | app | app | yes |
| 7 | tenpo li pini la nanpa open li +2 (timeout default); ona li tan ilo (system-attributed) & li jo e sitelen (marked) (§7) | app | app | app | app | yes |
| 8 | ona li lawa e ni: ken anu ken ala; ona li lawa ala e mute (§8) | yes | yes | yes | yes | yes |

¹ Agrinet = `services/lbtas.js` + `repositories/ratingRepository.js` lon `NTARI-RAND/Agrinet`.
² ilo Agrinet li **pana kin e pakala** (throws) lon tenpo ale ni: ijo li wile e nanpa wan taso pi sona jan (single-number reputation score) (`utils/reputation.js`).

## kipisi wan wan li jo e pali seme

linja nanpa en nasin pi lukin sona pi mute pana (distribution read-model) li
**insa pi nasin nanpa** (algorithm core) — ilo ale pi lipu sama (reference implementation)
li jo e ona; ilo luka ale li sama lon nimi nanpa luka wan (Delight, No Negative
Consequences, Basic Satisfaction, Basic Promise, Cynical Satisfaction, No Trust); tawa tan
nasin li lon ala.

ijo ante pi tenpo ale pi toki awen, tan open tawa pini (covenant lifecycle), li tu lon
kipisi wan wan:

- **lon kipisi pi lipu ilo; ona li ijo pi ilo pi lipu sama:** linja nanpa en mute pana
  (§1, §2), en **ma pi nasin pali** (role-scoping) (§3). ma pi nasin pali — ni li kipisi e
  mute pana kepeken nasin pali pi poka ni: ona li kama jo e nanpa (rated party) — li
  nasin awen wan taso pi kipisi pi lipu ilo ni: ona li lon ala ilo pi
  lipu sama pi ona taso lon tenpo ni; ona li lon ale lon ilo Agrinet, li pona sin pi lukin
  awen (tracked enhancement) tawa py/ts/go/rs.
- **ijo pi ilo kepeken pi jan pi ilo suli; ni li pona: lipu li *toki* e ona, ilo pi lipu
  sama li pali ala e ona:** toki suli pi nimi ≤500 en awen ona lon poka pi jan pi ilo suli
  (§4), ijo kama pi kama suli taso (append-only event) en toki weka sama toki lon poka
  (dismissal-as-annotation) (§4, §6), utala tan poka tu (bidirectional contest) (§5), en
  nanpa open lon pini pi lupa tenpo pi pana nanpa (rating-window timeout default) (§7).
  ijo ni li wile e poki pi sona awen (datastore), e nasin pali pi jan pi lawa utala
  (adjudicator role), e ilo tenpo (clock) — ona li lon poka pi jan pi ilo suli
  (ilo Agrinet); ona li pali e ona ale (realize).

## lupa pi toki lon (honest gaps)

- **ma pi nasin pali lon py/ts/go/rs** — ona li lon ala ilo lon tenpo ni (jan li lukin
  awen e ona, tracked). lukin sona insa (core read) li sona ala e nasin pali
  (role-agnostic); jan pi ilo suli li wile e mute pana tawa nasin pali wan wan
  (per-role distribution) la ona li pali sama ilo Agrinet.
- ilo ala li pali e nanpa meso, li pana e nanpa wan taso (single score), li kama jo e selo
  tan mute pi pana ike — nasin awen ni ale li awen lon: pakala ona li ken pali sin e
  kulupu pi sona mani jan (credit bureau).

## lukin sona pi tenpo pini lon lupa API pi jan pi ilo suli (operator API history reads)

ilo `api/` li pana e sona pi tenpo pini (history) lon ma pi poka wan (party) en pi nasin
pali wan taso (lipu SPEC §§2–3). toki pana ale (response), pi kipisi lipu anu pi kipisi
lipu ala (paged or unpaged), li jo e mute pana ale pi tenpo ni
(complete active distribution), e nanpa mute, e sitelen tenpo (counts/timestamps), e
`dismissed_distribution` pi nanpa luka wan (six-level), e `harm_index` ni: ona li toki e
−1 ale, e toki weka ale kepeken nasin lon ona (state) en toki tan pi toki weka ni
(dismissal explanation) (§§4, 6). kulupu pi ijo kama pi sona mute taso
(detailed event array) li kama kipisi lipu. lipu alasa ni (index) li awen pana lukin e
sitelen pi pini tenpo (timeout marker) tawa nanpa open pi toki weka (dismissed default)
lon weka tan lipu wan pi tenpo ni (§7); toki poka utala en toki poka pi awen nanpa
(contest/uphold annotation) li awen lon (§5). toki lili (summary), lipu alasa en kulupu
ijo (array) li kepeken sitelen wan pi tenpo wan pi ilo SQLite (snapshot).
ilo pi toki wile (client) li MUST pana lukin e mute pana tu, e lipu alasa ale pi pana ike
(full harm index) tan lipu wan ale, li MUST NOT pana lukin e lipu wan sama sona ale pi
tenpo pini.

wan (binding): `python -m unittest api.test_history -v` (awen lukin lon weka tan lipu wan
(off-page accountability), nanpa luka wan ale pi toki weka (dismissal count), tu lon poka
en lon nasin pali (party/role isolation), toki poka (annotation), sitelen tu pi ma lipu
(cursor), sona suli pi tenpo pini (large history) en sitelen mute pi tenpo sama
(concurrent write)); `python -m unittest api.test_initialization -v` (selo pi nasin pi
lipu leko (schema boundary) lon tenpo open (startup) en lon tenpo pi toki wile
(request-time)). o pali e lukin ni lon ilo tawa ante (separate process). lukin ni pi lupa
API li kama tan luka jan (by hand) tawa tenpo ni: ilo CI li pali e lukin ilo `api/`; lipu
ni li toki ala e ni: lukin ilo pi lupa API li lon ilo pi tomo ante
(hosted API-test coverage). o lukin e
[lawa pi lupa API en selo pi ken ilo](api/HISTORY.md). toki ni pi ilo ni
(implementation note) li ante ala e lipu leko pi kulupu lipu pi ona taso
(standalone-library matrix) lon sewi.

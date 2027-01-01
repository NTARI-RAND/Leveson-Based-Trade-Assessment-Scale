> Traduction communautaire (brouillon) — politique NTARI P2-002, Diffusion multilingue mondiale. Source : SPEC-CONFORMANCE.md (original anglais, instantané du 2026-12-31). Brouillon communautaire assisté par machine, en attente de relecture par le mainteneur régional conformément à P2-002 §3.1. Les spécifications techniques essentielles restent en anglais conformément au §2.2.
>
> Vous avez remarqué une erreur de traduction ? N'hésitez pas à la corriger
> vous-même : forkez le dépôt <https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale> et
> ouvrez une pull request. Les corrections de traduction sont des
> contributions précieuses, tout autant que le code.

> L'original anglais est normatif. Cette traduction est proposée pour la lecture, non pour l'interprétation : là où elle diverge de `SPEC-CONFORMANCE.md`, l'anglais prévaut. Les mots-clés normatifs (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY), les noms de champs, les libellés et les identifiants sont conservés en anglais, car ils constituent le contrat de conformité.

# Registre de conformité LBTAS

Statut de chaque implémentation au regard de [`SPEC.md`](SPEC.md) (P3-014). Conformément
à la méthode JFA, ce document expose le statut sans détour plutôt que de mettre en scène
l'absence de lacune.

**Audité :** 2026-07-01 au regard de SPEC v0.1. **Résultat :** aucune violation — aucun
calcul de moyenne nulle part, aucune dérive des libellés, aucune limite dérivée de la
distribution des préjudices.

Légende : **yes** = implémenté · **no** = pas encore (niveau code) · **app** =
préoccupation de l'application de l'opérateur, documentée mais non implémentée dans une
implémentation de référence autonome.

## Matrice

| # | Invariant (§ de SPEC) | py | ts | go | rs | Agrinet¹ |
|---|---|:--:|:--:|:--:|:--:|:--:|
| 1 | Échelle −1..+4 avec les libellés exacts (§1) | yes | yes | yes | yes | yes |
| 2 | Distribution, jamais une moyenne (§2) | yes | yes | yes | yes | yes² |
| 3 | Réputation délimitée par rôle (§3) | no | no | no | no | yes |
| 4 | −1 porte un récit ≤500 mots, local à l'opérateur (§4) | app | app | app | app | yes |
| 5 | En ajout seul ; le rejet annote, n'efface jamais (§4, §6) | app | app | app | app | yes |
| 6 | Symétrique — contestable dans les deux sens (§5) | app | app | app | app | yes |
| 7 | Valeur par défaut +2 à l'expiration du délai, attribuée au système & marquée (§7) | app | app | app | app | yes |
| 8 | Décide si, non combien (§8) | yes | yes | yes | yes | yes |

¹ Agrinet = `services/lbtas.js` + `repositories/ratingRepository.js` dans `NTARI-RAND/Agrinet`.
² Agrinet, en outre, **lève une exception** si jamais un score de réputation à chiffre unique est demandé (`utils/reputation.js`).

## Ce dont chaque couche est responsable

L'échelle et le modèle de lecture de la distribution sont le **cœur algorithmique** —
chaque implémentation de référence les porte, et les cinq s'accordent sur les six libellés
(Delight, No Negative Consequences, Basic Satisfaction, Basic Promise, Cynical
Satisfaction, No Trust) sans aucune dérive.

Le reste du cycle de vie du pacte se répartit par couche :

- **Niveau code, relève d'une implémentation de référence :** l'échelle et la distribution
  (§1, §2), ainsi que la **délimitation par rôle** (§3). La délimitation par rôle —
  indexer la distribution selon le rôle de la partie notée — est le seul invariant de
  niveau code qui ne figure pas encore dans les implémentations de référence autonomes ;
  elle est entièrement implémentée dans Agrinet et constitue l'amélioration suivie pour
  py/ts/go/rs.
- **Préoccupations de l'application de l'opérateur, à juste titre *documentées* mais non
  implémentées dans une implémentation de référence :** le récit de ≤500 mots et son
  stockage local à l'opérateur (§4), les événements en ajout seul avec le rejet sous forme
  d'annotation (§4, §6), la contestation bidirectionnelle (§5) et la valeur par défaut à
  l'expiration de la fenêtre de notation (§7). Elles exigent un magasin de données, un
  rôle d'arbitre et une horloge — elles vivent dans l'opérateur (Agrinet), qui les réalise
  toutes.

## Lacunes honnêtes

- **Délimitation par rôle dans py/ts/go/rs** — pas encore implémentée (suivie). Les
  lectures du cœur sont indépendantes du rôle ; un opérateur qui a besoin de distributions
  par rôle procède comme le fait Agrinet.
- Aucune implémentation ne calcule de moyenne, n'expose de score unique ni ne dérive de
  limite à partir de la distribution des préjudices — les invariants dont la violation
  reconstruirait l'agence d'évaluation du crédit tiennent tous.

## Lectures d'historique de l'API de l'opérateur

L'implémentation `api/` délimite les historiques par partie et par rôle (SPEC §§2–3).
Chaque réponse, paginée ou non, porte la distribution active complète, les
décomptes/horodatages, la `dismissed_distribution` à six niveaux et le `harm_index` qui
nomme chaque −1 et chaque rejet avec son état et l'explication du rejet (§§4, 6). Seuls
les tableaux détaillés d'événements sont paginés. L'index garde visibles les marqueurs
d'expiration du délai pour les valeurs par défaut rejetées hors de la page courante (§7),
et les annotations de contestation/maintien restent disponibles (§5). Les résumés,
l'index et les tableaux partagent un même instantané SQLite. Les clients MUST afficher
les deux distributions et l'index complet des préjudices depuis n'importe quelle page, et
MUST NOT présenter une page comme l'historique entier.

Rattachements : `python -m unittest api.test_history -v` (redevabilité hors page, les six
décomptes de rejets, isolation par partie/rôle, annotations, les deux curseurs, historique
volumineux et écritures concurrentes) ; `python -m unittest api.test_initialization -v`
(frontière de schéma au démarrage et au moment de la requête). Exécutez-les dans des
processus séparés. Ces vérifications de l'API sont lancées à la main jusqu'à ce que la CI
exécute les tests `api/` ; aucune couverture hébergée des tests de l'API n'est affirmée.
Voir [Contrat de l'API et limites de ressources](api/HISTORY.md). Cette note
d'implémentation ne modifie pas la matrice des bibliothèques autonomes ci-dessus.

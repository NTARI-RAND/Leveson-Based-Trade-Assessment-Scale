> Traducción comunitaria (borrador) — Política P2-002 de NTARI, Difusión Multilingüe Global. Fuente: SPEC-CONFORMANCE.md (original en inglés, instantánea del 2026-12-31). Borrador comunitario asistido por máquina, pendiente de revisión por mantenedores regionales conforme a P2-002 §3.1. Las especificaciones técnicas centrales permanecen en inglés conforme a §2.2.
>
> ¿Encontraste un error en esta traducción? Tu corrección es una contribución
> bienvenida y valorada: haz un fork del repositorio y abre un pull request en
> <https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale>.

> **El original en inglés es normativo.** Esta traducción se ofrece para lectura, no para interpretación: donde difiera de `SPEC-CONFORMANCE.md`, rige el inglés. Las palabras clave normativas (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY), los nombres de campos, las etiquetas y los identificadores se mantienen en inglés porque constituyen el contrato de conformidad.

# Registro de conformidad de LBTAS

Estado de cada implementación frente a [`SPEC.md`](SPEC.md) (P3-014). Conforme al método
de JFA, aquí se entrega el estado llanamente en lugar de escenificar la ausencia de una
brecha.

**Auditado:** 2026-07-01 frente a SPEC v0.1. **Resultado:** ninguna violación — ningún
promedio en ninguna parte, ninguna deriva de etiquetas, ningún límite derivado de la
distribución de daño.

Leyenda: **yes** = implementado · **no** = aún no (a nivel de código) · **app** = asunto
de la aplicación del operador, documentado, no implementado en una implementación de
referencia independiente.

## Matriz

| # | Invariante (SPEC §) | py | ts | go | rs | Agrinet¹ |
|---|---|:--:|:--:|:--:|:--:|:--:|
| 1 | Escala −1..+4 con etiquetas exactas (§1) | yes | yes | yes | yes | yes |
| 2 | Distribución, nunca un promedio (§2) | yes | yes | yes | yes | yes² |
| 3 | Reputación delimitada por rol (§3) | no | no | no | no | yes |
| 4 | −1 lleva una narrativa ≤500 palabras, local del operador (§4) | app | app | app | app | yes |
| 5 | Solo adición; la desestimación anota, nunca borra (§4, §6) | app | app | app | app | yes |
| 6 | Simétrica — impugnable en ambos sentidos (§5) | app | app | app | app | yes |
| 7 | Valor por defecto +2 al vencer el plazo, atribuido al sistema y marcado (§7) | app | app | app | app | yes |
| 8 | Decide si, no cuánto (§8) | yes | yes | yes | yes | yes |

¹ Agrinet = `services/lbtas.js` + `repositories/ratingRepository.js` en `NTARI-RAND/Agrinet`.
² Agrinet además **lanza una excepción** si alguna vez se solicita una puntuación de reputación de un solo número (`utils/reputation.js`).

## De qué es responsable cada capa

La escala y el modelo de lectura de la distribución son el **núcleo del algoritmo** — toda
implementación de referencia los lleva, y las cinco coinciden en las seis etiquetas
(Delight, No Negative Consequences, Basic Satisfaction, Basic Promise, Cynical
Satisfaction, No Trust) sin deriva.

El resto del ciclo de vida del pacto se divide por capa:

- **A nivel de código, corresponde a una implementación de referencia:** la escala y la
  distribución (§1, §2), y la **delimitación por rol** (§3). La delimitación por rol —
  indexar la distribución por el rol de la parte calificada — es el único invariante a
  nivel de código que aún no está en las implementaciones de referencia independientes;
  está plenamente implementada en Agrinet y es la mejora en seguimiento para py/ts/go/rs.
- **Asuntos de la aplicación del operador, correctamente *documentados*, no implementados
  en una implementación de referencia:** la narrativa de ≤500 palabras y su almacenamiento
  local del operador (§4), los eventos de solo adición con la desestimación como anotación
  (§4, §6), la impugnación bidireccional (§5) y el valor por defecto al vencer el plazo de
  la ventana de calificación (§7). Estos requieren un almacén de datos, un rol de
  adjudicador y un reloj — viven en el operador (Agrinet), que los realiza todos.

## Brechas honestas

- **Delimitación por rol en py/ts/go/rs** — aún no implementada (en seguimiento). Las
  lecturas del núcleo son agnósticas respecto al rol; un operador que necesite
  distribuciones por rol lo hace como lo hace Agrinet.
- Ninguna implementación promedia, expone una puntuación única ni deriva un límite de la
  distribución de daño — se cumplen todos los invariantes cuya violación reconstruiría el
  buró de crédito.

## Lecturas de historial de la API del operador

La implementación `api/` delimita los historiales por parte y rol (SPEC §§2–3).
Toda respuesta, paginada o no, lleva la distribución activa completa, los
recuentos/marcas de tiempo, la `dismissed_distribution` de seis niveles y el `harm_index`,
que nombra cada −1 y cada desestimación con su estado y la explicación de la desestimación
(§§4, 6). Solo se paginan los arreglos detallados de eventos. El índice mantiene visibles
los marcadores de vencimiento de plazo de los valores por defecto desestimados que quedan
fuera de la página actual (§7), y las anotaciones de impugnación/ratificación siguen
disponibles (§5). Los resúmenes, el índice y los arreglos comparten una sola instantánea
de SQLite.
Los clientes MUST mostrar ambas distribuciones y el índice de daño completo desde
cualquier página, y MUST NOT presentar una página como el historial completo.

Vínculos: `python -m unittest api.test_history -v` (rendición de cuentas fuera de página,
los seis recuentos de desestimaciones, aislamiento por parte/rol, anotaciones, ambos
cursores, historial grande y escrituras concurrentes);
`python -m unittest api.test_initialization -v` (frontera del esquema en el arranque y en
el momento de la solicitud). Ejecútalos en procesos separados. Estas verificaciones de la
API se ejecutan a mano hasta que CI ejecute las pruebas de `api/`; no se afirma ninguna
cobertura alojada de pruebas de la API. Véase
[Contrato de la API y límites de recursos](api/HISTORY.md). Esta nota de implementación no
cambia la matriz de bibliotecas independientes de más arriba.

> Tradução comunitária (rascunho) — Política NTARI P2-002, Transmissão Multilíngue Global (Global Multilingual Broadcast). Fonte: SPEC-CONFORMANCE.md (original em inglês, snapshot de 2026-12-31). Rascunho comunitário assistido por máquina, pendente de revisão por mantenedor regional conforme P2-002 §3.1. As especificações técnicas centrais permanecem em inglês conforme §2.2.
>
> Notou algum erro nesta tradução? Correções de tradução são contribuições
> valiosas e muito bem-vindas: faça um fork do repositório e abra um pull
> request em <https://github.com/NTARI-RAND/Leveson-Based-Trade-Assessment-Scale>.

> O original em inglês é normativo. Esta tradução é oferecida para leitura, não para interpretação: onde ela divergir de `SPEC-CONFORMANCE.md`, prevalece o inglês. As palavras-chave normativas (MUST, MUST NOT, SHOULD, SHOULD NOT, MAY), os nomes de campos, os rótulos e os identificadores são mantidos em inglês porque constituem o contrato de conformidade.

# Registro de Conformidade do LBTAS

Situação de cada implementação em relação a [`SPEC.md`](SPEC.md) (P3-014). Conforme o
método da JFA, este registro entrega a situação às claras, em vez de encenar a ausência
de uma lacuna.

**Auditado:** 2026-07-01 em relação à SPEC v0.1. **Resultado:** nenhuma violação — nenhuma
média em parte alguma, nenhuma deriva de rótulos, nenhum limite derivado da distribuição de
danos.

Legenda: **yes** = implementado · **no** = ainda não (nível de código) · **app** = questão
do aplicativo do operador, documentada, não implementada, em uma implementação de
referência autônoma.

## Matriz

| # | Invariante (SPEC §) | py | ts | go | rs | Agrinet¹ |
|---|---|:--:|:--:|:--:|:--:|:--:|
| 1 | Escala −1..+4 com rótulos exatos (§1) | yes | yes | yes | yes | yes |
| 2 | Distribuição, nunca uma média (§2) | yes | yes | yes | yes | yes² |
| 3 | Reputação com escopo por papel (§3) | no | no | no | no | yes |
| 4 | −1 carrega uma narrativa ≤500 palavras, local ao operador (§4) | app | app | app | app | yes |
| 5 | Somente de adição; o indeferimento anota, nunca apaga (§4, §6) | app | app | app | app | yes |
| 6 | Simétrico — contestável nos dois sentidos (§5) | app | app | app | app | yes |
| 7 | Padrão de timeout +2, atribuído ao sistema e marcado (§7) | app | app | app | app | yes |
| 8 | Decide se, não quanto (§8) | yes | yes | yes | yes | yes |

¹ Agrinet = `services/lbtas.js` + `repositories/ratingRepository.js` em `NTARI-RAND/Agrinet`.
² Além disso, o Agrinet **lança uma exceção** se uma pontuação de reputação de número único for alguma vez solicitada (`utils/reputation.js`).

## Pelo que cada camada é responsável

A escala e o modelo de leitura da distribuição são o **núcleo do algoritmo** — toda
implementação de referência os carrega, e todas as cinco concordam nos seis rótulos
(Delight, No Negative Consequences, Basic Satisfaction, Basic Promise,
Cynical Satisfaction, No Trust), sem deriva.

O restante do ciclo de vida do pacto divide-se por camada:

- **Nível de código, pertence a uma implementação de referência:** a escala e a
  distribuição (§1, §2), e o **escopo por papel** (§3). O escopo por papel — indexar a
  distribuição pelo papel da parte avaliada — é a única invariante de nível de código que
  ainda não está nas implementações de referência autônomas; está plenamente implementado
  no Agrinet e é a melhoria rastreada para py/ts/go/rs.
- **Questões do aplicativo do operador, corretamente *documentadas*, não implementadas, em
  uma implementação de referência:** a narrativa de ≤500 palavras e seu armazenamento
  local ao operador (§4), eventos somente de adição com indeferimento como anotação
  (§4, §6), contestação bidirecional (§5) e o padrão de timeout da janela de avaliação
  (§7). Elas exigem um armazenamento de dados, um papel de julgador e um relógio — residem
  no operador (Agrinet), que realiza todas elas.

## Lacunas honestas

- **Escopo por papel em py/ts/go/rs** — ainda não implementado (rastreado). As leituras do
  núcleo são agnósticas quanto ao papel; um operador que precise de distribuições por papel
  faz como o Agrinet faz.
- Nenhuma implementação calcula médias, expõe uma pontuação única ou deriva um limite da
  distribuição de danos — as invariantes cuja violação reconstruiria o birô de crédito se
  mantêm todas.

## Leituras de histórico da API do operador

A implementação `api/` define o escopo dos históricos por parte e papel (SPEC §§2–3).
Toda resposta, paginada ou não, carrega a distribuição ativa completa, contagens/marcas de
tempo, a `dismissed_distribution` de seis níveis e o `harm_index`, que nomeia cada −1 e
cada indeferimento com seu estado e a explicação do indeferimento (§§4, 6). Apenas os
arrays detalhados de eventos são paginados. O índice mantém visíveis os marcadores de
timeout dos padrões indeferidos fora da página atual (§7), e as anotações de
contestação/manutenção continuam disponíveis (§5). Resumos, índice e arrays compartilham
um único instantâneo do SQLite.
Os clientes MUST exibir ambas as distribuições e o índice de danos completo a partir de
qualquer página, e MUST NOT apresentar uma página como o histórico inteiro.

Vínculos: `python -m unittest api.test_history -v` (responsabilização fora da página,
todas as seis contagens de indeferimento, isolamento por parte/papel, anotações, ambos os
cursores, histórico grande e gravações concorrentes);
`python -m unittest api.test_initialization -v` (fronteira de esquema na inicialização e
no momento da requisição). Execute-os em processos separados. Essas verificações da API
são executadas à mão até que a CI execute os testes de `api/`; não se alega nenhuma
cobertura hospedada de testes da API. Consulte
[Contrato da API e limites de recursos](api/HISTORY.md). Esta nota de implementação não
altera a matriz de bibliotecas autônomas acima.

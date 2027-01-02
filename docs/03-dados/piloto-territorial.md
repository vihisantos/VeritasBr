# Piloto territorial, issue #15, corte parcial

**Issue:** #15, corte parcial, a issue segue aberta e o piloto não está
no ar. **Base:** cadastro de entes da #11
(`cadastro-entes-federativos.md`), catálogo de fontes e proveniência da
#12 (`catalogo-fontes-proveniencia.md`), ingestão federal da #13
(`ingestao-federal.md`) e páginas públicas da #14. Este documento define
o recorte do piloto, os critérios explícitos de cobertura e qualidade
por tipo de registro e o indicador de cobertura calculável que acompanha
o conteúdo quando ele for publicado.

## Recorte do piloto

O recorte é a **região geográfica imediata de Piracicaba**, divisão
territorial oficial do IBGE, e não uma lista montada à mão nem um raio
em quilômetros. Critério objetivo e reproduzível: pertence ao piloto
todo município que a fonte oficial lista na região imediata de código
`350040` na data da conferência. Se a divisão oficial mudar, o recorte
muda com ela e a mudança é registrada, nunca ajustada em silêncio.

- **Fonte oficial:** IBGE, API de Localidades, mesma fonte aprovada no
  catálogo da #12 como `ibge-localidades`, ficha em
  `docs/06-fontes/inventario-fontes-oficiais.md`.
- **URLs conferidas ao vivo em 01/01/2027** (America/Sao_Paulo),
  respostas HTTP 200:
  - `https://servicodados.ibge.gov.br/api/v1/localidades/municipios/3538709`
  - `https://servicodados.ibge.gov.br/api/v1/localidades/regioes-imediatas/350040`
  - `https://servicodados.ibge.gov.br/api/v1/localidades/regioes-imediatas/350040/municipios`
- **Piracicaba:** código IBGE `3538709`, UF SP, região imediata
  `350040` Piracicaba, região intermediária `3510` Campinas.
- **Composição conferida:** 11 municípios.

| Código IBGE | Município |
| --- | --- |
| 3500600 | Águas de São Pedro |
| 3510401 | Capivari |
| 3511706 | Charqueada |
| 3526407 | Laranjal Paulista |
| 3530904 | Mombuca |
| 3538709 | Piracicaba |
| 3542107 | Rafard |
| 3544004 | Rio das Pedras |
| 3545159 | Saltinho |
| 3547007 | Santa Maria da Serra |
| 3550407 | São Pedro |

O retrato datado vive em código em `apps/api/app/piloto/cobertura.py`
(`RECORTE_PILOTO`, com URL da fonte e data da conferência) para o
denominador do indicador ser o mesmo no documento, no cálculo e nos
testes. Antes de publicar qualquer conteúdo do piloto, a composição é
reconferida na URL oficial e, se mudar, o retrato e este documento são
atualizados no mesmo corte.

## Indicador de cobertura

`apps/api/app/piloto/cobertura.py` é um módulo puro, sem rede, sem
banco, sem rota registrada e sem migration. Para cada tipo de registro
ele recebe o conjunto esperado (denominador vindo de fonte oficial) e o
conjunto observado e devolve status, razão, faltantes, duplicados e
inesperados nomeados e o texto de divulgação que acompanha o conteúdo.

Regras que valem como código, com testes em
`apps/api/tests/test_piloto_cobertura.py`:

- **`complete` só com correspondência exata:** todos os esperados
  presentes uma única vez, sem faltante, sem duplicado e sem registro
  fora do recorte. Razão 1,0 com duplicado continua `partial`, porque
  duplicidade é defeito de qualidade e não some atrás do percentual.
- **`partial` sempre nomeado:** a divulgação lista os códigos
  faltantes, duplicados e inesperados. Cobertura parcial nunca é
  vendida como completa nem resumida só pelo percentual.
- **`unknown` nunca vira número:** sem denominador conhecido ou ainda
  sem observação, o status é `unknown` e razão e percentual são
  ausentes. Valor ausente nunca é estimado nem preenchido com zero;
  zero só aparece quando houve observação e nada do esperado estava
  presente.
- **Duplicado não mascara ausência:** a razão conta registros únicos
  presentes sobre o esperado; o duplicado é nomeado à parte.
- **Complementar não derruba o principal:** no resumo do piloto, o
  status principal depende só dos tipos principais. Tipo complementar
  parcial ou desconhecido não apaga nem rebaixa o indicador principal,
  mas impede declarar o piloto inteiro completo e fica nomeado na
  divulgação.
- **Entrada inválida é recusada:** denominador vazio, identificador em
  branco ou duplicado no conjunto esperado e tipo repetido no resumo
  levantam erro nomeado em vez de produzir indicador falso.

## Critérios por tipo de registro

Cobertura mede presença contra o denominador; qualidade é gate
separado e nenhum percentual, sozinho, declara um registro publicável.
Os mesmos critérios valem para os 11 municípios, sem exceção por
tamanho, partido ou governo.

### Cadastro de entes, tipo principal

- Denominador: os 11 códigos IBGE do recorte acima.
- Numerador: municípios do recorte presentes no cadastro da #11 com
  código IBGE em `external_identifiers`, nome e hierarquia `part_of`
  para a UF.
- Qualidade: proveniência da coleta registrada, versão em `draft` não
  conta como aprovada nem publicável, vigência desconhecida declarada
  como `not_provided_by_source` e nunca estimada, duplicidade de código
  é defeito nomeado.
- Estado medido em 02/01/2027: `complete`, 11 de 11 municípios do
  recorte presentes no artefato da coleta ao vivo descrita na seção
  de medição abaixo, com nome e hierarquia conferidos. Sem artefato
  fornecido ou provisionado a medição volta a `unknown` nomeado,
  porque o artefato da coleta de medição não está provisionado no
  ambiente servido.

### Fontes, tipo principal

- Denominador: fontes do catálogo da #12 aplicáveis ao piloto, cada uma
  com ficha, URL oficial e status explícito.
- Numerador: fontes com status de aprovada para ingestão inicial e
  cobertura declarada na ficha.
- Qualidade: fonte inventariada não conta como aprovada, aprovação
  nunca é inferida, licença e atribuição registradas, cobertura parcial
  da fonte nomeada na ficha, como os 5.570 de 5.571 da IBGE
  Localidades com a exclusão nomeada de Brasília.
- Estado medido em 02/01/2027: `partial`, 1 de 13 fontes aplicáveis
  aprovada, só `ibge-localidades`. As 12 não aprovadas vão nomeadas
  na seção de medição abaixo, conjuntos do TSE seguem inventariados
  e não aprovados, sem aprovação por inferência.

### Ingestão, tipo principal

- Denominador: coletas esperadas das fontes aprovadas aplicáveis ao
  piloto, na cadência registrada de cada fonte.
- Numerador: coletas íntegras do pipeline da #13 com bruto e SHA-256
  guardados, relatório de qualidade e carga ligada à proveniência.
- Qualidade: falha de gate, rede, JSON ou validação produz alerta e
  nenhuma carga, nunca publicação parcial; falha de campo complementar
  não derruba o registro principal; diretório de coleta reutilizado é
  recusado.
- Estado medido em 02/01/2027: coleta nacional íntegra registrada na
  medição abaixo, com bruto, SHA-256 e relatório de qualidade, mas o
  indicador segue `unknown` nomeado, porque a fonte aprovada não
  declara calendário fixo e agendamento real e banco provisionado
  seguem pendentes na #13. Coleta íntegra é evidência, não
  percentual.

### Páginas públicas, tipo complementar

- Denominador: páginas previstas para o piloto, uma por município do
  recorte mais as páginas de metodologia, fontes e correções da #14.
- Numerador: páginas no ar exibindo somente dado com fonte rastreável e
  o indicador de cobertura junto do conteúdo.
- Qualidade: página sem dado aprovado não entra no ar com conteúdo
  inventado, ausência é declarada na própria página, correção tem canal
  e registro, acessibilidade e leitura em tela pequena conferidas no
  renderizado.
- Estado neste corte: metodologia, fontes e correções existem; página
  por município do piloto não existe e o indicador ainda não é
  publicado junto de conteúdo nenhum, indicador `unknown`. Por ser
  complementar, isso não rebaixa os tipos principais, mas o piloto não
  se declara completo nem no ar enquanto faltar. A página pública do
  recorte, `/piloto` em `apps/web`, entrou em corte posterior da #15,
  ver seção própria abaixo, sem mudar este estado, o indicador segue
  `unknown` e página por município segue faltando.

## Página pública do recorte, corte da #15 em 01/01/2027

A rota pública estática `/piloto` em `apps/web` apresenta o recorte
deste documento, região imediata de Piracicaba `350040`, intermediária
`3510` Campinas, SP, os 11 municípios com código IBGE, as três URLs
oficiais da fonte e a data do retrato, os critérios de cobertura e
qualidade por tipo de registro resumidos com referência a este
documento e o indicador de cobertura no estado honesto atual,
`unknown` por tipo, numerador não medido e nenhum percentual exibido.
A página exibe retrato datado, não consulta a fonte em tempo de
execução, e declara isso. Não publica dado de orçamento, saúde,
educação ou eleição, não compara nem ordena municípios e declara a
ausência de página por município em vez de preenchê-la.

Antes deste corte a composição foi reconferida ao vivo na API de
Localidades do IBGE em 01/01/2027 (America/Sao_Paulo), HTTP 200 nas
três URLs da seção do recorte, com o mesmo conjunto de 11 municípios,
código e nome, do retrato. A resposta da lista de municípios teve o
mesmo SHA-256 da conferência anterior,
`6dfae7ae44f1f77648db29a54854763fc1fab36c1a64a39d748c59fa56ea0f5f`,
ou seja, nenhuma divergência do retrato foi encontrada. Divergência
futura para a publicação e atualiza retrato, página e este documento
no mesmo corte.

Este corte entrega a página do recorte e não fecha a issue #15, o
piloto não entra no ar completo. Naquele corte restavam os follow-ups
`medicao-do-numerador`, entregue depois no corte de 02/01/2027 abaixo,
`indicador-junto-do-conteudo` com o indicador medido acompanhando cada
conteúdo, `reconferencia-do-recorte` periódica e a página por
município dentro de `pagina-publica-do-piloto`.

## Medição do numerador, corte da #15 em 02/01/2027

`apps/api/app/piloto/numerador.py` liga o módulo puro de cobertura aos
artefatos reais existentes, o artefato normalizado da ingestão do IBGE
consumido pela API de entes da #11, o catálogo da #12 e o resumo de
execução do pipeline da #13, sem rede, banco, rota ou migration no
módulo. Sem artefato de cadastro ou sem resumo de execução o tipo é
`unknown` nomeado, nunca zero. Artefato fora da forma conhecida, sem
proveniência da fonte oficial ou com validação reprovada é recusado
com erro nomeado, e município do recorte com nome ou pai divergente
não conta como presente, fica nomeado como defeito e como faltante.
Município nacional fora do recorte não é inesperado, está fora do
escopo da medição.

Endurecimento da proveniência no mesmo corte, antes de qualquer
exposição do indicador: proveniência conferida por forma não basta.
As URLs da coleta têm de ser exatamente os dois endpoints oficiais do
loader da #11, cada SHA-256 amarrado à sua URL, a data de coleta um
instante ISO 8601 parseável com fuso, e relatório de qualidade
presente no artefato precisa estar aprovado e coerente com a mesma
coleta, fonte, instante e hashes, reprovado recusa a medição mesmo
com a validação aprovada. Resumo de execução íntegro só aceita os
artefatos brutos oficiais vinculados, data de coleta registrada,
etapa final de carga e `publishable` falso, como o pipeline da #13
grava. Catálogo passado por parâmetro traz exatamente os slugs
registrados, sem remover nem acrescentar entrada, não promove fonte
a aprovada nem muda o tipo de entrada registrada, porque remover
fonte não aprovada encolheria o denominador e venderia cobertura
parcial como completa; só rebaixamento conservador de status segue
aceito, e aprovação é mudança editorial revisada no catálogo da
#12. O motivo do `unknown` da ingestão é
derivado da cadência registrada e do estado declarado de agendamento
e banco, sem texto fixo envelhecendo quando a #13 avançar, e mesmo
sem pendência o indicador segue `unknown` até as coletas esperadas no
período serem fornecidas. Nada disso expõe indicador novo, a página
`/piloto` segue em `unknown` até o follow-up
`indicador-junto-do-conteudo`.

A medição foi executada de verdade em 02/01/2027
(America/Sao_Paulo) contra a fonte oficial ao vivo, rodando o pipeline
da #13 sobre `ibge-localidades` e medindo o artefato produzido:

- **Cadastro, `complete`, 11 de 11:** os 11 municípios do recorte
  presentes com nome e hierarquia para a UF conferidos, sem
  faltantes, duplicados ou defeitos. Coleta registrada em
  `2027-01-02T07:03:47.934119+00:00`, artefato com 5.598 entes e
  5.570 municípios em âmbito nacional, cobertura nacional parcial
  nomeada de 5.570 de 5.571 com a exclusão de Brasília (`5300108`),
  fora do recorte. Brutos com SHA-256
  `7ca1368dea3af83cba1af84ae8a7e88f1173c97586831d086cc8b3c1ba9c6596`
  no endpoint de estados e
  `cf005d0277172793bc3c3409a926aeae307dff6a3468d75c7edf8ffb7b49cf7a`
  no endpoint de municípios. Este `complete` vale para o artefato
  medido, ele não afirma artefato provisionado no ambiente servido,
  onde a API de entes segue sem artefato configurado e a medição sem
  artefato é `unknown`.
- **Fontes, `partial`, 1 de 13:** denominador é o catálogo inteiro
  fora o portal fonte-mãe do TSE, 14 entradas menos o portal, porque
  nenhuma ficha declara aplicabilidade territorial ao recorte e
  esconder fonte pendente venderia completude falsa. Aprovada só
  `ibge-localidades`. Não aprovadas nomeadas, `ibge-malhas` e
  `ibge-series-estatisticas` em `pending_evaluation` e os 10
  conjuntos do TSE em `inventoried_not_approved`,
  `tse-candidatos-2026`, `tse-resultados-2026`,
  `tse-prestacao-contas-eleitorais-2026`,
  `tse-prestacao-contas-partidarias-2026`, `tse-partido-2026`,
  `tse-eleitorado-2026`, `tse-comparecimento-abstencao-2026`,
  `tse-pesquisas-eleitorais-2026`, `tse-codigos-uf-municipios` e
  `tse-boletim-urna-2026`. Aprovação nunca é inferida de inventário.
- **Ingestão, `unknown` nomeado:** a coleta da medição foi íntegra,
  pipeline `succeeded`, carga gerável, relatório de qualidade
  aprovado e brutos com SHA-256, com versões nascendo `draft` e sem
  ser publicável sem revisão própria. O indicador não vira número
  porque o denominador é coletas esperadas na cadência registrada e
  `ibge-localidades` declara não ter calendário fixo, além de
  agendamento real e banco provisionado seguirem pendentes na #13.
- **Resumo principal, `partial`:** cadastro completo no artefato
  medido não apaga fontes parciais nem ingestão desconhecida, o
  piloto não se declara completo nem no ar e a issue #15 segue
  aberta. A página `/piloto` segue exibindo `unknown` até o
  follow-up `indicador-junto-do-conteudo` ligar o indicador medido
  ao conteúdo, divergência declarada em vez de escondida.
- **Reconferência do recorte na mesma medição:** a URL oficial da
  região imediata respondeu HTTP 200 com o mesmo SHA-256 das
  conferências anteriores,
  `6dfae7ae44f1f77648db29a54854763fc1fab36c1a64a39d748c59fa56ea0f5f`,
  e o mesmo conjunto de 11 municípios, código e nome, do retrato.

## Limitações declaradas e follow-ups nomeados

Este corte define recorte, critérios e cálculo. Ele não põe o piloto no
ar e não fecha a issue #15:

- **`pagina-publica-do-piloto`:** página do recorte entregue em
  `/piloto` no corte de 01/01/2027, ver seção própria acima. Resta a
  página por município em `apps/web`, consumindo dado aprovado, sem
  conteúdo inventado.
- **`indicador-junto-do-conteudo`:** publicar o indicador calculado
  junto de cada conteúdo do piloto, com faltantes nomeados, ligando o
  módulo puro a uma rota ou à página quando houver dado medido. A
  proveniência da medição já foi endurecida e vinculada antes dessa
  exposição, ver seção da medição do numerador.
- **`medicao-do-numerador`:** entregue no corte de 02/01/2027, ver
  seção própria acima. Resta provisionar o artefato medido no
  ambiente servido e repetir a medição a cada coleta nova, sem
  reaproveitar número velho como medição atual.
- **`reconferencia-do-recorte`:** reconferir a composição da região
  imediata na API oficial antes da publicação e sempre que o IBGE
  atualizar a divisão territorial.
- Banco provisionado, agendamento real da coleta e aprovação de novas
  fontes, como os conjuntos eleitorais do TSE, seguem nos follow-ups
  das issues #12 e #13, sem atalho por este documento.

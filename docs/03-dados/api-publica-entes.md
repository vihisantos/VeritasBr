# API pública de entes federativos

Corte parcial da issue #11. A issue não fecha neste corte.

## O que serve

Endpoints somente leitura sobre o cadastro de entes federativos
(cadastro-entes-federativos.md), servindo o artefato normalizado
produzido pela ingestão federal (ingestao-federal.md), o
`normalizado.json` no formato de `to_dataset`, com proveniência,
validação e registros. O caminho do artefato é configurável pela
variável de ambiente `VERITASBR_ENTES_DATASET_PATH`. Sem banco neste
corte e sem rota de escrita, escrita retorna 405.

- `GET /entes`, lista paginada. Parâmetros, `tipo` com `union`,
  `state`, `federal_district` ou `municipality`, sem distinguir
  caixa, `uf` com sigla ou
  código de 2 dígitos, servindo a própria UF e os municípios dela,
  `pagina` a partir de 1 e `por_pagina` de 1 a 200, padrão 50.
  Ordenação determinística por tipo, código IBGE e nome.
- `GET /entes/{codigo}`, detalhe por código IBGE de UF, 2 dígitos,
  ou de município, 7 dígitos, com ente pai, contagem de filhos e
  vigência como registrada. A União não tem código IBGE e nenhum é
  inventado para ela, o detalhe dela é pelo alias declarado
  `GET /entes/uniao`.

## Proveniência e cobertura

Toda resposta de dado carrega o bloco `dataset` com a proveniência
registrada no artefato, nome e URLs da fonte oficial, data da coleta
e sha256 do conteúdo coletado, e o rótulo de dado publicado sustentado
por essa proveniência.

O gate serve só a forma conhecida que a ingestão produz e recusa o
resto com 503, preferindo não servir a servir dado torto. Proveniência
exige a fonte oficial IBGE Localidades, as URLs dos endpoints de
estados e municípios, sha256 dos dois endpoints e coleta com fuso em
data plausível e não futura. Validação exige aprovação sem erros,
contagens de carregados completas e iguais aos registros, contagens
da fonte iguais a carregados mais excluídos e a exclusão nomeada de
Brasília bem formada. Hierarquia e composição são revalidadas,
exatamente uma União sem pai e um Distrito Federal no código 53, UFs
no conjunto real de códigos e siglas, município filho do estado do
prefixo do código IBGE e vigência só na forma ausente que a fonte
informa, nula com precisão `unknown` e motivo
`not_provided_by_source`. Campo extra, contagem ausente ou booleana,
exclusão malformada e vigência inventada também recusam o artefato.

Limite nomeado, o gate confere a forma conhecida da proveniência e
das contagens, ele não autentica o arquivo provisionado pelo
operador. Quem provisiona o artefato responde pela origem dele, e
nenhuma resposta desta API afirma autenticação além da proveniência
registrada conferida nessa forma.

Cobertura parcial nunca é vendida como completa. Na coleta real do
IBGE Localidades são 5.570 municípios servidos de 5.571 localidades
do endpoint de municípios, com Brasília (5300108) como exclusão
nomeada, porque Brasília não é município e o Distrito Federal (53)
já é o ente distrital. A resposta declara a cobertura parcial com a
exclusão nomeada, e `GET /entes/5300108` retorna 404 estruturado
nomeando a exclusão. Valor ausente nunca é estimado, vigência que a
fonte não informou vai nula com precisão `unknown` e motivo
`not_provided_by_source`.

## Erros

Erros são estruturados em `error.code` e `error.message`.

- 422, código IBGE fora do formato, filtro de tipo ou UF inválido e
  paginação não inteira ou fora dos limites, sempre no formato
  estruturado `error.code`.
- 404, ente ou UF fora do cadastro servido e código de exclusão
  nomeada, com o motivo da exclusão.
- 503, nenhum artefato válido carregado, não configurado, não
  encontrado ou inválido, com `dataset.status` indisponível e sem
  rótulo de dado publicado. Lista vazia nunca finge ausência de dado
  nem presença dele.

## Limitações e follow-ups nomeados

- Página pública web de ente segue follow-up, este corte é só a API.
- Provisionar o artefato normalizado no ambiente servido, ou ligar a
  leitura ao PostgreSQL provisionado, é follow-up operacional. Sem
  artefato configurado, `/entes` responde 503 honesto.
- Vigência histórica, regiões e supersessão de entes seguem
  follow-ups do cadastro, a fonte reflete a base vigente da coleta.
- Busca textual por nome de ente é follow-up, neste corte há filtro
  por tipo e UF e detalhe por código.
- A API pública formal, com versionamento e contrato externo, segue
  fora desta etapa conforme a ADR 0008, documentação interativa e
  OpenAPI continuam desabilitados.
- Página além do fim retorna lista vazia com o total preservado, sem
  teto de página declarado neste corte, e `total_paginas` é 0 quando
  o filtro retorna total 0. As duas convenções ficam nomeadas para o
  contrato futuro da ADR 0008.

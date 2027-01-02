# Interface pública de fontes, issue #12, corte parcial

Este corte expõe o catálogo de fontes já mergeado
(`apps/api/app/catalog`, ver
`docs/03-dados/catalogo-fontes-proveniencia.md`) por endpoints públicos
somente leitura da API. Ele não fecha a issue #12: o rótulo junto de
cada dado publicado e o vínculo fino entre dado, coleta e fonte
seguem como trabalho restante. A página pública de fontes passou a
consumir estes endpoints em corte posterior, ver a seção própria
abaixo.

## Endpoints

Todos `GET`, sem banco, sem segredo e sem rota de escrita, servindo o
catálogo real importado de `app.catalog`, sem dado duplicado à mão.

- `GET /fontes`, lista das fontes e conjuntos do catálogo com slug,
  nome, publicador, tipo, status real, fonte-mãe quando houver, URL
  oficial ou motivo de ausência, cobertura, `doc_ref` e se a entrada
  sustenta atribuição pública de catálogo.
- `GET /fontes/{slug}`, ficha completa da entrada como está no
  catálogo, incluindo escopo, licença ou motivo de ausência,
  periodicidade ou motivo de ausência, limitações conhecidas, cobertura
  e o bloco `public_label`.
- `GET /fontes/{slug}/rotulo`, só o bloco `public_label` da entrada.
- Slug fora do catálogo retorna `404` estruturado com
  `error.code` igual a `source_not_found`. Escrita em qualquer rota
  retorna `405`.

## Status e rótulo

O status vai como está no catálogo, sem promoção por inferência. Neste
corte só IBGE Localidades está `approved_initial_ingestion`, com
cobertura parcial nomeada de 5.570 de 5.571 municípios e Brasília como
exclusão nomeada. Os conjuntos do TSE estão
`inventoried_not_approved` e as demais entradas do IBGE estão
`pending_evaluation`.

Só fonte aprovada ganha atribuição pública de catálogo em
`public_label.label`, com nome, publicador, status, `doc_ref`, URL
oficial e texto de cobertura. Fonte não aprovada retorna
`public_label.available` falso, `label` nulo, o status explícito e o
motivo `source_not_approved_for_publication`, e o endpoint de rótulo
responde `403` com `error.code` igual a `public_label_refused`. Nenhuma
resposta finge aprovação de fonte inventariada ou pendente.

Cobertura parcial e ausências nomeadas são expostas como estão no
catálogo. Valor ausente nunca é estimado nem preenchido, URL, licença
ou periodicidade ausentes seguem nulas com o motivo de ausência do
vocabulário controlado, e cobertura desconhecida não carrega contagem.

## Limitações

- A atribuição de catálogo não é o rótulo de um dado publicado. Esse
  rótulo exige o registro de proveniência com coleta registrada em
  `bruto.ingestion_runs`, conforme `public_source_label` em
  `app.catalog.models`, e o catálogo sozinho não o sustenta. Por isso
  toda resposta declara `published_data_label_available` falso neste
  corte, para a aprovada com o motivo
  `requires_provenance_record_with_registered_collection`, sem fabricar
  coleta, hash ou transformação.
- Não há paginação, filtro nem busca, o catálogo deste corte tem 14
  entradas e a lista inteira cabe numa resposta.

## Página pública de fontes, corte posterior da #12

A rota `/fontes` de `apps/web` consome no servidor `GET /fontes` e
`GET /fontes/ibge-localidades/rotulo` da API própria, pela mesma
`VERITASBR_API_BASE_URL` de servidor das páginas de ente e da busca,
sem segredo no navegador. A resposta só é exibida se conferir campo a
campo com o catálogo conhecido deste corte, as 14 entradas na ordem
do catálogo, só IBGE Localidades aprovada com cobertura parcial
5.570 de 5.571 municípios e Brasília como exclusão nomeada, os
conjuntos do TSE inventariados e não aprovados explícitos, as demais
entradas do IBGE pendentes de avaliação, URL oficial ou motivo de
ausência como estão e atribuição pública de catálogo só na aprovada.
O rótulo da aprovada precisa declarar
`published_data_label_available` falso com o motivo de proveniência,
atribuição de catálogo nunca é apresentada como rótulo de dado
publicado. Campo extra, desvio de status, cobertura completa falsa,
redirect, corpo acima do teto ou mensagem de erro da API recusam o
conjunto inteiro como indisponível, sem republicar mensagem interna.

Sem API configurada neste ambiente, ou com resposta fora do contrato,
a página mantém a política de fontes e o inventário documental como
registro do projeto e declara o catálogo ao vivo indisponível, sem
exibir status de fonte de memória. O inventário documental é mais
amplo que o catálogo servido e não define status. Quando o catálogo
mudar de forma legítima, a forma conhecida do cliente web atualiza no
mesmo movimento, senão a página mostra indisponível em vez de exibir
status não conferido. Registro das páginas públicas em
`docs/04-tecnologia/paginas-publicas-metodologia-fontes-correcoes.md`.
- A API segue sem documentação interativa nem OpenAPI, conforme a
  ADR 0008, e sem autenticação, por só servir dado público do catálogo.

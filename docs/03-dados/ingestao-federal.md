# Ingestão federal, primeiro pipeline

**Issue:** #13, corte parcial, a issue segue aberta. **Base:** cadastro
de entes da #11 (`cadastro-entes-federativos.md`), catálogo de fontes
e proveniência da #12 (`catalogo-fontes-proveniencia.md`) e inventário
de `docs/06-fontes`.

## O que este corte entrega

`apps/api/app/ingestion/pipeline.py`, somente biblioteca padrão,
orquestrando sem reescrever o loader da #11
(`app.ingestion.ibge_localidades`) nem o catálogo da #12
(`app.catalog`):

1. **Gate do catálogo.** Só fonte com status
   `approved_initial_ingestion` e URL oficial coleta. Hoje é só
   `ibge-localidades`. Fonte inventariada (conjuntos TSE), pendente
   (`ibge-malhas`, `ibge-series-estatisticas`) ou fora do catálogo é
   recusada antes de tocar a rede, com alerta estruturado. Fonte
   aprovada sem coletor implementado também é recusada por nome,
   nunca coletada por analogia.
2. **Coleta injetável com bruto íntegro.** O coletor recebe a URL
   oficial e devolve o corpo bruto; o padrão faz GET https com
   `urllib` e só vai à rede quando chamado. Cada artefato guarda
   SHA-256 do corpo intacto, tamanho, tipo de mídia e URL de origem,
   ligável à ficha do catálogo pelo slug. Replay offline de bruto já
   coletado entra pelo mesmo injetável (`--raw-input-dir`).
3. **Validação reaproveitada.** `transform` do loader valida formato,
   duplicidade, hierarquia e a composição esperada do cadastro (26
   estados, 1 Distrito Federal, piso de sanidade de municípios) sem
   afrouxamento na coleta real. Falha de campo complementar, como a
   hierarquia declarada ausente, não derruba o registro principal.
4. **Relatório de qualidade estruturado.** Contagens da fonte e por
   tipo carregado, cobertura, exclusões nomeadas, ausências com
   motivo do vocabulário controlado, duplicidades por código e erros
   nomeados, junto da transformação aplicada e sua versão.
5. **Artefato de carga determinístico.** Com validação íntegra, o SQL
   de carga do loader ganha, na mesma transação, o vínculo da coleta
   com a ficha do catálogo (`bruto.ingestion_runs.source_id` e
   `source_version_id`, IDs do catálogo da #12) e as linhas de
   `bruto.source_artifacts` com hash, tamanho, licença na captura e
   método de coleta. Rodar de novo com a mesma fonte não duplica.

## Cobertura parcial, nunca vendida como completa

A coleta real de 01/01/2027 contra a API oficial do IBGE carregou
1 União, 26 estados, 1 Distrito Federal e 5.570 municípios de 5.571
registros do endpoint, com Brasília (5300108) como exclusão nomeada,
porque Brasília não é município e o Distrito Federal já é o ente
distrital. O relatório marca `partial` nomeando a falta, com
esperado e observado da própria coleta. Sem exclusão nomeada a
cobertura é `unknown`, nunca `complete`: completude contra o
cadastro real não se prova com a própria resposta do endpoint.
Ausências seguem nomeadas e nunca estimadas: União sem código IBGE
inventado, vigência histórica `not_provided_by_source` e instante de
publicação da fonte não declarado de forma confiável.

## Falha nunca publica parcial

Falha de gate, de rede, de JSON ou de validação produz estado
`failed`, registro de alerta estruturado (`alerta.json` quando há
diretório de saída, com etapa, fonte, erros e ação requerida) e
nenhuma carga: `carga.sql` só existe em execução íntegra, e mesmo
íntegra a carga não é publicável, porque as versões nascem `draft`
e a revisão editorial é etapa própria do modelo. Código de saída da
CLI é 1 em falha, para o agendador enxergar sem ler o relatório. O
relatório de qualidade só é preenchido quando a coleta chega à
validação de composição; falha de gate, de coleta ou de JSON deixa
`quality_report` vazio no resumo, com o alerta estruturado nomeando
etapa, fonte e erros.

## Como rodar

Dry-run é o padrão: sem `--output-dir`, ou com `--dry-run`, nada é
gravado e nenhum banco é acessado, só o resumo estruturado sai.

```bash
cd apps/api
python -m app.ingestion.pipeline --source ibge-localidades --dry-run
python -m app.ingestion.pipeline --source ibge-localidades \
    --output-dir /caminho/da/coleta/2027-01-01
python -m app.ingestion.pipeline --raw-input-dir /caminho/do/bruto
```

Com `--output-dir` a execução grava `raw/estados.json`,
`raw/municipios.json`, `execucao.json` e, só no sucesso,
`carga.sql` e `normalizado.json`; na falha grava `alerta.json` e
nenhuma carga. É um diretório por coleta, garantido pelo código e
não só por convenção: diretório que já contém saída de execução
anterior é recusado antes de qualquer escrita, sem sobrescrever nem
remover nada, e a CLI sai com código 1 nomeando as saídas
encontradas. Recusar em vez de limpar preserva o bruto e o alerta da
coleta anterior e impede `carga.sql` velha ao lado de alerta novo,
`alerta.json` velho após sucesso e par de brutos de coletas
diferentes; nova tentativa, inclusive após falha, usa diretório novo.

## Coleta agendada e vigia de frescor

A fonte não tem calendário fixo, reflete a base vigente, e mudança
territorial é rara. Cadência recomendada para a operação: **semanal,
segunda-feira de manhã (America/Sao_Paulo)**, comparando o hash dos
artefatos com a coleta anterior; hash igual dispensa nova carga, hash
diferente exige leitura do relatório de qualidade antes de aplicar. O
comando agendável é o de `--output-dir` acima, com diretório datado.
Essa cadência é escolha operacional nossa, **não** calendário oficial
do IBGE, e nenhum código a assume como padrão.

A vigia de frescor (`apps/api/app/ingestion/freshness.py`) é a peça
verificável que um agendamento futuro chamaria. Ela lê o
`execucao.json` da última execução registrada, ou o diretório da
coleta que o contém, e avalia contra uma cadência esperada
**configurada por quem chama**, sem valor padrão:

```bash
cd apps/api
python -m app.ingestion.freshness \
    --evidence /caminho/da/coleta/2027-01-01 \
    --cadence-hours 168
```

Estados estruturados em JSON: `fresh` quando a idade da última coleta
íntegra é menor ou igual à cadência configurada, a fronteira exata
conta como fresca; `stale` quando passa, com payload de alerta
nomeando fonte, última coleta bem-sucedida, idade, cadência e motivo;
`unknown` quando não há evidência suficiente, sem registro, arquivo
ilegível ou JSON malformado, resumo fora da forma do pipeline, fonte
não aprovada no catálogo, último registro com falha, coleta datada no
futuro ou cadência ausente ou inválida. Falha de evidência nunca vira
sucesso nem frescor presumido, e frescor não publica nada: a carga
segue `draft` e a cobertura parcial nomeada segue parcial. A CLI sai
com código 0 só em `fresh`; `stale` e `unknown` saem com código 1,
com o payload de alerta no JSON, para o agendador enxergar sem ler o
relatório. Só conta como última coleta bem-sucedida o resumo íntegro
na forma que o pipeline produz, fonte aprovada, etapa final, carga
gerável, não publicável, artefatos brutos oficiais com SHA-256 e
relatório de qualidade aprovado da mesma coleta.

O agendamento real **não** está criado neste corte: nenhum workflow
agendado novo, nenhum agendador provisionado e nenhum canal de alerta
externo, e nenhum fornecedor ou custo é escolhido aqui. Quando Vitor
decidir provedor e custo, o agendamento liga nesta peça sem mudar o
contrato: o agendador roda o pipeline em diretório datado novo, guarda
o `execucao.json` da última execução como evidência retida, roda a
vigia sobre ele com a cadência configurada da operação e entrega o
payload de alerta ao canal que ele aprovar quando o código de saída
for 1. Retenção da evidência e do bruto continua pré-requisito desse
desenho, ver follow-up abaixo. É o follow-up nomeado
`agendamento-real-da-coleta`, que inclui o canal de alerta externo,
hoje inexistente: o alerta é estruturado e o código de saída é 1, mas
ninguém é avisado automaticamente ainda.

## Limitações declaradas e follow-ups nomeados

- **Sem banco provisionado.** Nada aqui conecta em banco nem inventa
  credencial ou fornecedor. `carga.sql` é artefato para aplicação
  manual no PostgreSQL local de desenvolvimento, depois das
  migrations 0001 e 0002. Banco de produção depende de decisão
  própria, conforme a ADR 0004. Follow-up:
  `banco-provisionado-e-aplicacao-automatica`.
- **Sem supersessão de versões.** A carga é idempotente para a mesma
  fonte, mas fonte alterada não substitui versão vigente nem marca a
  anterior como superada; os IDs de versão são determinísticos por
  ente. Follow-up: `supersessao-de-versoes-na-recoleta`.
- **Proveniência fina pendente.** O vínculo é coleta, artefato e
  ficha do catálogo; `normalizado.provenance_records` e
  `transformation_runs` por registro ainda não são gerados.
  Follow-up: `vinculo-fino-de-proveniencia`.
- **Bruto em diretório local.** Não há armazenamento de objetos nem
  política de retenção do bruto. Follow-up:
  `armazenamento-e-retencao-do-bruto`.
- **Uma fonte só.** Só `ibge-localidades` tem coletor. Conjuntos TSE
  seguem inventariados e não aprovados; ingestão eleitoral depende
  de aprovação própria da fonte, nunca por inferência.
- A #13 segue aberta: este corte é o primeiro pipeline, não o
  fechamento da issue.

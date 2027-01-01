# Cadastro de entes federativos, issue #11

Primeira ingestão do projeto: União, 26 estados, Distrito Federal e
municípios com código IBGE, nome, tipo e hierarquia, a partir da fonte
oficial registrada no inventário de fontes. Este documento descreve
fonte, método, cobertura e limitações desta entrega, e o que ainda
falta para a issue #11 fechar.

## Fonte

- **IBGE, API de Localidades**, ficha em
  `docs/06-fontes/inventario-fontes-oficiais.md`, documentação em
  https://servicodados.ibge.gov.br/api/docs/localidades.
- Endpoints usados, públicos e sem chave:
  `GET /api/v1/localidades/estados` e
  `GET /api/v1/localidades/municipios` em `servicodados.ibge.gov.br`.
- Reuso conforme o inventário: dados abertos federais sob a LAI e o
  Decreto nº 8.777/2016, citando o IBGE como fonte; a incerteza de
  licença nomeada registrada no inventário segue valendo e nada aqui a
  resolve.
- A API não informa ETag nem Last-Modified de forma confiável, então
  cada coleta grava o SHA-256 do corpo bruto de cada endpoint para
  detectar mudança, como o inventário recomenda.

## Método

- `db/migrations/0001_entes_federativos.sql` cria o recorte físico
  mínimo do modelo lógico (`modelo-logico-postgresql.md`, seções 5.1 e
  5.2): `bruto.ingestion_runs` com a proveniência da coleta e, em
  `normalizado`, `entities`, `territorial_units`,
  `territorial_unit_versions`, `external_identifiers` e
  `territorial_relations`. Tipos em inglês: `union`, `state`,
  `federal_district`, `municipality`. Ressalva de vocabulário:
  `state`, `federal_district` e `municipality` seguem o modelo
  lógico, mas `union` diverge dele, que lista `country` para o ente
  nacional. A divergência está registrada como follow-up abaixo para
  alinhamento antes de a futura `territorial_unit_types` cobrar
  coerência; ela não é apresentada como se o modelo mandasse `union`.
- `apps/api/app/ingestion/ibge_localidades.py`, só biblioteca padrão,
  sem dependência nova: busca os dois endpoints, valida a integridade,
  transforma e, a pedido, grava JSON normalizado e SQL de carga
  inicial idempotente. Nenhuma rota nova na API, nenhum banco
  provisionado, nenhum segredo.
- O código IBGE vive em `external_identifiers` com emissor `IBGE`
  (`state_code` de 2 dígitos, `municipality_code` de 7), nunca como
  chave primária. O id interno é UUID determinístico derivado da chave
  estável do ente, para a carga ser reproduzível e idempotente.
- Hierarquia em `territorial_relations` com `part_of`: município
  pertence à sua UF, estados e Distrito Federal pertencem à União.
- Versões, identificadores e relações entram como `draft`. Nada desta
  carga se declara aprovado nem publicável; aprovação editorial com
  evidência é etapa própria do modelo e ainda não existe.

## Decisões de honestidade

- **União sem código inventado.** A União entra como ente `union` sem
  linha em `external_identifiers`, porque não tem código IBGE de UF
  nem de município.
- **Distrito Federal é um ente só.** A UF 53 entra como
  `federal_district`. A localidade "Brasília" (5300108), que a API
  lista entre os municípios, não vira município nem duplica o DF: é
  registrada como exclusão nomeada no relatório de validação.
- **Vigência desconhecida, nunca estimada.** A API reflete a base
  vigente e não informa vigência histórica, então `valid_from` e
  `valid_to` ficam nulos, `valid_precision` é `unknown` e
  `absence_reason` é `not_provided_by_source` para todos os entes
  desta carga. Histórico de criação, extinção, fusão e desmembramento
  não é afirmado.
- **Cobertura é a da fonte na data da coleta, com composição
  exigida.** Contagens carregadas são conferidas contra a resposta da
  fonte e contra a composição esperada do cadastro: exatamente 26
  estados e 1 Distrito Federal, fato constitucional estável, e
  municípios acima de um piso de sanidade registrado de 5.000, que
  detecta fonte vazia ou truncada sem fixar a contagem vigente como
  constante de cobertura completa, porque ela muda com o tempo.
  Divergência vira erro nomeado e aborta a carga. Cobertura histórica
  ou completa em sentido amplo não é vendida.
- **Falha de campo complementar não derruba o principal.** A
  hierarquia declarada pela fonte (`microrregiao.mesorregiao.UF`) é
  conferência cruzada: se divergir do prefixo do código, é erro
  nomeado; se estiver ausente, o município segue carregado pelo
  prefixo.

## Validação de integridade

Composição esperada (26 estados, 1 Distrito Federal, municípios
acima do piso de sanidade de 5.000), duplicidade de código e de sigla
de UF, nome em branco, inclusive na localidade Brasília excluída,
formato de código e de sigla, prefixo de UF inexistente, município
sob o Distrito Federal, prefixo divergente da hierarquia declarada e
contagens contra a fonte. Erro de integridade aborta a CLI com código
de saída 1 e nenhuma saída gravada, e a geração de SQL recusa
relatório com erro em vez de gravar carga como `loaded`. Testes em
`apps/api/tests/test_ibge_localidades.py`, com fixtures, sem rede e
sem banco.

## Coleta real de referência

Execução contra a fonte oficial em 01/01/2027, registrada para
conferência; o arquivo bruto e o SQL gerado não são versionados.

- Coletado em `2027-01-01T19:02:11+00:00`.
- SHA-256 de `estados`:
  `7ca1368dea3af83cba1af84ae8a7e88f1173c97586831d086cc8b3c1ba9c6596`.
- SHA-256 de `municipios`:
  `cf005d0277172793bc3c3409a926aeae307dff6a3468d75c7edf8ffb7b49cf7a`.
- Fonte: 27 registros no endpoint de estados, 5.571 no de municípios.
- Carregados: 1 União, 26 estados, 1 Distrito Federal e 5.570
  municípios, com a exclusão nomeada de Brasília (5300108) explicando
  a diferença de 1 no endpoint de municípios. Nenhum erro de
  integridade.

## Como rodar a carga

```bash
cd apps/api
python3 -m app.ingestion.ibge_localidades \
  --output /tmp/entes.json --sql-output /tmp/entes.sql
docker compose up -d db   # na raiz, PostgreSQL só de desenvolvimento
psql "postgresql://veritasbr_dev@localhost:5432/veritasbr_dev" \
  -f db/migrations/0001_entes_federativos.sql -f /tmp/entes.sql
```

A senha é a variável local `POSTGRES_PASSWORD` do seu `.env`. Rodar a
carga de novo com a mesma fonte não duplica linhas.

## Limitações e o que falta para a #11 fechar

Esta entrega é escopo parcial e não fecha a issue #11:

- **Página pública de cada ente** em `apps/web` e endpoint de leitura
  na API ficam como follow-up nomeado: sem banco provisionado e sem
  camada pública aprovada, ligar página ou endpoint agora exigiria
  dado falso ou atalho fora do modelo.
- **Vigência histórica** de cada ente, com fonte própria por período,
  segue pendente; hoje ela é desconhecida e declarada como tal.
- **Evidências, transformações e catálogo de fontes** do modelo
  lógico ainda não têm tabela; a proveniência desta carga é a linha em
  `bruto.ingestion_runs`, e o vínculo fino por registro entra com
  essas tabelas nas issues seguintes.
- **Regiões** (Norte, Nordeste etc.) e divisões intermediárias da API
  não foram modeladas neste recorte.
- **Atualização recorrente** quando a base do IBGE mudar, com
  supersessão de versões e detecção por hash, é trabalho seguinte; a
  carga atual é inicial e idempotente para a mesma fonte.
- **Vocabulário `union` x `country`**: o tipo gravado para a União é
  `union`, mas o modelo lógico lista `country`. Alinhar o termo, no
  código, na migration, nos testes e neste documento, ou registrar a
  decisão de manter `union` no modelo, antes de a futura
  `territorial_unit_types` e de dado gravado em produção cobrarem
  coerência. Renomear agora, sem essa decisão, só trocaria uma
  divergência nomeada por outra.

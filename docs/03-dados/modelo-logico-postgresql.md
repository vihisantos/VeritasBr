# Modelo lógico inicial em PostgreSQL — VERITAS BRASIL

**Status:** Proposta para a issue #7; não é esquema físico aprovado nem autorização para migração.
**Base:** documento fundador VB-DOC-001, princípios institucionais VB-DOC-002, arquitetura VB-DOC-007, modelo conceitual VB-DOC-009, dicionário de entidades VB-DOC-010, proveniência e rastreabilidade VB-DOC-011 e inventário de fontes oficiais da issue #6.
**Escopo desta versão:** entes federativos e território, fontes, artefatos, evidências, ingestão, transformações, afirmações e publicação, com registro de proveniência de ponta a ponta.

Este documento traduz o modelo conceitual para um desenho lógico relacional. Ele define camadas, tabelas, colunas, tipos conceituais, chaves, restrições e índices candidatos. Não contém migração executável: nenhuma tabela deve ser criada em ambiente algum a partir daqui sem aprovação do desenho e sem as decisões da issue #8 que afetam hospedagem, autenticação, busca, preservação e API pública (ver ADR 0001).

## 1. Princípios que o esquema precisa impor

O desenho não é neutro: cada princípio do produto vira uma restrição, uma coluna obrigatória ou uma separação física de camadas.

| Princípio | Como o esquema impõe |
|---|---|
| Fonte rastreável em tudo que publica | Nenhuma projeção da camada pública existe sem apontar para uma afirmação aprovada ou para uma versão de entidade aprovada, carregando ou referenciando por chave a fonte e a evidência (ou a marca visível de exceção, seção 6.2), a cobertura aplicável e a correção aplicável; nenhuma afirmação aprovada existe sem cumprir o requisito de evidência, atribuição e metodologia da sua classe epistemológica (seção 6.2), salvo exceção editorial documentada, registrada e visível na projeção pública |
| Mesmos critérios para todos os partidos e governos | Vocabulários controlados únicos (classificação epistemológica, estados, papéis de evidência) valem para qualquer sujeito; não há coluna, tabela ou regra específica por partido, governo ou pessoa |
| Fato separado de alegação, análise e opinião | Classificação epistemológica é coluna obrigatória da afirmação, com vocabulário controlado, nunca inferida do texto livre |
| Presunção de inocência e direito de resposta | Estados processuais são vocabulário próprio e nunca viram atributo booleano de culpa; contestações e respostas são registros ligados à versão publicada, sem apagar o histórico |
| Privacidade e LGPD | Classificação de dado pessoal acompanha registros e evidências; a camada pública só recebe projeção aprovada, nunca acesso direto às camadas internas |
| Cobertura parcial nunca vendida como completa | Cobertura é dado registrado por conjunto, território e período, com estado explícito; ausência de avaliação de cobertura significa cobertura desconhecida, nunca completa |
| Valor ausente nunca estimado nem preenchido | Ausência é `NULL` com motivo registrado quando o motivo importa; zero, falso e texto vazio nunca representam ausência |
| Falha de dado complementar nunca derruba o principal | Ingestões são independentes por fonte e conjunto; falha ou quarentena de uma fonte não invalida, apaga nem bloqueia a publicação já validada de outra |
| Histórico sem sobrescrita | Correção gera nova versão e marca a anterior como substituída; nada publicado é apagado silenciosamente |
| Identidade estável | Chave primária interna em UUID; códigos oficiais (IBGE, TSE etc.) vivem em tabela própria de identificadores externos, com emissor |

## 2. Camadas (schemas)

Quatro schemas do PostgreSQL, um por camada. A separação em schemas permite conceder acesso por camada: quem publica não escreve no bruto, e o público, quando houver API, só enxerga a camada pública.

| Schema | Camada | Conteúdo | Quem escreve | Quem lê |
|---|---|---|---|---|
| `bruto` | Dado bruto | Execuções de coleta, artefatos capturados e registros como vieram da fonte, sem normalização destrutiva | Coletores | Transformações e auditoria |
| `normalizado` | Dado transformado | Entidades resolvidas (território, organizações, pessoas), catálogo de fontes, evidências localizáveis, transformações, validações e conjuntos versionados | Transformações e curadoria | Editorial e auditoria |
| `editorial` | Interpretação editorial | Afirmações, vínculos afirmação–evidência, conteúdos editoriais, revisões, correções, contestações e respostas | Equipe editorial | Revisão e publicação |
| `publico` | Conteúdo público | Projeções aprovadas e versionadas do que está publicado, com proveniência resumida e cobertura | Processo de publicação | Leitura pública (via aplicação ou API futura) |

Regras entre camadas:

- O fluxo é `bruto → normalizado → editorial → publico`. Nenhuma camada escreve "para trás".
- A camada pública não é uma view direta sobre a editorial: é projeção gravada, para que o que foi publicado em cada momento continue reconstruível mesmo depois de correções, retiradas e reprocessamentos.
- Chaves estrangeiras apontam da camada posterior para a anterior ou dentro da mesma camada, com uma exceção nomeada: o catálogo de fontes (`normalizado.source_publishers`, `normalizado.sources`, `normalizado.source_datasets` e suas versões, seção 5.4) é dado de referência prévio, cadastrado e avaliado antes de qualquer coleta, e por isso `bruto.ingestion_runs` e `bruto.source_artifacts` apontam para ele. Fora essa exceção, nenhuma camada anterior aponta para camada posterior, e o catálogo não guarda dado coletado: só a ficha da fonte.
- Apagar linha de qualquer camada é exceção com fluxo próprio (privacidade ou ordem legal), nunca rotina. O padrão é substituir versão e preservar histórico.

## 3. Convenções gerais

- **Nomes:** tabelas e colunas em inglês, `snake_case`, tabelas no plural, seguindo os nomes de entidade do dicionário VB-DOC-010. Schemas em português, como nomeados acima, por serem as camadas do documento fundador.
- **Chave primária:** `id uuid` gerado pelo VERITAS em toda tabela de entidade ou evento. Nenhum código externo, nome ou sigla é chave primária.
- **Registro de entidades:** `normalizado.entities` é o registro central de identidade (ver seção 5.1). Toda entidade de domínio (unidade territorial, organização, pessoa) tem uma linha ali, o que permite identificadores externos e afirmações apontarem para qualquer sujeito com chave estrangeira de verdade, sem referência polimórfica solta.
- **Temporalidade:** quatro marcos padronizados, conforme VB-DOC-009 e VB-DOC-010:
  - `valid_from` / `valid_to`: validade no mundo real. Tipo `date` quando a precisão é de dia; intervalo semiaberto `[valid_from, valid_to)`, ou seja, `valid_to` é o primeiro dia em que já não vale. Precisão menor que dia usa `valid_precision` (`day`, `month`, `year`, `unknown`) em vez de inventar um dia, com normalização declarada: em precisão de mês, `valid_from` guarda o primeiro dia do mês inicial e `valid_to` o primeiro dia do mês seguinte ao último mês válido, e a leitura e a exibição são por mês e ano, nunca pelo dia gravado; em precisão de ano, `valid_from` guarda 1º de janeiro do ano inicial e `valid_to` 1º de janeiro do ano seguinte ao último ano válido, com leitura e exibição por ano. O dia gravado nesses casos é só fronteira de intervalo, não fato afirmado. Em precisão `unknown`, `valid_from` e `valid_to` são `NULL` com `absence_reason` quando o motivo importar. A não sobreposição de vigência (seção 8) se lê sempre sobre essas fronteiras normalizadas.
  - `recorded_at`: quando o VERITAS registrou a informação (`timestamptz`, sempre em UTC na gravação).
  - `superseded_at`: quando a versão deixou de ser a corrente (`timestamptz`, `NULL` enquanto corrente).
  - `published_at`: quando foi disponibilizado ao público (`timestamptz`, só na camada pública e em registros editoriais publicados).
- **Ausência:** `NULL` significa desconhecido ou não fornecido. Quando a distinção importa para leitura pública, acompanha `absence_reason` com vocabulário controlado: `unknown`, `not_provided_by_source`, `not_applicable`, `withheld_for_privacy`, `not_yet_collected`. `NULL` nunca equivale a zero, falso ou "não se aplica" sem esse registro.
- **Vocabulários controlados:** classificações e estados vivem em uma estrutura única, `normalizado.vocabulary_terms` (`vocabulary_code`, `term_code`, `name`, `definition`, `valid_from`, `valid_to`, `recorded_at`, `superseded_at`), não em enumeração rígida do banco. Tabelas de vocabulário com atributos próprios (tipos territoriais, classes epistemológicas, predicados) seguem a mesma semântica. Colunas guardam o código como `text` com chave estrangeira para o termo. **Código é imutável:** revisão de redação que não muda o significado gera nova versão do termo com o mesmo código, e a definição vigente para uma linha é a do termo na data do `recorded_at` dela; mudança de significado exige código novo, e o código antigo é encerrado por vigência, nunca reaproveitado. É isso que permite referenciar só pelo código sem ambiguidade de versão. `unit_code` também é termo de vocabulário, nunca texto livre.
- **Sem exclusão em cascata:** chaves estrangeiras de proveniência usam comportamento restritivo. Apagar um artefato não pode apagar evidências nem afirmações que apontam para ele.
- **JSON só onde a estrutura é da fonte:** payload bruto e parâmetros de transformação são `jsonb` porque a estrutura pertence à fonte ou à execução. Atributo de domínio com significado próprio vira coluna, nunca chave dentro de JSON.

## 4. Camada bruta (`bruto`)

### 4.1 `bruto.ingestion_runs` — execuções de coleta

Uma linha por execução de coleta de uma fonte ou conjunto.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | Chave primária |
| `source_id` | uuid → `normalizado.sources` | sim | Fonte coletada (identidade, seção 5.4) |
| `source_version_id` | uuid → `normalizado.source_versions` | sim | Versão da ficha da fonte vigente na coleta |
| `source_dataset_id` | uuid → `normalizado.source_datasets` | não | Conjunto específico, quando a fonte tem vários |
| `source_dataset_version_id` | uuid → `normalizado.source_dataset_versions` | não | Versão da ficha do conjunto vigente na coleta; obrigatória quando há `source_dataset_id` |
| `collector_name` | text | sim | Identificação do coletor |
| `collector_version` | text | sim | Versão do coletor executada |
| `requested_parameters` | jsonb | não | Parâmetros da requisição (endpoint, filtros, período), sem segredos; objeto vazio `{}` significa explicitamente "sem parâmetros" |
| `parameters_absence_reason` | text → vocabulário | não | Motivo de os parâmetros não estarem registrados, quando for o caso |
| `started_at` / `finished_at` | timestamptz | sim / não | `finished_at` nulo enquanto executa |
| `status` | text → vocabulário | sim | `running`, `succeeded`, `partial_success`, `failed`, `quarantined` |
| `records_received` / `records_accepted` / `records_quarantined` | integer | não | Contagens da execução; `NULL` se não apuradas, nunca zero presumido |
| `error_summary` | text | não | Resumo de erro sem credenciais nem dado pessoal |
| `recorded_at` | timestamptz | sim | |

Restrições: `finished_at >= started_at`; contagens não negativas; status final exige `finished_at` preenchido. Parâmetros nunca são ambíguos: exatamente um entre `requested_parameters` preenchido (inclusive `{}`) e `parameters_absence_reason` preenchido. Coleta com parâmetros não registrados pode ficar no bruto para auditoria, mas não sustenta publicação até os parâmetros serem reconstruídos e registrados, porque a garantia da issue exige parâmetros da coleta e da transformação reconstruíveis. Uma execução que falha não apaga nem invalida execuções anteriores da mesma fonte, e não bloqueia outras fontes.

### 4.2 `bruto.source_artifacts` — artefatos capturados

Versão específica de documento, página, arquivo ou resposta de API obtida de uma fonte. É a unidade de integridade: o que foi capturado, quando e com qual hash.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `source_id` | uuid → `normalizado.sources` | sim | Identidade da fonte (seção 5.4) |
| `source_version_id` | uuid → `normalizado.source_versions` | sim | Versão da ficha da fonte vigente na captura |
| `source_dataset_id` / `source_dataset_version_id` | uuid → `normalizado.source_datasets` / `source_dataset_versions` | não | Conjunto de onde veio o artefato e versão da ficha dele, quando aplicável; a versão é obrigatória quando há conjunto |
| `ingestion_run_id` | uuid → `bruto.ingestion_runs` | não | Coleta que trouxe o artefato; nulo só para captura manual registrada |
| `origin_url` | text | não | URL ou endereço de origem, quando houver |
| `origin_identifier` | text | não | Identificador do artefato no sistema de origem (ETag, versão, número de edição) |
| `locator_unavailability_reason` | text → vocabulário | não | Motivo registrado de não haver endereço, identificador de origem nem conteúdo preservado localizável |
| `title` | text | não | Título declarado pela fonte |
| `media_type` | text | sim | Formato (JSON, CSV, PDF, XML, HTML) |
| `byte_size` | bigint | não | Tamanho capturado |
| `content_hash` | text | sim | Hash SHA-256 do conteúdo capturado, em hexadecimal |
| `hash_algorithm` | text | sim | `sha256` nesta versão |
| `storage_reference` | text | não | Referência ao conteúdo preservado; onde e como preservar é decisão da #8 |
| `source_published_at` | timestamptz | não | Data declarada de publicação pela fonte |
| `retrieved_at` | timestamptz | sim | Momento da obtenção, em UTC |
| `license_at_capture` | text | não | Licença ou termos vigentes no momento da captura, como registrados no catálogo |
| `capture_method` | text | sim | Método e versão do coletor ou captura manual |
| `personal_data_class` | text → vocabulário | sim | `none`, `personal`, `sensitive`; padrão conservador quando incerto |
| `recorded_at` | timestamptz | sim | |

Restrições e índices: índice em `content_hash` para detectar recaptura idêntica; índice em (`source_id`, `retrieved_at`). `content_hash` tem formato conferido conforme `hash_algorithm` (em `sha256`, 64 caracteres hexadecimais). Hash repetido não funde artefatos automaticamente: duas capturas do mesmo conteúdo em datas distintas são dois fatos de coleta, e a relação entre elas é registrável. O hash comprova integridade do que foi guardado, não veracidade do conteúdo.

**Localizabilidade mínima (gate, não espera a #8):** todo artefato tem ao menos um caminho de localização recuperável, isto é, `origin_url` ou `origin_identifier` preenchido, ou `storage_reference` preenchida, ou, na falta de todos, `locator_unavailability_reason` preenchido registrando por quê. Artefato só com motivo de indisponibilidade fica guardado para auditoria, mas evidência que aponta para ele **não sustenta aprovação nem publicação** de afirmação de nenhuma classe que exija evidência (seção 6.2), porque outra pessoa não conseguiria localizar o suporte, como exigem VB-DOC-011 e VB-DOC-005. Onde e como o conteúdo preservado fica guardado continua decisão da #8; o que este desenho impõe é só que a referência exista ou a indisponibilidade esteja registrada e bloqueie a publicação.

### 4.3 `bruto.raw_records` — registros como vieram

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `ingestion_run_id` | uuid → `bruto.ingestion_runs` | sim | |
| `source_artifact_id` | uuid → `bruto.source_artifacts` | não | Artefato de onde o registro foi extraído, quando aplicável |
| `origin_key` | text | não | Chave do registro na origem, como veio |
| `payload` | jsonb | sim | Registro em representação estruturada, sem normalização destrutiva |
| `payload_hash` | text | sim | Hash do payload para detectar mudança entre coletas |
| `derivation_kind` | text → vocabulário | sim | `as_received` quando a fonte já entrega registro estruturado; `converted_from_artifact` quando o registro foi extraído de artefato em CSV, XML, PDF ou outro formato não JSON |
| `conversion_transformation_run_id` | uuid → `normalizado.transformation_runs` | não | Execução que fez a conversão; obrigatória quando `derivation_kind = converted_from_artifact` |
| `personal_data_class` | text → vocabulário | sim | Classificação LGPD do registro; padrão conservador quando incerto |
| `recorded_at` | timestamptz | sim | |

Restrições: índice em (`ingestion_run_id`, `origin_key`) e em `payload_hash`. Registro convertido não é chamado de "como veio": o original é o artefato em `source_artifacts`, o `payload` é derivado dele e a conversão fica registrada como transformação versionada com parâmetros, entrando na linhagem da seção 5.6. Reexecução de coleta cria novos registros brutos; nunca sobrescreve os anteriores. Correção de interpretação acontece na camada normalizada, não editando o bruto.

### 4.4 `bruto.quarantine_items` — itens retidos

Registros ou artefatos que falharam em validação e aguardam análise, sem travar o restante da coleta.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `ingestion_run_id` | uuid → `bruto.ingestion_runs` | sim | |
| `raw_record_id` | uuid → `bruto.raw_records` | não | Um dos dois alvos |
| `source_artifact_id` | uuid → `bruto.source_artifacts` | não | |
| `reason_code` | text → vocabulário | sim | Motivo da retenção |
| `detail` | text | não | Explicação sem dado pessoal desnecessário |
| `resolution_status` | text → vocabulário | sim | `pending`, `accepted_after_review`, `rejected`, `superseded_by_recollection` |
| `resolved_at` / `resolved_by` | timestamptz / text | não | Quem resolveu e quando |
| `recorded_at` | timestamptz | sim | |

Restrição: exatamente um entre `raw_record_id` e `source_artifact_id` preenchido.

## 5. Camada normalizada (`normalizado`)

### 5.1 Identidade e identificadores externos

**`normalizado.entities`** — registro central de identidade.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | Identidade interna estável |
| `entity_type` | text → vocabulário | sim | `territorial_unit`, `organization`, `person`, `political_organization`, `public_office` etc. |
| `recorded_at` | timestamptz | sim | |
| `merged_into_id` | uuid → `normalizado.entities` | não | Preenchido só após decisão registrada de resolução de identidade; a linha fundida não é apagada |

Regra de subtipo: cada `id` de `entities` aparece em exatamente uma tabela de subtipo (`territorial_units`, `organizations` ou `people`, e futuras equivalentes), e o `entity_type` precisa corresponder a essa tabela. Como a exclusividade cruza tabelas, ela é imposta por validação na criação e conferida periodicamente; o mesmo `id` em dois subtipos é erro bloqueante, não estado válido.

**`normalizado.external_identifiers`** — códigos oficiais e de terceiros, sempre com emissor.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `entity_id` | uuid → `normalizado.entities` | sim | |
| `issuer_code` | text → vocabulário | sim | Emissor do código: `IBGE`, `TSE`, `CAMARA`, `SENADO` etc. |
| `identifier_type` | text | sim | Tipo dentro do emissor: `municipality_code`, `state_code`, `deputy_id` etc. |
| `value` | text | sim | Valor como texto, preservando zeros à esquerda |
| `valid_from` / `valid_to` | date | não | Vigência do código, quando conhecida |
| `evidence_id` | uuid → `normalizado.evidence` | não | Evidência que sustenta a atribuição do código; obrigatória para aprovação |
| `origin_kind`, `transformation_run_id`, `curated_by`, `review_status` | text / uuid / text / text | sim / não / não / sim | Mesma regra de aprovação de versão da seção 5.2; código só é exibido ao público aprovado |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Restrições: unicidade parcial da versão corrente por (`issuer_code`, `identifier_type`, `value`) onde `superseded_at IS NULL`, ou seja, o mesmo código corrente não aponta para duas entidades. Validação de formato é por emissor e tipo, registrada como regra de qualidade, não como verdade universal: por exemplo, código de município do IBGE tem 7 dígitos na base vigente, e essa regra deve ser confirmada contra a fonte antes de virar restrição rígida, para não rejeitar código histórico legítimo. Código do IBGE e código do TSE para o mesmo município coexistem como linhas distintas, cada uma com seu emissor; nenhum substitui o `id` interno.

**`normalizado.identity_resolution_decisions`** — decisões de deduplicação e fusão.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `entity_id` / `related_entity_id` | uuid → `normalizado.entities` | sim | Par avaliado |
| `decision` | text → vocabulário | sim | `same_entity`, `distinct_entities`, `possible_duplicate` |
| `confidence` | text → vocabulário | sim | Grau de confiança registrado, sem número inventado |
| `rationale` | text | sim | Justificativa |
| `evidence_id` | uuid → `normalizado.evidence` | não | Evidência utilizada |
| `decided_by` | text | sim | Responsável |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | Decisão revista gera nova linha |

Homônimos permanecem entidades distintas até haver evidência suficiente. Nome, município ou partido, sozinhos, nunca fundem registros.

### 5.2 Território e entes federativos

Identidade separada de atributos versionados: a unidade continua a mesma quando muda de nome, e a história fica nas versões.

**`normalizado.territorial_units`** — identidade da unidade.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid → `normalizado.entities` | sim | Mesmo `id` do registro central |
| `recorded_at` | timestamptz | sim | |

**`normalizado.territorial_unit_types`** — vocabulário de tipos.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `code` | text | sim | `country`, `state`, `federal_district`, `municipality`, `district` etc. |
| `name` / `definition` | text | sim | |
| `hierarchy_level` | integer | não | Nível hierárquico de referência, quando aplicável |

**`normalizado.territorial_unit_versions`** — atributos da unidade em um período.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `territorial_unit_id` | uuid → `normalizado.territorial_units` | sim | |
| `type_code` | text → `territorial_unit_types` | sim | |
| `official_name` | text | sim | Nome oficial no período |
| `short_name` | text | não | Nome conhecido ou sigla, quando houver |
| `status_code` | text → vocabulário | sim | `active`, `extinct`, `merged`, `split` etc. |
| `valid_from` / `valid_to` | date | não | Vigência no mundo real; `NULL` quando desconhecida |
| `valid_precision` | text | sim | Precisão das datas de validade |
| `absence_reason` | text → vocabulário | não | Motivo de ausência relevante, quando aplicável |
| `evidence_id` | uuid → `normalizado.evidence` | não | Evidência principal da versão; obrigatória para a versão ser aprovada (ver regra de aprovação abaixo) |
| `origin_kind` | text → vocabulário | sim | `ingested_transformation` ou `manual_curation` |
| `transformation_run_id` | uuid → `normalizado.transformation_runs` | não | Transformação que gerou a versão; obrigatória quando `origin_kind = ingested_transformation` |
| `curated_by` | text | não | Responsável pela curadoria; obrigatório quando `origin_kind = manual_curation` |
| `review_status` | text → vocabulário | sim | `draft`, `in_review`, `approved`, `rejected`, `withdrawn`; é aqui que a aprovação da versão fica registrada, junto da decisão em `editorial.review_decisions` com `target_kind = territorial_unit_version` |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

**Regra de aprovação de versão de entidade** (vale para esta tabela e, pelo mesmo desenho, para `organization_versions`, `person_versions`, `territorial_relations`, `organization_relations` e `external_identifiers`, que ganham as mesmas colunas `origin_kind`, `curated_by` e `review_status` quando aplicável): versão só passa a `approved` com decisão de revisão registrada e evidência principal localizável vinculada (seções 4.2 e 5.5), ou com decisão `exception_documented` cuja justificativa vai para a projeção pública (seção 7). Versão vinda de ingestão exige `transformation_run_id` com parâmetros registrados; versão de curadoria manual exige `curated_by` e evidência. Só versão corrente e aprovada alimenta a camada pública; "versão corrente aprovada" não é expressão solta, é `superseded_at IS NULL` e `review_status = approved` com a decisão correspondente.

O código IBGE não é coluna desta tabela: vive em `external_identifiers` com emissor `IBGE`. Assim, recodificação, código histórico e código de outro emissor (TSE) não exigem mudar a identidade nem a versão. Identificador externo exibido ao público também precisa estar aprovado, com evidência ou exceção registrada nos mesmos termos.

**`normalizado.territorial_relations`** — hierarquia e relações históricas.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `child_unit_id` / `parent_unit_id` | uuid → `normalizado.territorial_units` | sim | |
| `relation_type` | text → vocabulário | sim | `part_of`, `succeeded_by`, `split_from`, `merged_into` etc. |
| `valid_from` / `valid_to` | date | não | Vigência da relação |
| `evidence_id` | uuid → `normalizado.evidence` | não | Obrigatória para aprovação |
| `origin_kind`, `transformation_run_id`, `curated_by`, `review_status` | text / uuid / text / text | sim / não / não / sim | Mesma regra de aprovação de versão acima; relação exibida ao público é relação aprovada |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Restrições: `child_unit_id <> parent_unit_id`; `valid_to > valid_from` quando ambos preenchidos. Município pertence a uma UF em um período; fusão e desmembramento são relações com vigência, não reescrita da hierarquia atual sobre o passado.

### 5.3 Organizações, pessoas e vínculos (núcleo mínimo)

Mesmo padrão identidade + versão. Esta versão desenha só o núcleo necessário para afirmações e publicação; orçamento, contratos e processos detalhados terão desenho próprio, conforme VB-DOC-009.

**`normalizado.organizations`** (`id` → `entities`, `recorded_at`) e **`normalizado.organization_versions`**:

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` / `organization_id` | uuid | sim | |
| `official_name` / `known_name` | text | sim / não | |
| `type_code` | text → vocabulário | sim | Órgão, autarquia, casa legislativa, tribunal, partido etc. |
| `federative_sphere` | text → vocabulário | não | `union`, `state`, `federal_district`, `municipality` |
| `branch` | text → vocabulário | não | Poder, quando aplicável |
| `legal_nature` | text | não | Natureza jurídica como declarada, sem presumir |
| `territorial_unit_id` | uuid → `territorial_units` | não | Território de abrangência ou sede, conforme definição registrada |
| `status_code` | text → vocabulário | sim | |
| `valid_from` / `valid_to`, `valid_precision` | date / text | não / sim | |
| `evidence_id`, `transformation_run_id` | uuid | não | Proveniência da versão; evidência obrigatória para aprovação, transformação obrigatória quando `origin_kind = ingested_transformation` |
| `origin_kind`, `curated_by`, `review_status` | text | sim / não / sim | Mesma regra de aprovação de versão da seção 5.2 |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

**`normalizado.organization_relations`** — subordinação, vinculação, sucessão, com vigência e evidência, no mesmo formato de `territorial_relations`.

**`normalizado.people`** (`id` → `entities`, `recorded_at`) e **`normalizado.person_versions`**:

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` / `person_id` | uuid | sim | |
| `public_name` | text | sim | Nome público de atuação |
| `name_variants` | text[] | não | Variantes documentadas |
| `personal_data_class` | text → vocabulário | sim | Classificação LGPD do registro |
| `publication_basis` | text | não | Finalidade e base para publicar; obrigatória quando `personal_data_class` é `personal` ou `sensitive`, e sem ela a versão não é aprovada para publicação |
| `valid_from` / `valid_to`, `valid_precision` | date / text | não / sim | |
| `evidence_id`, `transformation_run_id` | uuid | não | Evidência obrigatória para aprovação; transformação obrigatória quando `origin_kind = ingested_transformation` |
| `origin_kind`, `curated_by`, `review_status` | text | sim / não / sim | Mesma regra de aprovação de versão da seção 5.2 |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Pessoa só entra com atuação pública relevante para o escopo. Dado pessoal sem finalidade pública não é coletado por conveniência, e identificador pessoal sensível não vira `external_identifiers` publicável. Dado classificado `sensitive` nunca entra na camada pública (seção 10).

**Vínculos políticos e cargos** seguem o dicionário VB-DOC-010 e entram como tabelas próprias quando o recorte for aprovado: `person_affiliations` (pessoa, organização política, tipo, vigência, situação, evidência), `public_offices`, `legislative_terms`, `office_holdings` e `appointment_events`. Candidatura, eleição, diplomação, posse e exercício são eventos distintos e nunca colapsam em um campo só. O desenho detalhado dessas tabelas acompanha a ingestão que as alimentar (Câmara e Senado no inventário da #6), sem antecipar campos improvisados aqui.

### 5.4 Catálogo de fontes

Identidade separada de versão, como em território: `source_publishers`, `sources` e `source_datasets` são só identidade estável (`id`, `recorded_at`), e os atributos da ficha vivem em `source_publisher_versions`, `source_versions` e `source_dataset_versions`, com `recorded_at` e `superseded_at`. Ficha revista gera nova linha de versão com `id` próprio, sem trocar a identidade: coletas, artefatos e conjuntos continuam apontando para a mesma fonte, e cada coleta registra também a versão da ficha vigente nela (`source_version_id`, seções 4.1 e 4.2), para a licença e os limites da época continuarem reconstruíveis. A ficha cobre os itens da VB-DOC-011, incluindo responsável institucional, contato, cobertura geográfica declarada e restrições de redistribuição separadas da licença; o inventário da #6 já traz contato e link por fonte, e é aqui que eles ficam guardados.

**`normalizado.source_publishers`** (`id`, `recorded_at`) e **`normalizado.source_publisher_versions`** — quem publica.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` / `publisher_id` | uuid | sim | Versão e identidade do publicador |
| `name` | text | sim | |
| `publisher_type` | text → vocabulário | sim | Órgão federal, casa legislativa, tribunal etc. |
| `federative_sphere` | text → vocabulário | não | |
| `institutional_domain` | text | não | Domínio oficial |
| `institutional_contact` | text | não | Contato institucional público, como apurado no inventário |
| `organization_id` | uuid → `normalizado.organizations` | não | Ligação com a organização, quando ela também é entidade do catálogo |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

**`normalizado.sources`** (`id`, `recorded_at`) e **`normalizado.source_versions`** — canal ou sistema de origem.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` / `source_id` | uuid | sim | Versão e identidade da fonte |
| `publisher_id` | uuid → `source_publishers` | sim | |
| `name` | text | sim | |
| `source_kind` | text → vocabulário | sim | `api`, `portal`, `bulk_download`, `official_gazette`, `document` etc. |
| `base_url` | text | não | Endereço oficial |
| `scope_description` | text | sim | O que a fonte cobre |
| `geographic_coverage_description` | text | não | Cobertura geográfica declarada pela fonte |
| `responsible_institution` / `institutional_contact` | text | não | Responsável institucional e contato, quando identificáveis |
| `update_frequency` | text | não | Periodicidade declarada; `NULL` quando não declarada, sem promessa de frescor |
| `license_summary` | text | não | Licença ou regime de reuso como apurado; ausência registrada é incerteza, não liberdade presumida |
| `redistribution_restrictions` | text | não | Restrições de redistribuição, separadas da licença |
| `terms_url` | text | não | Termos de uso |
| `usage_limits` | text | não | Limites publicados de requisição |
| `known_limitations` | text | não | Limitações, atrasos e lacunas conhecidas |
| `last_assessed_at` / `assessed_by` | timestamptz / text | não | Última avaliação da ficha |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | Ficha revista gera nova versão, mesma identidade |

**`normalizado.source_datasets`** (`id`, `recorded_at`) e **`normalizado.source_dataset_versions`** — conjunto dentro da fonte, porque licença e periodicidade variam por conjunto (caso TSE e dados.gov.br no inventário da #6).

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` / `source_dataset_id` | uuid | sim | Versão e identidade do conjunto |
| `source_id` | uuid → `sources` | sim | |
| `name` | text | sim | |
| `description` | text | não | |
| `format` | text | não | |
| `structure_description` / `schema_version` | text | não | Estrutura e versão de esquema do conjunto, como declaradas |
| `license_summary` | text | não | Licença do conjunto específico, nunca presumida pela fonte |
| `redistribution_restrictions` | text | não | Restrições de redistribuição do conjunto |
| `license_assessed_at` / `license_assessed_by` | timestamptz / text | não | Data e responsável pela avaliação da licença |
| `update_frequency` | text | não | |
| `temporal_coverage_from` / `temporal_coverage_to` | date | não | Cobertura temporal declarada |
| `geographic_coverage_description` | text | não | Cobertura geográfica declarada |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Chave de API nunca é coluna: credencial é segredo fora do banco de dados do produto e fora do repositório.

### 5.5 Evidências

**`normalizado.evidence`** — unidade verificável que sustenta ou contradiz uma afirmação, localizável por outra pessoa.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `source_artifact_id` | uuid → `bruto.source_artifacts` | sim | Artefato onde está o suporte |
| `locator_kind` | text → vocabulário | sim | `pdf_page`, `spreadsheet_range`, `api_record`, `html_section`, `gazette_act`, `table_row` |
| `locator` | jsonb | sim | Localização estruturada com as chaves mínimas do tipo (tabela abaixo); sem elas a evidência não é localizável e não sustenta aprovação |
| `excerpt` | text | não | Trecho proporcional à finalidade, respeitando direitos autorais; quando reproduzir não for permitido, fica só a referência |
| `excerpt_absence_reason` | text → vocabulário | não | Motivo de não haver trecho: `copyright_restriction`, `personal_data`, `structured_record_reference_only` etc. |
| `excerpt_hash` / `excerpt_hash_algorithm` | text | não | Hash do trecho e algoritmo; obrigatórios quando há trecho, proibidos sem trecho |
| `classification` | text → vocabulário | não | Natureza do suporte (documento oficial, base tabular, declaração registrada etc.) |
| `personal_data_class` | text → vocabulário | sim | |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Evidência aponta para artefato capturado, não só para URL viva: página muda, artefato com hash e data de coleta é o que permite conferir depois o que foi visto.

Chaves mínimas obrigatórias do `locator` por `locator_kind`, conferidas por validação na criação e de novo na aprovação (chave a mais é permitida, chave mínima faltando reprova):

| `locator_kind` | Chaves mínimas | Chaves esperadas quando existirem |
|---|---|---|
| `pdf_page` | `page` | `section`, `table` |
| `spreadsheet_range` | `sheet`, e `range` ou `cell` | `row_key` |
| `api_record` | `endpoint`, `record_key` | `parameters` (sem segredos), `response_date` |
| `html_section` | `section_heading` ou `anchor` | `page_title` |
| `gazette_act` | `edition`, `act_identifier` | `edition_date`, `page` |
| `table_row` | `table_name`, `record_key` | `reference_period`, `dataset_version` |

Exatamente um entre `excerpt` e `excerpt_absence_reason` preenchido: trecho ausente sem motivo registrado é evidência incompleta. E a localizabilidade é conjunta: evidência só sustenta aprovação se o artefato tiver caminho de localização recuperável (seção 4.2) **e** o `locator` tiver as chaves mínimas do tipo. Trecho, sozinho, nunca substitui localização, e localização sem trecho por restrição de direitos continua válida, porque outra pessoa consegue achar o suporte no artefato.

### 5.6 Transformações, validações e conjuntos versionados

**`normalizado.transformations`** — definição versionada da transformação.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `name` | text | sim | Nome estável da transformação |
| `version` | text | sim | Versão da definição |
| `purpose` | text | sim | Objetivo |
| `code_reference` | text | sim | Referência ao código versionado (repositório e revisão) |
| `parameters_schema` | jsonb | não | Parâmetros aceitos e seus significados |
| `known_limitations` | text | não | |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | Correção de código ou método gera nova versão |

Unicidade: (`name`, `version`) único.

**`normalizado.transformation_runs`** — execução de uma transformação.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `transformation_id` | uuid → `transformations` | sim | Definição executada |
| `parameters` | jsonb | não | Parâmetros efetivamente usados, sem segredos; objeto vazio `{}` significa explicitamente "sem parâmetros" |
| `parameters_absence_reason` | text → vocabulário | não | Motivo de os parâmetros não estarem registrados, quando for o caso |
| `reference_period_from` / `reference_period_to` | date | não | Período de referência dos dados |
| `started_at` / `finished_at` | timestamptz | sim / não | |
| `status` | text → vocabulário | sim | `running`, `succeeded`, `partial_success`, `failed` |
| `environment_summary` | text | não | Ambiente e dependências relevantes |
| `responsible` | text | sim | Autor ou responsável pela execução |
| `recorded_at` | timestamptz | sim | |

**`normalizado.transformation_inputs`** e **`normalizado.transformation_outputs`** — linhagem explícita.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `transformation_run_id` | uuid → `transformation_runs` | sim | |
| `input_kind` / `output_kind` | text → vocabulário | sim | Entradas: `source_artifact`, `raw_record`, `dataset_release`, `evidence`, `assertion`. Saídas: `entity_version`, `dataset_release`, `assertion`, `raw_record` (conversão da seção 4.3) |
| `input_id` / `output_id` | uuid | sim | Identificador do item; integridade reforçada por validação, pois o alvo varia por tipo |
| `role` | text | não | Papel do item na execução |

Chave primária composta pelas três primeiras colunas. É esta linhagem, somada a `transformation_run_id` nas tabelas de versão e em `editorial.assertions` (seção 6.2), que permite responder "de quais registros brutos, com qual código e quais parâmetros, saiu esta versão publicada" e também "de quais entradas, com qual regra e qual versão, saiu este cálculo publicado". Afirmação derivada é saída declarada da execução que a gerou (`output_kind = assertion`), e cálculo sobre afirmações anteriores as lista como entradas (`input_kind = assertion`).

Restrições das execuções: exatamente um entre `parameters` preenchido (inclusive `{}`) e `parameters_absence_reason` preenchido, como na coleta; execução com parâmetros não registrados não sustenta aprovação nem publicação do que produziu. Status final (`succeeded`, `partial_success`, `failed`) exige `finished_at` preenchido. Execução `succeeded` ou `partial_success` tem ao menos uma entrada e uma saída na linhagem; execução sem entrada ou sem saída não é resultado, é registro incompleto.

**`normalizado.validation_results`** — resultado de regra de qualidade.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `rule_code` / `rule_version` | text | sim | Regra executada |
| `target_kind` / `target_id` | text → vocabulário / uuid | sim | Objeto validado; `target_kind` é vocabulário fechado: `source_artifact`, `raw_record`, `entity_version`, `dataset_release`, `assertion`, `editorial_record`, `coverage_assessment` |
| `severity` | text → vocabulário | sim | `blocking`, `warning`, `info` |
| `outcome` | text → vocabulário | sim | `passed`, `failed`, `not_applicable` |
| `message` | text | não | Explicação legível |
| `transformation_run_id` | uuid → `transformation_runs` | não | Execução que validou, quando houver |
| `recorded_at` | timestamptz | sim | |

Validação bloqueante reprovada manda o item para quarentena ou impede a publicação daquele conjunto, sem derrubar conjuntos já publicados de outras fontes.

**`normalizado.dataset_releases`** — conjunto normalizado e versionado.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `domain_code` | text → vocabulário | sim | Domínio do conjunto (território, fontes etc.) |
| `version_label` | text | sim | Rótulo da versão do conjunto |
| `reference_period_from` / `reference_period_to` | date | não | |
| `transformation_run_id` | uuid → `transformation_runs` | não | Execução que produziu o conjunto |
| `methodology_reference` | text | sim | Metodologia aplicável, versionada |
| `status` | text → vocabulário | sim | `draft`, `validated`, `released`, `superseded`, `withdrawn` |
| `released_at` / `superseded_at` | timestamptz | não | |
| `recorded_at` | timestamptz | sim | |

`released` é liberação interna do conjunto normalizado, não publicação externa: conjunto nesta camada não é lido pelo público, e não existe status `published` aqui justamente para não confundir os dois atos. O que o público vê nasce sempre de projeção na camada `publico` (seção 7) apontando para afirmação aprovada ou versão de entidade aprovada, com a cobertura e a proveniência desta seção referenciadas por chave. Expor o conjunto em si ao público, se um dia for decidido, é modelo de API e distribuição da #8, com projeção própria, nunca leitura direta desta tabela.

**`normalizado.coverage_assessments`** — cobertura medida, nunca presumida.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `dataset_release_id` | uuid → `dataset_releases` | não | Um dos dois alvos, exatamente um preenchido |
| `source_dataset_id` | uuid → `source_datasets` | não | Conjunto da fonte avaliado |
| `territorial_scope_kind` | text → vocabulário | sim | `whole_scope` (o todo do alvo avaliado) ou `territorial_unit` (recorte em uma unidade) |
| `territorial_unit_id` | uuid → `territorial_units` | não | Unidade do recorte; obrigatória quando `territorial_scope_kind = territorial_unit`, proibida quando `whole_scope` |
| `temporal_scope_kind` | text → vocabulário | sim | `whole_period` ou `specific_period` |
| `period_from` / `period_to` | date | não | Recorte temporal; obrigatórios quando `temporal_scope_kind = specific_period`, proibidos quando `whole_period` |
| `coverage_status` | text → vocabulário | sim | `complete`, `partial`, `unknown` |
| `expected_records` / `observed_records` | bigint | não | `NULL` quando o esperado não é conhecido; sem denominador conhecido não há percentual |
| `expected_total_evidence_id` | uuid → `normalizado.evidence` | não | Evidência do total esperado declarado pela fonte |
| `expected_total_reference` | text | não | Referência ao total esperado quando ele não é uma evidência capturada (documento, tabela ou declaração identificável) |
| `missing_description` | text | não | O que falta, em linguagem clara; obrigatório em `partial` |
| `method` | text | sim | Como a cobertura foi apurada |
| `assessed_at` / `assessed_by` | timestamptz / text | sim | |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Restrições:

- **Exatamente um alvo** entre `dataset_release_id` e `source_dataset_id`, imposto como em `quarantine_items`. Linha com os dois alvos ou nenhum é inválida, não ambígua. Não há alvo direto em afirmação nesta tabela de propósito: ela vive em `normalizado` e apontar para `editorial.assertions` quebraria a direção das camadas. A cobertura de uma afirmação, inclusive agregada, nasce das avaliações dos conjuntos que a alimentaram, pela regra de derivação da seção 7.
- **Recorte sem sobrecarga de `NULL`:** "o todo avaliado" é `territorial_scope_kind = whole_scope` e "todo o período" é `temporal_scope_kind = whole_period`, valores explícitos. `territorial_unit_id` e datas nulas só significam ausência dentro do escopo declarado, nunca o todo por convenção silenciosa.
- **`complete` exige base verificável:** método registrado, `expected_records` e `observed_records` preenchidos com `observed_records >= expected_records`, e a origem do total esperado registrada em `expected_total_evidence_id` ou `expected_total_reference`. Método em texto livre, sozinho, não declara completude. Percentual só é exibido quando os dois números existem.
- `partial` exige `missing_description`; `unknown` não carrega percentual nem promessa, e é o estado de quem não avaliou.
- Sem linha de cobertura, a leitura correta é cobertura desconhecida. Como o estado exibido na camada pública nasce destas avaliações está definido na seção 7: projeção pública referencia a avaliação por chave ou exibe `unknown`, nunca um estado preenchido sem avaliação que o sustente.

## 6. Camada editorial (`editorial`)

### 6.1 Vocabulários editoriais

**`editorial.epistemic_classes`** — classificação do que está sendo dito.

| Código | Significado |
|---|---|
| `documented_fact` | Fato sustentado por documento ou registro verificável |
| `attributed_statement` | Declaração atribuída a quem disse; prova que foi dito, não que é verdade |
| `allegation` | Alegação ainda não comprovada |
| `hypothesis` | Hipótese de trabalho |
| `analysis` | Análise a partir de evidências e método declarados |
| `opinion` | Opinião identificada como tal |

**`editorial.predicates`** — predicados permitidos para afirmações.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `code` | text | sim | Código estável do predicado |
| `name` / `definition` | text | sim | |
| `value_type` | text → vocabulário | sim | `text`, `numeric`, `date`, `boolean`, `entity_reference`, `json` |
| `unit_code` | text → vocabulário | não | Unidade esperada, quando houver; termo de vocabulário, nunca texto livre |
| `allowed_subject_types` | text[] | sim | Tipos de entidade que podem ser sujeito |
| `valid_from` / `valid_to` | date | não | Vigência do predicado no vocabulário |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | Revisão de redação do mesmo significado |

Predicado novo entra por vocabulário versionado, com definição, nunca como texto livre solto em cada afirmação. É o que impede o mesmo fato ser registrado com dez nomes diferentes e o que permite aplicar o mesmo critério a todos. Vale a semântica geral de vocabulário da seção 3: `code` é imutável e é a chave, revisão de redação com o mesmo significado gera nova versão com o mesmo código, e mudança de significado ou de `value_type` exige código novo, com o antigo encerrado por vigência. Não existem duas versões vigentes do mesmo predicado com significados distintos disputando a mesma chave.

### 6.2 `editorial.assertions` — afirmações atômicas

A unidade publicável de informação: sujeito, predicado, valor, validade, classificação e estado de revisão. Toda informação publicada aponta para uma afirmação aprovada ou para uma versão de entidade aprovada (seções 5.2 e 7), e a afirmação aponta para evidências e, quando derivada, para a execução de transformação que a gerou.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `subject_entity_id` | uuid → `normalizado.entities` | sim | Sobre quem ou o que se afirma |
| `predicate_code` | text → `editorial.predicates` | sim | |
| `value_text` | text | não | Valor conforme `value_type` do predicado |
| `value_numeric` | numeric | não | Sem arredondamento silencioso; precisão da fonte preservada |
| `value_date` | date | não | |
| `value_boolean` | boolean | não | |
| `value_entity_id` | uuid → `normalizado.entities` | não | Quando o valor é outra entidade |
| `value_json` | jsonb | não | Só para valor estruturado definido pelo predicado |
| `unit_code` | text → vocabulário | não | Unidade do valor, quando aplicável; termo de vocabulário |
| `absence_reason` | text → vocabulário | não | Preenchido quando o valor é ausente e o motivo importa; proibido quando há valor |
| `epistemic_class_code` | text → `epistemic_classes` | sim | Fato, declaração, alegação, hipótese, análise ou opinião |
| `origin_kind` | text → vocabulário | sim | `transcription` (valor transcrito da evidência, sem cálculo nem conversão), `derived` (cálculo, agregação, conversão ou inferência registrada) ou `editorial_statement` (declaração, alegação, hipótese, análise ou opinião formulada editorialmente) |
| `transformation_run_id` | uuid → `normalizado.transformation_runs` | não | Execução que gerou o valor; obrigatória quando `origin_kind = derived`, proibida em `transcription` |
| `methodology_reference` | text | não | Metodologia versionada; obrigatória em `derived` e em `analysis` |
| `reference_period_from` / `reference_period_to` | date | não | Período de referência do cálculo; obrigatórios em `derived`, conforme a regra 7 do VB-DOC-010 |
| `attributed_to_entity_id` | uuid → `normalizado.entities` | não | Quem disse, quando é entidade do catálogo; obrigatório em `attributed_statement` e `allegation` quando quem disse é identificável como entidade |
| `attribution_text` | text | não | Atribuição como exibida ("segundo X, em Y"); obrigatória em `attributed_statement` e `allegation` |
| `review_status` | text → vocabulário | sim | `draft`, `in_review`, `approved`, `rejected`, `withdrawn` |
| `valid_from` / `valid_to` / `valid_precision` | date / date / text | não / não / sim | Validade no mundo real |
| `caveats` | text | não | Ressalvas e limites de inferência |
| `personal_data_class` | text → vocabulário | sim | |
| `authored_by` | text | sim | Responsável pela afirmação |
| `last_verified_at` | timestamptz | não | Última verificação contra as evidências |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | Correção gera nova afirmação que substitui a anterior |

Restrições:

- No máximo uma coluna de valor preenchida, compatível com o `value_type` do predicado e com o `unit_code` esperado dele, conferido por validação. Valor e `absence_reason` nunca coexistem: valor totalmente ausente exige `absence_reason`, e ausência nunca vira zero nem texto vazio.
- `valid_to > valid_from` quando ambos existem.
- **Origem e transformação:** afirmação `derived`, incluindo todo cálculo publicado, exige `transformation_run_id` de execução com parâmetros registrados, `methodology_reference`, período de referência e a afirmação listada como saída da execução em `transformation_outputs`, com entradas declaradas em `transformation_inputs` (regra 7 do VB-DOC-010: dados de entrada, regra, versão e período). Afirmação sem transformação só existe como `transcription` de evidência ou `editorial_statement` nas classes que a admitem; conversão de unidade, arredondamento e agregação já são derivação, não transcrição. Texto livre em `caveats` nunca substitui esse vínculo.
- **Requisito de evidência, atribuição e metodologia por classe, antes da aprovação.** Como a regra cruza tabelas, ela é imposta no processo de aprovação e conferida por validação, não por restrição simples de coluna. Evidência que conta é evidência localizável nos termos das seções 4.2 e 5.5; evidência que contradiz permanece vinculada em qualquer classe.

| Classe | Para aprovar exige | Observação |
|---|---|---|
| `documented_fact` | Ao menos um vínculo `supports` com evidência localizável | Exceção só pela regra de exceção abaixo |
| `attributed_statement` | Atribuição (`attribution_text` e, quando identificável, `attributed_to_entity_id`) e ao menos um vínculo `supports` com evidência do registro da declaração | A evidência prova que foi dito, não que é verdade, e a exibição mantém a atribuição |
| `allegation` | Atribuição nos mesmos termos, ao menos um vínculo `supports` com evidência do registro da alegação e `caveats` declarando o que não está comprovado | Nunca exibida como fato; presunção de inocência e etapa processual precisa quando houver processo |
| `hypothesis` | `methodology_reference` com a base da hipótese, `caveats` com os limites e ao menos um vínculo de evidência (`supports` ou `contextualizes`) | Publicável só rotulada como hipótese, nunca como conclusão |
| `analysis` | `methodology_reference` obrigatória e ao menos um vínculo de evidência (`supports` ou `contextualizes`), conforme VB-DOC-011 | Se a análise contém cálculo, o cálculo é afirmação `derived` própria, com transformação registrada |
| `opinion` | Autor identificado em `authored_by` e exibição rotulada como opinião | Único caso sem evidência de suporte exigida; afirmação factual dentro da opinião é afirmação separada, com a classe e a evidência dela |

- **Exceção editorial documentada:** dispensa apenas o vínculo de evidência de suporte, nunca atribuição, metodologia, rótulo de classe nem `caveats` exigidos. Só vale com decisão `exception_documented` em `review_decisions` com justificativa, e a projeção pública carrega a marca e a justificativa visíveis (seção 7), para o leitor distinguir exceção fundamentada de fonte faltando. Sem marca visível, projeção sem fonte é inválida.
- **Estimativa não é publicada neste desenho:** estimativa é categoria própria na VB-DOC-004, com natureza, método, intervalo e incerteza, e este desenho ainda não modela esses campos. Não há classe epistemológica de estimativa no vocabulário acima, e valor estimado não entra disfarçado de fato, análise ou hipótese. A modelagem é follow-up nomeado (seção 13), e até lá nenhuma estimativa é aprovada nem publicada.
- Afirmação sobre processo ou investigação carrega a etapa processual precisa no predicado e no valor, com órgão e fonte na evidência. Não existe coluna de culpa, e investigação nunca é convertida em condenação por regra automática.

**`editorial.assertion_evidence`** — vínculo afirmação–evidência.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `assertion_id` | uuid → `assertions` | sim | |
| `evidence_id` | uuid → `normalizado.evidence` | sim | |
| `role_code` | text → vocabulário | sim | `supports`, `contradicts`, `contextualizes` |
| `reviewer_note` | text | não | Observação do revisor |
| `recorded_at` / `superseded_at` | timestamptz | sim / não | |

Chave primária composta por (`assertion_id`, `evidence_id`, `role_code`) na versão corrente. Evidência que contradiz permanece vinculada e visível; conflito entre fontes não se resolve apagando o lado incômodo.

### 6.3 Conteúdo editorial, revisão e correção

**`editorial.editorial_records`** — conteúdo que organiza afirmações, contexto e metodologia.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `title` | text | sim | |
| `body` | text | sim | Texto editorial |
| `record_kind` | text → vocabulário | sim | Matéria, checagem, perfil, metodologia etc. |
| `methodology_reference` | text | não | Método usado; obrigatório quando o conteúdo contém análise ou cálculo |
| `personal_data_class` | text → vocabulário | sim | Classificação LGPD do conteúdo; `sensitive` nunca é publicado |
| `authored_by` / `edited_by` | text | sim / não | |
| `review_status` | text → vocabulário | sim | Mesmo vocabulário das afirmações |
| `recorded_at` / `superseded_at` / `published_at` | timestamptz | sim / não / não | |

**`editorial.editorial_record_assertions`** — afirmações citadas por um conteúdo (`editorial_record_id`, `assertion_id`, `position`, `recorded_at`).

**`editorial.review_decisions`** — decisões de revisão.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `target_kind` / `target_id` | text → vocabulário / uuid | sim | Alvo da decisão; `target_kind` é vocabulário fechado: `assertion`, `editorial_record`, `dataset_release`, `territorial_unit_version`, `organization_version`, `person_version`, `territorial_relation`, `organization_relation`, `external_identifier`, `coverage_assessment`. É assim que a aprovação de versão de entidade (seção 5.2) fica registrada, com alvo definido, não por convenção |
| `reviewer` | text | sim | |
| `outcome` | text → vocabulário | sim | `approved`, `approved_with_caveats`, `rejected`, `exception_documented` |
| `rationale` | text | sim | Justificativa, inclusive de exceção à regra de evidência |
| `declared_conflict` | text | não | Conflito de interesse declarado |
| `recorded_at` | timestamptz | sim | |

**`editorial.correction_records`** — correção, atualização, contestação ou retirada.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `target_kind` / `target_id` | text → vocabulário / uuid | sim | Item e versão afetados; `target_kind` é vocabulário fechado: `published_assertion`, `published_editorial_record`, `public_territorial_unit`, `assertion`, `editorial_record`, `dataset_release`. Contestação e direito de resposta apontam sempre para a projeção pública afetada (`published_*` / `public_territorial_unit`), ou seja, para a versão exata que o leitor viu |
| `correction_kind` | text → vocabulário | sim | `correction`, `update`, `contestation`, `right_of_reply`, `withdrawal` |
| `description` | text | sim | O que estava errado ou o que foi contestado, em linguagem clara |
| `previous_summary` / `current_summary` | text | não | Antes e depois, quando possível |
| `evidence_id` | uuid → `normalizado.evidence` | não | Evidência da alteração ou da resposta |
| `impact_description` | text | não | Impacto em gráficos, conjuntos e conteúdos derivados |
| `responsible` | text | sim | |
| `recorded_at` / `published_at` | timestamptz | sim / não | Correção material é publicada, não silenciosa |

Contestação e direito de resposta usam a mesma estrutura com `correction_kind` próprio: a resposta de quem foi citado fica ligada à versão publicada, visível junto dela, sem reescrever o original. O fluxo detalhado de contestação da VB-DOC-006 (protocolo do pedido, estado, decisão, visibilidade e prazo) é especificação própria e follow-up nomeado (seção 13); o que este desenho já fixa é a ligação com a versão publicada exata, sem a qual o fluxo não teria onde se apoiar.

## 7. Camada pública (`publico`)

Projeção gravada e versionada do que está no ar. Só entra o que foi aprovado, com classificação de dado pessoal compatível com publicação. **Toda projeção pública carrega, ou referencia por chave, os quatro elementos da garantia:** a afirmação aprovada ou a versão de entidade aprovada de onde saiu; a fonte e a evidência, via `published_sources`, ou a marca visível de exceção; a cobertura aplicável, via avaliação referenciada ou `unknown` declarado; e a correção aplicável, quando houver. Projeção sem um desses elementos, fora os casos de exceção e opinião definidos na seção 6.2, é inválida e não entra no ar. Território, que é o conteúdo público principal da Etapa 1, segue exatamente a mesma regra, sem atalho.

**`publico.published_assertions`**

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | Identidade da publicação |
| `assertion_id` | uuid → `editorial.assertions` | sim | Versão exata publicada |
| `subject_entity_id` | uuid → `normalizado.entities` | sim | Desnormalizado para leitura, sempre igual ao da afirmação |
| `predicate_code` / `epistemic_class_code` | text | sim | Copiados da afirmação na publicação; a classe é exibida ao leitor, não é metadado interno |
| `display_value` | text | não | Valor como exibido; `NULL` com `absence_reason` quando ausente |
| `absence_reason` | text → vocabulário | não | |
| `attribution_text` | text | não | Atribuição exibida; obrigatória quando a classe é `attributed_statement` ou `allegation` |
| `caveats` | text | não | Ressalvas exibidas; obrigatórias quando a classe é `allegation` ou `hypothesis` |
| `origin_kind` | text → vocabulário | sim | Copiado da afirmação: `transcription`, `derived` ou `editorial_statement` |
| `transformation_run_id` | uuid → `normalizado.transformation_runs` | não | Execução que gerou o valor; obrigatória quando `origin_kind = derived` |
| `methodology_reference` | text | não | Metodologia exibível; obrigatória em `derived` e `analysis` |
| `reference_period_from` / `reference_period_to` | date | não | Período de referência; obrigatórios em `derived` |
| `valid_from` / `valid_to` / `valid_precision` | date / date / text | não / não / sim | |
| `coverage_status` | text → vocabulário | sim | `complete`, `partial` ou `unknown`, derivado das avaliações vinculadas pela regra abaixo, nunca preenchido livremente |
| `evidence_exception` | boolean | sim | `true` só quando a exceção editorial da seção 6.2 foi usada |
| `exception_justification` | text | não | Justificativa pública da exceção; obrigatória quando `evidence_exception = true`, proibida quando `false` |
| `exception_review_decision_id` | uuid → `editorial.review_decisions` | não | Decisão `exception_documented`; obrigatória quando `evidence_exception = true` |
| `personal_data_class` | text → vocabulário | sim | `none` ou `personal`; `sensitive` é proibido na camada pública |
| `published_at` | timestamptz | sim | |
| `superseded_at` / `withdrawn_at` | timestamptz | não | Substituída ou retirada, com correção ligada |
| `correction_record_id` | uuid → `editorial.correction_records` | não | Quando a substituição decorre de correção |
| `recorded_at` | timestamptz | sim | |

**`publico.published_sources`** — proveniência resumida e visível de cada projeção pública, afirmação, unidade territorial ou conteúdo editorial. Quem só enxerga a camada pública precisa conseguir identificar fonte, versão, data e transformação a partir daqui, sem acesso às camadas internas.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `published_assertion_id` | uuid → `published_assertions` | não | Um dos três alvos, exatamente um preenchido |
| `public_territorial_unit_id` | uuid → `public_territorial_units` | não | |
| `published_editorial_record_id` | uuid → `published_editorial_records` | não | |
| `evidence_id` | uuid → `normalizado.evidence` | sim | |
| `role_code` | text → vocabulário | sim | Apoia, contradiz ou contextualiza |
| `source_id` / `source_version_id` | uuid → `normalizado.sources` / `source_versions` | sim | Fonte e versão da ficha vigente na captura |
| `source_name` | text | sim | Nome da fonte como exibido |
| `source_dataset_id` / `source_dataset_version_id` | uuid | não | Conjunto e versão da ficha dele, quando a evidência veio de conjunto |
| `dataset_release_id` / `dataset_version_label` | uuid / text | não | Conjunto normalizado e rótulo da versão, quando aplicável |
| `source_artifact_id` | uuid → `bruto.source_artifacts` | sim | Artefato capturado de onde a evidência saiu |
| `artifact_origin_identifier` | text | não | Versão, ETag ou edição declarada pela origem |
| `content_hash` / `hash_algorithm` | text | sim | Hash do artefato, para conferir integridade do que foi capturado |
| `origin_url` | text | não | Link de origem, quando houver |
| `locator_kind` / `locator_summary` | text | sim | Tipo e resumo público da localização da evidência (página, aba e intervalo, endpoint e chave, edição e ato), sem dado pessoal incompatível |
| `source_published_at` | timestamptz | não | Data declarada de publicação pela fonte |
| `retrieved_at` | timestamptz | sim | Data de coleta exibida |
| `transformation_run_id` | uuid → `normalizado.transformation_runs` | não | Execução que produziu o valor ou a versão; obrigatória quando a projeção é derivada de transformação |
| `transformation_name` / `transformation_version` | text | não | Nome e versão da transformação, exibíveis; obrigatórios junto do `transformation_run_id` |
| `transformation_parameters` | jsonb | não | Parâmetros efetivamente usados, cópia pública sem segredos; `{}` quando não houve parâmetros, `NULL` só quando não houve transformação |
| `license_summary` | text | não | Licença ou regime de reuso registrado |

Restrições: exatamente um alvo entre os três `published_*` / `public_territorial_unit_id`. Projeção cuja classe ou origem exige evidência tem ao menos uma linha aqui com papel de apoio, salvo exceção marcada na própria projeção; opinião identificada pelo autor é o único caso que pode não ter linha de apoio, e mesmo assim evidência vinculada à afirmação, se existir, aparece aqui. `published_sources` vazia sem marca de exceção e sem ser opinião é projeção inválida, nunca ambiguidade aceita.

**`publico.published_editorial_records`** — versão publicada de conteúdo editorial.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | |
| `editorial_record_id` | uuid → `editorial.editorial_records` | sim | Versão exata publicada, aprovada em revisão |
| `title` / `body` | text | sim | Como exibidos |
| `methodology_reference` | text | não | Método exibível; obrigatório quando o conteúdo contém análise ou cálculo |
| `coverage_status` | text → vocabulário | sim | Derivado das avaliações vinculadas, pela mesma regra das afirmações |
| `evidence_exception` / `exception_justification` / `exception_review_decision_id` | boolean / text / uuid | sim / não / não | Mesma marca de exceção das afirmações |
| `personal_data_class` | text → vocabulário | sim | `none` ou `personal`; `sensitive` proibido |
| `published_at` / `superseded_at` / `withdrawn_at` | timestamptz | sim / não / não | |
| `correction_record_id` | uuid → `editorial.correction_records` | não | |
| `recorded_at` | timestamptz | sim | |

**`publico.published_editorial_record_assertions`** — afirmações públicas citadas pelo conteúdo (`published_editorial_record_id`, `published_assertion_id`, `position`, `recorded_at`), chave composta pelos dois primeiros. É por aqui que o leitor chega das afirmações do texto às fontes, evidências, transformações e cobertura de cada uma. Conteúdo publicado tem ao menos uma afirmação pública vinculada ou marca de exceção visível; conteúdo só de metodologia ou institucional declara isso no `record_kind` e mantém a metodologia referenciada. Fontes próprias do conteúdo, quando houver, entram também em `published_sources` com alvo neste registro.

**`publico.public_territorial_units`** — leitura pública de entes federativos, projeção da versão corrente aprovada da seção 5.2.

| Coluna | Tipo conceitual | Obrigatória | Observação |
|---|---|---|---|
| `id` | uuid | sim | Identidade da projeção |
| `territorial_unit_id` | uuid → `normalizado.territorial_units` | sim | |
| `territorial_unit_version_id` | uuid → `normalizado.territorial_unit_versions` | sim | Versão exata projetada, corrente e aprovada |
| `type_code` / `official_name` / `short_name` | text | sim / sim / não | Como exibidos |
| `parent_unit_id` | uuid → `normalizado.territorial_units` | não | Unidade pai exibida; nula só para unidade raiz |
| `territorial_relation_id` | uuid → `normalizado.territorial_relations` | não | Relação aprovada que sustenta o pai exibido; obrigatória quando há `parent_unit_id` |
| `ibge_code` | text | não | Cópia de exibição do código IBGE corrente aprovado |
| `ibge_identifier_id` | uuid → `normalizado.external_identifiers` | não | Identificador externo de onde o `ibge_code` foi copiado; obrigatório quando há `ibge_code` |
| `evidence_id` | uuid → `normalizado.evidence` | não | Evidência principal da versão; obrigatória salvo exceção marcada |
| `transformation_run_id` | uuid → `normalizado.transformation_runs` | não | Execução que gerou a versão; obrigatória quando a versão veio de ingestão |
| `coverage_status` | text → vocabulário | sim | Derivado das avaliações vinculadas, pela regra abaixo |
| `evidence_exception` / `exception_justification` / `exception_review_decision_id` | boolean / text / uuid | sim / não / não | Mesma marca de exceção das afirmações |
| `valid_from` / `valid_to` / `valid_precision` | date / date / text | não / não / sim | |
| `personal_data_class` | text → vocabulário | sim | Em regra `none`; `sensitive` proibido |
| `published_at` / `superseded_at` / `withdrawn_at` | timestamptz | sim / não / não | |
| `correction_record_id` | uuid → `editorial.correction_records` | não | Quando a substituição decorre de correção |
| `recorded_at` | timestamptz | sim | |

O `ibge_code` aqui é cópia de exibição do identificador externo corrente aprovado; a fonte da verdade continua em `external_identifiers`, referenciada por `ibge_identifier_id`. As fontes da unidade, com versão, hash, localização e transformação, ficam em `published_sources` com alvo nesta projeção, como em qualquer outra.

**Cobertura na camada pública, regra de derivação.** Cada projeção vincula as avaliações de cobertura consideradas em tabela de vínculo própria (`publico.published_assertion_coverage`, `publico.published_territorial_unit_coverage` e `publico.published_editorial_record_coverage`, cada uma com a chave da projeção e `coverage_assessment_id` → `normalizado.coverage_assessments`). Avaliação aplicável é a do `dataset_release` ou `source_dataset` que alimentou a afirmação ou a versão (entradas da transformação, conjunto do artefato da evidência), com escopo territorial e temporal compatível com o sujeito e a validade, ou `whole_scope` e `whole_period`; a seleção fica registrada na decisão de revisão. O `coverage_status` exibido é derivado na publicação, nunca digitado: sem avaliação vinculada, `unknown`; com avaliações vinculadas, vale a mais restritiva entre elas, `unknown` se alguma for `unknown`, senão `partial` se alguma for `partial`, senão `complete`. `complete` e `partial` sem avaliação vinculada são proibidos. Avaliação revista depois não muda projeção já publicada em silêncio: mudança material de cobertura gera nova projeção substituindo a anterior, com correção ligada quando for o caso.

Regras da camada pública:

- Publicar é inserir projeção nova; corrigir é substituir projeção e ligar a correção; retirar é marcar `withdrawn_at` com motivo registrado. Nada some sem rastro.
- Projeção sem linha de apoio em `published_sources` só existe com `evidence_exception = true` e justificativa visível, ou sendo opinião identificada pelo autor. Fora isso, é erro de publicação e a validação barra.
- A camada pública nunca expõe payload bruto, trecho de evidência com dado pessoal incompatível, nem coluna interna de revisão. Dado classificado `sensitive` nunca entra em projeção pública, em nenhuma tabela desta camada.
- Frescor exibido nasce de `retrieved_at` e da data declarada pela fonte, nunca de promessa genérica de atualização.
- Se uma fonte complementar falha, a projeção já publicada permanece, com o frescor antigo visível. Falha nova não apaga publicação válida anterior.

## 8. Restrições e índices conceituais

Resumo do que o desenho físico futuro deve implementar, sem que isto seja a migração:

- **Chaves primárias** em UUID em todas as tabelas; chaves compostas nas tabelas de vínculo.
- **Chaves estrangeiras** em toda referência, com comportamento restritivo para proveniência. Referências de tipo variável (`transformation_inputs`, `transformation_outputs`, `validation_results`, `review_decisions`, `correction_records`) guardam tipo e identificador com vocabulário fechado de tipos, enumerado nas seções de cada tabela, e são conferidas por validação, limitação assumida e registrada. Tipo fora do vocabulário é inválido, não extensão livre.
- **Unicidade parcial da versão corrente:** onde houver `superseded_at`, índice único parcial sobre a chave natural da versão corrente (por exemplo, identificador externo corrente por emissor, tipo e valor).
- **Não sobreposição de vigência:** para versões da mesma entidade, intervalos de validade correntes não devem se sobrepor. No PostgreSQL isso é expressável com restrição de exclusão sobre intervalo de datas; a adoção depende de confirmar a regra de precisão de datas no primeiro recorte real.
- **Checagens de intervalo e ordem:** `valid_to > valid_from`, `finished_at >= started_at`, `superseded_at > recorded_at`, contagens não negativas.
- **Checagem de valor único:** afirmação tem no máximo uma coluna de valor preenchida, compatível com `value_type` e `unit_code` do predicado; valor ausente exige `absence_reason` e valor presente proíbe `absence_reason`.
- **Checagens de exatamente um:** alvo de `quarantine_items`, de `coverage_assessments` e de `published_sources`; parâmetros registrados ou motivo de ausência em `ingestion_runs` e `transformation_runs`; trecho ou motivo de ausência de trecho em `evidence`.
- **Checagens de localizabilidade e formato:** artefato com caminho de localização ou motivo de indisponibilidade registrado; chaves mínimas do `locator` por `locator_kind`; `content_hash` e `excerpt_hash` com formato do algoritmo declarado.
- **Checagens de aprovação e publicação, cruzando tabelas e impostas por validação:** requisito de evidência, atribuição e metodologia por classe epistemológica; afirmação `derived` com transformação, parâmetros, metodologia, período e saída declarada; versão de entidade aprovada com evidência ou exceção; projeção pública com fonte de apoio ou marca de exceção visível; `coverage_status` derivado das avaliações vinculadas; `complete` só com base verificável; execução em status final com `finished_at`, e execução bem-sucedida com ao menos uma entrada e uma saída; subtipo de entidade exclusivo e coerente com `entity_type`; `sensitive` fora da camada pública.
- **Índices de leitura:** chaves estrangeiras indexadas; (`subject_entity_id`, `predicate_code`) em afirmações; (`source_id`, `retrieved_at`) em artefatos; `content_hash` e `payload_hash`; versão corrente por entidade (`territorial_unit_id` onde `superseded_at IS NULL`, e equivalentes); (`published_at`) e sujeito na camada pública.
- **Busca textual não é decidida aqui:** índice de texto completo ou motor de busca externo é decisão da #8. Este desenho não cria índice de busca por antecipação.
- **Geometria não é decidida aqui:** malhas territoriais do IBGE podem pedir tipo geométrico e extensão espacial; isso entra com o piloto territorial e decisão própria, sem bloquear o cadastro de entes.

## 9. Como a proveniência se reconstrói

Para qualquer informação no ar, o caminho de volta é:

- **Afirmação:** `publico.published_assertions` → `editorial.assertions` (classificação, atribuição, validade, revisão) → `editorial.assertion_evidence` → `normalizado.evidence` (localização exata) → `bruto.source_artifacts` (URL ou identificador de origem, data de coleta, hash, licença) → `normalizado.sources`, `source_versions` e `source_publishers` (quem publica, em que condições e com qual ficha vigente na captura). A versão resumida desse caminho, com versão do artefato e do conjunto, hash, localização e transformação, está em `publico.published_sources`, para quem só enxerga a camada pública.
- **Afirmação derivada e cálculo:** além do caminho acima, `editorial.assertions.transformation_run_id` → `normalizado.transformation_runs` e `transformations` (regra, versão, código, parâmetros registrados, período de referência, responsável) → `transformation_inputs` (artefatos, registros brutos, conjuntos, evidências e afirmações de entrada) e a própria afirmação declarada em `transformation_outputs`. Afirmação sem esse elo só é transcrição de evidência ou declaração editorial nas classes que a admitem, nunca cálculo disfarçado.
- **Unidade territorial:** `publico.public_territorial_units` → `normalizado.territorial_unit_versions` aprovada, com a decisão em `editorial.review_decisions` → evidência principal e `published_sources` da projeção → artefato e fonte; o código exibido volta por `ibge_identifier_id` a `external_identifiers`, e o pai exibido volta por `territorial_relation_id` à relação aprovada.
- **Conteúdo editorial:** `publico.published_editorial_records` → `editorial.editorial_records` aprovado → `published_editorial_record_assertions` → cada afirmação pública citada, com o caminho dela, e fontes próprias em `published_sources`.
- **Cobertura e correção, em toda projeção:** vínculo de cobertura da projeção → `normalizado.coverage_assessments` → conjunto ou conjunto da fonte avaliado, com método e base do total esperado; e `correction_record_id` → `editorial.correction_records`, com contestação e direito de resposta apontando para a projeção exata.

Em paralelo, o caminho do dado: versão normalizada → `transformation_runs` (código, versão, parâmetros, responsável) → `transformation_inputs` → registros brutos e artefatos de entrada → `ingestion_runs` (coletor, versão, parâmetros, resultado).

Se qualquer elo faltar, a informação não está pronta para publicar. As únicas ausências admitidas no ar são a exceção editorial com marca e justificativa visíveis na projeção e a opinião identificada pelo autor, nos termos da seção 6.2; ausência sem marca é defeito, não exceção.

## 10. Privacidade e LGPD no desenho

- Classificação de dado pessoal (`none`, `personal`, `sensitive`) acompanha artefato, registro bruto, evidência, pessoa, afirmação, conteúdo editorial e toda projeção pública. Na dúvida, classifica-se para cima até a revisão decidir.
- Regra de publicação por classe: `none` publica pelo fluxo normal; `personal` só publica com finalidade e base registradas (`publication_basis` na versão de pessoa e revisão registrada na afirmação ou conteúdo) e minimização conferida; `sensitive` nunca entra na camada pública, em nenhuma projeção, e trecho de evidência com dado sensível não é reproduzido ao público.
- Dado pessoal publicado na fonte não entra automaticamente: finalidade, minimização e revisão registrada são pré-requisitos, conforme o inventário da #6.
- A camada pública é o único destino de leitura externa; camadas internas não são expostas por API nem por acesso direto.
- Retenção, preservação de documentos e fluxo de remoção por privacidade ou ordem legal não são decididos neste documento; são decisões da #8 e de política própria. O desenho apenas garante que remoção, quando ocorrer, não precise apagar a trilha de auditoria mínima permitida.
- Segredos (chaves de API, credenciais) nunca são colunas deste esquema nem parâmetros registrados de coleta ou transformação.

## 11. O que este desenho não decide

- Hospedagem e provedor do PostgreSQL, residência de dados e custo.
- Autenticação e autorização de usuários e da equipe, além da separação de acesso por camada como requisito.
- Motor de busca e indexação textual.
- Preservação documental: onde os artefatos ficam guardados, por quanto tempo e com qual política.
- Modelo de API pública.
- Ferramenta de migração, ORM e estratégia de evolução do esquema.
- Enumerações finais de estados processuais e regras jurídicas completas.
- Modelagem de estimativa (natureza, método, intervalo e incerteza) e fluxo detalhado de contestação e direito de resposta, follow-ups nomeados na seção 13; até lá, estimativa não é publicada.
- Modelagem detalhada de orçamento, despesas, contratos, licitações e processos.
- Identidade de usuários, feed e comentários da futura rede social.
- Particionamento, réplicas e desempenho em escala, sem volume real que justifique.

Esses itens estão na issue #8 ou em especificações próprias. Nada aqui deve ser lido como decisão tomada por inferência.

## 12. Validação do desenho no primeiro recorte

O desenho se prova com a primeira ingestão recomendada no inventário da #6, a API de Localidades do IBGE:

1. Cadastrar fonte e publicador no catálogo, com licença e limitações como apuradas.
2. Coletar UFs e municípios guardando artefato com hash e registros brutos intactos.
3. Transformar para unidades territoriais com código IBGE em `external_identifiers`, hierarquia em `territorial_relations` e cobertura avaliada contra o total esperado declarado pela fonte, com a evidência ou referência desse total registrada.
4. Aprovar as versões com decisão de revisão e evidência localizável, e publicar a projeção pública dos entes com fonte, versão, hash, localização, data de coleta, transformação e cobertura visíveis em `published_sources` e no vínculo de cobertura.
5. Repetir a coleta e confirmar que recaptura idêntica é detectada pelo hash, que mudança de nome gera nova versão sem apagar a anterior e que falha simulada de fonte complementar não derruba o que já está publicado.
6. Testar os gates pelo lado negativo, tentando e confirmando a recusa: projeção territorial sem evidência nem marca de exceção; afirmação derivada sem transformação ou com parâmetros não registrados; declaração atribuída e alegação sem atribuição ou sem evidência do registro; análise sem metodologia; cobertura `complete` sem contagens ou sem origem do total esperado, e `coverage_status` público sem avaliação vinculada; artefato sem caminho de localização sustentando fato documentado; evidência com `locator` sem as chaves mínimas do tipo; dado `sensitive` em projeção pública.

Critérios de aceite ligados à issue #7: camadas separadas, entes federativos com identificador externo próprio, fontes e evidências com hash e localização recuperável, execuções de ingestão e transformações versionadas com parâmetros registrados ou ausência motivada, toda projeção pública apontando para afirmação ou versão de entidade aprovada com fonte, versão, data, transformação, cobertura e correção referenciáveis, requisito de evidência por classe epistemológica com exceção visível, temporalidade completa, ausência como `NULL` com motivo e cobertura parcial marcada como parcial, nunca completa sem base verificável.

## 13. Follow-ups nomeados

Itens registrados para não se perderem, sem bloquear este desenho e sem decidir o que é da #8:

- **FU-7.1 Modelagem de estimativa:** classe, natureza, método, intervalo possível, incerteza e justificativa, conforme VB-DOC-004 e VB-DOC-010. Até a modelagem ser aprovada, nenhuma estimativa é publicada (seção 6.2).
- **FU-7.2 Fluxo detalhado de contestação e direito de resposta:** protocolo, estados do pedido, decisão, visibilidade e prazos da VB-DOC-006, sobre a ligação com a versão publicada já fixada na seção 6.3.
- **FU-7.3 Refinamentos do desenho físico na migração futura:** transformar as checagens conceituais da seção 8 em restrições, índices e validações concretas, confirmando no primeiro recorte real as regras que dependem de volume e formato, como não sobreposição de vigência por precisão de data.
- **FU-7.4 Vínculos políticos e cargos:** desenho detalhado de `person_affiliations`, `public_offices`, `legislative_terms`, `office_holdings` e `appointment_events` acompanhando a ingestão que os alimentar, conforme a seção 5.3.

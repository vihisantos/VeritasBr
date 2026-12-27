# Modelo conceitual de dados — VERITAS BRASIL

**Identificador:** VB-DOC-009  
**Status:** Proposta conceitual v1; não representa esquema físico aprovado.  
**Escopo:** entidades públicas, território, vínculos políticos, fontes, evidências e proveniência.

## 1. Objetivo e princípios

O modelo deve permitir responder não apenas "qual é o dado?", mas também:

- A que pessoa, órgão, território, mandato ou período ele se refere?
- Qual documento, base ou registro sustenta a informação?
- Quando o fato teria validade no mundo real?
- Quando o VERITAS recebeu, verificou, alterou ou publicou o registro?
- Qual transformação foi aplicada?
- O que mudou e por quê?

Princípios obrigatórios:

1. **Identidade estável:** cada entidade interna possui identificador próprio, sem depender de nome, partido, cargo ou URL externa.
2. **Identificadores externos preservados:** códigos oficiais são armazenados com o sistema de origem e não substituem o ID interno.
3. **Temporalidade explícita:** validade no mundo real não se confunde com o período em que a plataforma conheceu o registro.
4. **Proveniência:** dados publicados devem ser rastreáveis até fontes e evidências.
5. **Sem inferência indevida:** vínculo, investigação, acusação, denúncia, decisão e condenação são estados distintos.
6. **Histórico preservado:** correções não apagam silenciosamente versões anteriormente publicadas.
7. **Separação de camadas:** dado recebido, dado normalizado, interpretação editorial e apresentação pública não são a mesma coisa.
8. **Privacidade por padrão:** o catálogo público não deve transformar dados pessoais sem interesse público em conteúdo pesquisável.

## 2. Visão dos domínios

| Domínio | Responsabilidade |
|---|---|
| Território | País, unidades federativas, municípios e divisões administrativas |
| Organização pública | Poderes, órgãos, entidades, casas legislativas e unidades administrativas |
| Pessoas | Pessoas com atuação pública documentada |
| Organizações políticas | Partidos, federações, coligações e outras organizações, respeitando suas naturezas jurídicas |
| Vínculos políticos | Filiação, candidatura, exercício de cargo, nomeação e afastamentos |
| Cargos e mandatos | Cargo institucional, mandato eletivo, legislatura e período de exercício |
| Fontes | Órgãos publicadores, sistemas, bases, documentos e páginas de referência |
| Evidências | Arquivos, páginas, extratos, conjuntos de dados e trechos específicos que sustentam afirmações |
| Proveniência | Coletas, versões, transformações, validações e relações entre dados e evidências |
| Conteúdo editorial | Afirmações publicáveis, matérias, checagens, revisões e correções |

## 3. Entidades e relações principais

### 3.1 Território

- **TerritorialUnit:** unidade territorial identificável (país, estado, Distrito Federal, município e outras divisões suportadas).
- **TerritorialUnitType:** classificação da unidade.
- **TerritorialRelation:** relação hierárquica ou administrativa entre unidades, com vigência temporal quando aplicável.
- **ExternalIdentifier:** código da unidade em sistemas como IBGE, acompanhado do emissor e do período de validade, quando conhecido.

Uma mudança de nome, código ou status administrativo não deve criar automaticamente uma nova unidade nem sobrescrever a história. Fusões, desmembramentos e alterações de limites precisam de relações históricas próprias.

### 3.2 Organizações e órgãos públicos

- **Organization:** organização ou entidade institucional.
- **OrganizationType:** classificação (órgão, autarquia, empresa estatal, casa legislativa, tribunal, secretaria, partido etc.).
- **OrganizationUnit:** unidade subordinada ou componente de uma organização, se necessário.
- **OrganizationRelation:** vínculo como subordinação, vinculação, sucessão ou pertencimento, com datas e fonte.

A classificação deve distinguir natureza jurídica, esfera federativa, poder e função administrativa. Não presumir que duas organizações com nomes semelhantes sejam a mesma entidade.

### 3.3 Pessoas e organizações políticas

- **Person:** pessoa física com atuação pública relevante para o escopo do projeto.
- **PoliticalOrganization:** partido ou outra organização política.
- **PersonAffiliation:** vínculo de uma pessoa com uma organização política, com início, fim, situação e evidência.
- **Candidacy:** candidatura em uma eleição específica, com cargo disputado, circunscrição, partido/federação conforme a regra eleitoral aplicável e resultado.
- **PersonExternalIdentifier:** identificadores públicos, sempre vinculados ao sistema emissor.

Nomes não são chaves. Homônimos devem permanecer como pessoas distintas até haver evidência suficiente para resolver a identidade. Dados sensíveis ou identificadores pessoais não devem ser coletados apenas por conveniência.

### 3.4 Cargos, mandatos e exercício

- **PublicOffice:** cargo ou função institucional, associado à organização e, quando pertinente, ao território.
- **LegislativeTerm:** período institucional de uma legislatura ou mandato coletivo.
- **OfficeHolding:** registro de que uma pessoa exerceu ou ocupa determinado cargo/função.
- **AppointmentEvent:** nomeação, eleição, posse, afastamento, renúncia, cassação, substituição ou encerramento, conforme aplicável.

Não tratar candidatura como posse, eleição como início automático do exercício, nem mandato previsto como prova de exercício efetivo. Substituições, interinidades e afastamentos precisam ser representados sem apagar o titular anterior.

### 3.5 Fontes, documentos e evidências

- **SourcePublisher:** órgão, instituição ou entidade responsável pela publicação.
- **Source:** origem identificável de informação (portal, API, base, publicação oficial ou arquivo).
- **SourceArtifact:** versão específica de um documento, página, arquivo ou conjunto de dados obtido de uma fonte.
- **Evidence:** unidade verificável usada para sustentar uma afirmação (documento, página, tabela, registro, trecho ou intervalo).
- **ExternalIdentifier:** identificador do artefato no sistema de origem.

Guardar, quando permitido: URL original, título, emissor, data de publicação, data de acesso, formato, licença/termos de uso, hash criptográfico, versão e metadados de captura. Um hash comprova integridade do arquivo armazenado, não a veracidade do seu conteúdo.

### 3.6 Afirmações e registros publicados

- **Assertion:** afirmação atômica sobre uma entidade ou evento, com predicado, valor, período de validade, estado de revisão e classificação epistemológica.
- **AssertionEvidence:** relação entre afirmação e evidência, incluindo o papel da evidência (apoia, contradiz, contextualiza).
- **EditorialRecord:** conteúdo editorial que organiza afirmações, contexto, metodologia e conclusão.
- **CorrectionRecord:** registro de correção, atualização, contestação ou retirada, ligado à versão afetada.

Classificações epistemológicas mínimas: fato documentado, declaração atribuída, alegação, hipótese, análise e opinião. A classificação deve ser visível e não pode ser inferida apenas pelo texto livre.

### 3.7 Ingestão e transformações

- **IngestionRun:** execução de coleta, com fonte, período, resultado, logs e versão do coletor.
- **RawRecord:** registro recebido, preservado sem normalização destrutiva.
- **Transformation:** transformação identificada e versionada, com código/versão, parâmetros e responsável.
- **ValidationResult:** resultado de regras de qualidade, com severidade e explicação.
- **DatasetRelease:** conjunto de dados normalizado e versionado disponibilizado internamente ou ao público.

A reexecução de uma coleta não deve sobrescrever silenciosamente o material bruto anterior.

## 4. Relações em alto nível

```mermaid
erDiagram
  TERRITORIAL_UNIT ||--o{ TERRITORIAL_RELATION : participates
  ORGANIZATION ||--o{ ORGANIZATION_RELATION : participates
  TERRITORIAL_UNIT ||--o{ ORGANIZATION : hosts_or_scopes
  PERSON ||--o{ PERSON_AFFILIATION : has
  POLITICAL_ORGANIZATION ||--o{ PERSON_AFFILIATION : includes
  PERSON ||--o{ CANDIDACY : presents
  PUBLIC_OFFICE ||--o{ OFFICE_HOLDING : describes
  PERSON ||--o{ OFFICE_HOLDING : exercises
  ORGANIZATION ||--o{ PUBLIC_OFFICE : provides
  SOURCE_PUBLISHER ||--o{ SOURCE : publishes
  SOURCE ||--o{ SOURCE_ARTIFACT : has_versions
  SOURCE_ARTIFACT ||--o{ EVIDENCE : contains
  ASSERTION ||--o{ ASSERTION_EVIDENCE : supported_by
  EVIDENCE ||--o{ ASSERTION_EVIDENCE : supports
  INGESTION_RUN ||--o{ RAW_RECORD : receives
  RAW_RECORD ||--o{ TRANSFORMATION : processed_by
  TRANSFORMATION ||--o{ VALIDATION_RESULT : produces
```

O diagrama é conceitual: cardinalidades e tabelas físicas serão refinadas durante o desenho lógico e os ADRs.

## 5. Temporalidade e histórico

Entidades e vínculos temporais devem considerar, quando aplicável:

- `valid_from` / `valid_to`: período em que a informação é válida no mundo real.
- `recorded_at`: momento em que o VERITAS registrou a informação.
- `superseded_at`: momento em que uma versão deixou de ser a versão corrente.
- `published_at`: momento em que a informação foi disponibilizada ao público.

Datas desconhecidas devem permanecer desconhecidas (NULL), não ser estimadas sem indicação. Intervalos devem ter regras consistentes de inclusão/exclusão e fuso horário documentados.

## 6. Estados processuais e responsabilidade

Registros sobre processos, investigações e sanções exigem domínio próprio e vocabulário controlado. No mínimo, distinguir:

- notícia ou comunicação de fato;
- apuração preliminar;
- investigação formal;
- denúncia ou acusação apresentada;
- recebimento da denúncia;
- decisão interlocutória;
- sentença;
- recurso pendente;
- decisão definitiva;
- absolvição, arquivamento, extinção ou anulação.

A lista é ilustrativa, não uma máquina de estados universal. Cada ramo jurídico e órgão possui terminologia própria. O modelo deve registrar órgão, número oficial, classe, assunto, partes conforme disponibilidade legal, eventos, decisões, recursos, datas e fonte. Nunca converter automaticamente investigação ou acusação em culpa.

## 7. Identificadores, qualidade e deduplicação

- Usar UUID ou identificador interno equivalente como chave primária.
- Armazenar identificadores externos em tabela própria, com emissor, tipo, valor e vigência.
- Não deduplicar pessoas apenas por nome, município ou partido.
- Registrar decisões de resolução de identidade, evidências utilizadas, grau de confiança e revisor.
- Permitir relações de possível duplicidade sem fundir registros prematuramente.
- Validar unicidade somente dentro do escopo correto do emissor e do tipo de identificador.

## 8. O que fica fora desta versão

Este documento não aprova ainda:
- esquema SQL ou migrações de banco;
- enumerações finais e regras jurídicas completas;
- modelagem detalhada de orçamento, despesas, contratos e licitações;
- modelagem integral de processos judiciais e administrativos;
- identidade de usuários, feed e comentários da futura rede social;
- política definitiva de retenção e preservação de documentos.

Esses domínios terão especificações próprias e revisão técnica, editorial, jurídica e de privacidade.

## 9. Próximas decisões

1. Aprovar o modelo conceitual e os limites de escopo.
2. Definir dicionário de campos e convenções de temporalidade.
3. Escolher um primeiro recorte de dados públicos para validar o modelo.
4. Elaborar ADR para banco, identificadores, auditoria e armazenamento de documentos.
5. Só então produzir o esquema lógico e migrações iniciais.

# Dicionário inicial de entidades — VERITAS BRASIL

**Identificador:** VB-DOC-010  
**Status:** Proposta v1; nomes e campos não são ainda contrato de API nem esquema SQL.

Este dicionário descreve o significado das entidades centrais. Campos obrigatórios e opcionais serão definidos no modelo lógico após validação com fontes reais.

## Convenções

- **ID interno:** identificador estável gerado pelo VERITAS.
- **Identificador externo:** código atribuído por sistema de terceiro; sempre acompanhado do emissor.
- **Vigência:** período em que o vínculo ou fato é válido no mundo real.
- **Registro:** momento em que o VERITAS recebeu ou alterou a informação.
- **NULL:** informação desconhecida ou não fornecida; não equivale a zero, falso ou "não se aplica".
- **Fonte primária:** origem oficial ou diretamente responsável pelo registro, quando disponível. Uma fonte oficial também pode conter erro e não dispensa contexto.

## 1. Território

| Entidade | Definição | Campos conceituais principais |
|---|---|---|
| TerritorialUnit | Unidade territorial ou administrativa | id, nome oficial, tipo, código IBGE/outro, país, situação, vigência |
| TerritorialUnitType | Vocabulário de tipos territoriais | código, nome, definição, nível hierárquico |
| TerritorialRelation | Relação entre unidades | unidade de origem, unidade de destino, tipo, vigência, evidência |
| ExternalIdentifier | Identificador em sistema externo | entidade, emissor, tipo, valor, validade |

## 2. Organizações públicas

| Entidade | Definição | Campos conceituais principais |
|---|---|---|
| Organization | Organização pública ou política | id, nome oficial, nome conhecido, tipo, esfera, poder, natureza jurídica, situação |
| OrganizationUnit | Unidade interna de organização | organização-pai, nome, tipo, vigência |
| OrganizationRelation | Relação institucional | origem, destino, tipo (subordinação, vinculação, sucessão etc.), vigência, fonte |
| OrganizationType | Vocabulário de tipos | código, definição, regras de classificação |

Não usar apenas o nome para identificar uma organização. Mudanças institucionais, reorganizações e sucessões precisam de registro temporal e documental.

## 3. Pessoas e vida política

| Entidade | Definição | Campos conceituais principais |
|---|---|---|
| Person | Pessoa com atuação pública no escopo | id, nome público, variantes documentadas, biografia factual mínima |
| PoliticalOrganization | Partido ou organização política | id, nome, sigla, natureza, situação, identificadores eleitorais |
| PersonAffiliation | Filiação ou vínculo político | pessoa, organização, tipo, início, fim, situação, fonte |
| Election | Eleição ou pleito | id, tipo, turno, data, abrangência, regras/versão aplicável |
| Candidacy | Candidatura | pessoa, eleição, cargo, circunscrição, partido/federação, número, resultado, fonte |
| PublicOffice | Cargo ou função pública | título, órgão, território, natureza (eletivo, nomeado, efetivo etc.) |
| LegislativeTerm | Legislatura ou período institucional | número/identificador, casa, início, fim |
| OfficeHolding | Exercício de cargo | pessoa, cargo, órgão, início, fim, condição, fonte |
| AppointmentEvent | Evento de trajetória funcional | tipo, pessoa, cargo, órgão, data, ato/documento, evidência |

**Cuidados:** candidatura, eleição, diplomação, posse e exercício são eventos distintos. Filiação partidária deve possuir intervalo temporal. Uma pessoa pode ter múltiplos vínculos em períodos diferentes; não substituir o histórico pelo vínculo atual.

## 4. Fontes e evidências

| Entidade | Definição | Campos conceituais principais |
|---|---|---|
| SourcePublisher | Responsável pela publicação | nome, tipo, esfera, domínio institucional |
| Source | Canal ou sistema de origem | emissor, nome, URL/base, tipo, licença/termos, periodicidade |
| SourceArtifact | Versão capturada de conteúdo | source, URL, título, publicação, captura, formato, hash, licença |
| Evidence | Unidade que sustenta ou contradiz afirmação | artefato, localização (página/linha/registro), trecho ou referência, classificação |
| AssertionEvidence | Relação entre afirmação e evidência | afirmação, evidência, papel, observação do revisor |

Uma evidência deve permitir que outra pessoa localize o conteúdo original. Para arquivos, registrar hash e versão. Para páginas dinâmicas, guardar data de acesso e, quando permitido, cópia ou captura preservada.

## 5. Afirmações e publicação

| Entidade | Definição | Campos conceituais principais |
|---|---|---|
| Assertion | Afirmação atômica sobre entidade ou evento | sujeito, predicado, valor, unidade, validade, classificação, estado de revisão |
| EditorialRecord | Conteúdo editorial contextualizado | título, texto, autor/editor, estado, metodologia, datas |
| CorrectionRecord | Correção, atualização ou retirada | registro afetado, versão, motivo, antes/depois, autor, data, evidência |
| ReviewDecision | Decisão de revisão | objeto, revisor, resultado, justificativa, data, conflito declarado |

Estados editoriais e classificações epistemológicas devem ser vocabulários controlados e versionados. Uma afirmação pode ter evidências que a apoiam e outras que a contradizem.

## 6. Ingestão e qualidade

| Entidade | Definição | Campos conceituais principais |
|---|---|---|
| IngestionRun | Execução de coleta | source, início/fim, status, versão do coletor, contagens, logs |
| RawRecord | Registro recebido da origem | ingestion_run, chave de origem, payload preservado, hash |
| Transformation | Processo de normalização ou cálculo | versão, código, parâmetros, entrada, saída, responsável |
| ValidationResult | Resultado de regra de qualidade | objeto, regra/versão, severidade, resultado, mensagem |
| DatasetRelease | Versão de conjunto de dados | domínio, versão, período de referência, publicação, metodologia |

## 7. Temporalidade — campos padronizados

| Campo | Significado |
|---|---|
| valid_from | Início da validade no mundo real, se conhecido |
| valid_to | Fim da validade no mundo real, se conhecido |
| recorded_at | Momento em que o VERITAS registrou a informação |
| superseded_at | Momento em que uma versão foi substituída |
| published_at | Momento de publicação pública |
| source_published_at | Data declarada de publicação pela fonte |
| retrieved_at | Momento em que o artefato foi obtido |

Não preencher datas ausentes por aproximação silenciosa. Se uma data estimada for indispensável, armazenar a natureza da estimativa, método, intervalo possível e justificativa.

## 8. Classificações que não devem ser confundidas

| Conceito | O que significa | O que não significa |
|---|---|---|
| Candidato | Pessoa registrada como concorrente em pleito | Que foi eleita ou tomou posse |
| Eleito | Resultado eleitoral reconhecido conforme fonte competente | Que já iniciou o exercício |
| Em exercício | Registro de exercício no período | Que não houve afastamento ou substituição |
| Investigado | Pessoa submetida a investigação, conforme registro | Que praticou crime |
| Denunciado/acusado | Acusação formal em determinada etapa | Que houve condenação |
| Condenado | Decisão condenatória no estágio indicado | Necessariamente decisão definitiva |
| Absolvido | Decisão absolutória no processo indicado | Que nunca houve investigação ou outro processo |

A situação processual deve sempre incluir órgão, processo, evento, data, fonte e estágio de definitividade quando disponível.

## 9. Regras de qualidade mínimas

1. Nenhuma afirmação pública factual sem vínculo com ao menos uma evidência verificável, salvo exceção editorial documentada.
2. Identificadores externos sempre guardam emissor e tipo.
3. Relações com vigência temporal não podem ser sobrescritas como se fossem permanentes.
4. Nomes e siglas são atributos, nunca chaves primárias.
5. Ausência de registro não prova inexistência do fato.
6. Dados conflitantes devem permanecer rastreáveis; não escolher automaticamente o mais recente sem avaliar autoridade, escopo e contexto.
7. Todo cálculo publicado deve apontar para dados de entrada, regra, versão e período de referência.
8. Toda correção material deve preservar a versão anterior e a justificativa.

## 10. Fora do dicionário v1

Orçamento, receitas, despesas, contratos, licitações, emendas, obras, sanções internacionais, tratados, indicadores sociais, processos judiciais detalhados e rede social terão dicionários específicos. Não ampliar este núcleo com campos improvisados para acomodar um único conjunto de dados.

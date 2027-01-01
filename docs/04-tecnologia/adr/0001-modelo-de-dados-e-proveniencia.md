# ADR 0001 — Modelo de dados e proveniência

**Status:** Aprovada por Vitor em 29/12/2026, de forma explícita e uma por vez. A aprovação vale para a direção e as condições registradas nesta ADR; o que ela deixou em aberto, fornecedor, custo, números e textos finais quando aplicável, continua dependendo de decisão própria dele, e o merge do documento, sozinho, nunca contou como aprovação.
**Data:** 26/12/2026
**Issue:** #7, modelo de dados inicial e registro de proveniência
**Base:** documento fundador VB-DOC-001, princípios institucionais VB-DOC-002, arquitetura VB-DOC-007, modelo conceitual VB-DOC-009, dicionário de entidades VB-DOC-010, proveniência e rastreabilidade VB-DOC-011 e inventário de fontes oficiais da issue #6.
**Documento companheiro:** `docs/03-dados/modelo-logico-postgresql.md`, desenho lógico que detalha tabelas, colunas e restrições.

## Contexto

O VERITAS BRASIL publica informação sobre entes federativos, representantes, recursos públicos e instituições, com a exigência fundadora de que toda informação publicada seja rastreável até a fonte, com os mesmos critérios para todos os partidos e governos, separando fato de alegação, análise e opinião, respeitando presunção de inocência, direito de resposta, privacidade e cobertura declarada sem exagero.

O modelo conceitual VB-DOC-009 já fixa os princípios de dados: identidade estável, identificadores externos preservados, temporalidade explícita, proveniência, histórico sem sobrescrita, separação de camadas e privacidade por padrão. A arquitetura VB-DOC-007 lista o PostgreSQL como banco relacional candidato e exige que decisões relevantes virem ADR, deixando explicitamente pendentes hospedagem, autenticação, busca, preservação documental e modelo de API pública.

A issue #7 pede o desenho lógico inicial cobrindo entes federativos, fontes, evidências e registro de proveniência, separando dado bruto, dado transformado, interpretação editorial e conteúdo público, com toda informação publicada apontando para fonte, versão, data e parâmetros da transformação.

Esta ADR registra somente as decisões já sustentadas pelos documentos base e pelo desenho lógico companheiro. O que os documentos base deixam em aberto continua em aberto aqui, listado na seção final, para a issue #8 e especificações próprias. Nada é decidido por inferência.

## Decisões propostas

### 1. PostgreSQL como banco relacional de referência do desenho lógico

O desenho lógico inicial é feito para PostgreSQL, o banco relacional candidato da arquitetura VB-DOC-007 e o banco nomeado na issue #7. Isso decide a linguagem do desenho (schemas, chaves estrangeiras, restrições, índices), não o provedor, a hospedagem nem o custo, que seguem pendentes na VB-DOC-007.

### 2. Quatro camadas em schemas separados

Dado bruto (`bruto`), dado transformado (`normalizado`), interpretação editorial (`editorial`) e conteúdo público (`publico`) vivem em schemas distintos, com fluxo em um único sentido e uma exceção nomeada: o catálogo de fontes é dado de referência prévio, cadastrado antes da coleta, e a camada bruta aponta para ele. A camada pública é projeção gravada e versionada do que foi aprovado, não leitura direta das camadas internas; conjunto normalizado liberado internamente não é publicação externa, e não há status de publicado fora da camada pública. A separação física sustenta a separação conceitual da VB-DOC-009 e permite conceder acesso por camada.

### 3. Identidade interna em UUID, identificador externo separado

Toda entidade tem identificador interno próprio em UUID, sem depender de nome, partido, cargo ou código de terceiro. Códigos oficiais, como o código de município do IBGE e os códigos eleitorais do TSE, vivem em tabela própria de identificadores externos, sempre com emissor, tipo, valor e vigência. Nome e sigla são atributos, nunca chaves. Homônimos permanecem entidades distintas até decisão registrada de resolução de identidade, com evidência e grau de confiança. O mesmo padrão identidade mais versão vale para o catálogo de fontes: publicador, fonte e conjunto têm identidade estável e ficha versionada, e cada coleta registra a versão da ficha vigente nela. Código de vocabulário controlado é imutável; mudança de significado exige código novo.

### 4. Histórico sem sobrescrita, com temporalidade explícita

Correção gera nova versão e marca a anterior como substituída. Entidades têm identidade estável separada dos atributos versionados, e vínculos temporais carregam validade no mundo real (`valid_from`/`valid_to`, intervalo semiaberto e precisão declarada), registro (`recorded_at`), substituição (`superseded_at`) e publicação (`published_at`) como marcos distintos. Data desconhecida permanece desconhecida.

### 5. Proveniência como estrutura, não como anotação

Fonte, artefato capturado com hash e data de coleta, evidência localizável, registro bruto preservado, transformação versionada com código e parâmetros, validação e afirmação formam uma cadeia de chaves estrangeiras reconstruível nos dois sentidos. Toda projeção pública, afirmação, unidade territorial ou conteúdo editorial, aponta para afirmação aprovada ou versão de entidade aprovada e carrega ou referencia por chave fonte e evidência, cobertura e correção aplicáveis; a aprovação de versão de entidade fica registrada no estado de revisão da versão e na decisão de revisão com alvo definido. Afirmação derivada, incluindo todo cálculo publicado, aponta para a execução de transformação que a gerou, com regra, versão, entradas, parâmetros registrados e período de referência; afirmação sem transformação só é transcrição de evidência ou declaração editorial nas classes que a admitem. Parâmetros de coleta e de transformação nunca são ambíguos: objeto vazio significa sem parâmetros, e ausência de registro exige motivo e não sustenta publicação. A proveniência visível na camada pública identifica fonte, versão do artefato e do conjunto, hash, localização da evidência, datas e transformação com parâmetros, para quem só enxerga o público reconstruir versão e parâmetros. Artefato sem caminho de localização recuperável, ou evidência sem as chaves mínimas de localização do seu tipo, não sustenta aprovação; onde o conteúdo preservado fica guardado continua decisão da #8, mas a exigência mínima de localizabilidade é deste desenho. Exceção à regra de evidência só com decisão de revisão registrada, marca e justificativa visíveis na projeção pública.

### 6. Afirmação atômica com classificação epistemológica obrigatória

A unidade publicável é a afirmação com sujeito, predicado de vocabulário controlado, valor tipado, validade, estado de revisão e classificação obrigatória entre fato documentado, declaração atribuída, alegação, hipótese, análise e opinião. Cada classe tem requisito próprio antes da aprovação: fato documentado exige evidência de apoio localizável; declaração atribuída e alegação exigem atribuição a quem disse e evidência do registro, com ressalvas na alegação; hipótese exige base, limites e evidência vinculada; análise exige metodologia e evidência vinculada; opinião identificada pelo autor é o único caso sem evidência de suporte exigida. A exceção editorial dispensa só o vínculo de evidência, nunca atribuição, metodologia ou rótulo, e aparece marcada e justificada na projeção pública. Evidências que apoiam, contradizem ou contextualizam permanecem todas vinculadas. Estados processuais são vocabulário preciso por etapa; não existe atributo de culpa, e investigação nunca vira condenação por regra automática. Contestação e direito de resposta são registros ligados à versão publicada exata, com tipos de alvo enumerados; o fluxo detalhado é follow-up nomeado no documento companheiro.

### 7. Ausência como NULL com motivo, cobertura como dado

Valor ausente é `NULL`, nunca zero, falso ou texto vazio, acompanhado de motivo controlado quando a distinção importa, e valor presente nunca coexiste com motivo de ausência. Estimativa não é publicada neste desenho: é categoria própria com natureza, método, intervalo e incerteza ainda não modelados, follow-up nomeado no documento companheiro, e não entra disfarçada de fato, análise ou hipótese. Cobertura é avaliação registrada com exatamente um alvo, conjunto normalizado ou conjunto da fonte, escopo territorial e temporal explícitos sem sobrecarga de `NULL`, estado completo, parcial ou desconhecido e método declarado; `complete` exige contagens e origem verificável do total esperado, não só método em texto. O estado de cobertura exibido ao público é derivado das avaliações vinculadas à projeção, a mais restritiva entre elas, e sem avaliação vinculada é desconhecido; cobertura parcial nunca é apresentada como completa.

### 8. Falha complementar não derruba o principal

Ingestões e validações são independentes por fonte e conjunto, com quarentena para itens reprovados. Falha, atraso ou quarentena de uma fonte não apaga, invalida nem bloqueia a publicação já validada de outra, e a projeção pública anterior permanece com o frescor antigo visível. Exclusão em cascata não é usada em relações de proveniência.

### 9. Privacidade por classificação e por camada

Artefato, registro bruto, evidência, pessoa, afirmação, conteúdo editorial e toda projeção pública carregam classificação de dado pessoal. Dado pessoal só publica com finalidade e base registradas e minimização conferida, e dado sensível nunca entra na camada pública. Dado pessoal publicado na fonte não entra automaticamente: finalidade, minimização e revisão registrada são pré-requisitos. Somente a camada pública, com projeção aprovada, é destino de leitura externa. Segredos e chaves de API nunca são dados deste esquema.

## Alternativas consideradas

- **Chave natural como chave primária (código IBGE, nome, sigla).** Rejeitada: código externo muda, é recodificado e varia por emissor; nome colide e muda. A VB-DOC-009 exige identidade estável e identificador externo preservado à parte.
- **Schema único com coluna de camada.** Rejeitada: enfraquece o controle de acesso por camada e facilita leitura pública acidental de dado bruto ou editorial não aprovado.
- **Estado atual sobrescrito, histórico em log lateral.** Rejeitada: correção silenciosa e perda da versão publicada violam o princípio de histórico preservado e o de correções visíveis.
- **Documento flexível como modelo principal, sem relações rígidas.** Rejeitada para o núcleo: proveniência, temporalidade e unicidade de identificador externo pedem integridade referencial e restrições verificáveis. JSON permanece onde a estrutura é da fonte (payload bruto) ou da execução (parâmetros).
- **Camada pública como view sobre a editorial.** Rejeitada: o que foi publicado em cada momento precisa continuar reconstruível após correções, retiradas e reprocessamentos, o que pede projeção gravada e versionada.
- **Referência polimórfica solta para sujeito de afirmação.** Rejeitada para o sujeito principal, em favor de registro central de entidades com chave estrangeira real. Referências de tipo variável permanecem apenas em tabelas de apoio (validação, revisão, correção, linhagem), limitação assumida e conferida por validação.

## Consequências

Positivas:

- Qualquer informação publicada pode ser auditada até fonte, artefato, evidência, transformação e revisão.
- Os mesmos vocabulários e restrições valem para todos os sujeitos, o que torna o critério igual verificável no esquema, não só na intenção.
- Correções, contestações e retiradas preservam histórico e permanecem visíveis.
- A primeira ingestão (IBGE, conforme inventário da #6) valida o desenho em recorte pequeno antes de domínios pesados.
- Cobertura parcial e ausência ficam explícitas para quem lê, sem número inventado.

Negativas e custos assumidos:

- Mais tabelas e mais junções do que um modelo de estado atual; leitura pública depende de projeção mantida pelo processo de publicação.
- Vocabulários controlados exigem governança: predicado, estado ou classificação novos entram por registro versionado, com definição.
- Versionar atributos e preservar bruto consome armazenamento e pede política de preservação, ainda não decidida.
- Regras que cruzam tabelas, como o requisito de evidência por classe epistemológica, a derivação do estado de cobertura exibido e a projeção pública exigir fonte de apoio ou marca de exceção, dependem do processo de aprovação e de validação, não só de restrição de coluna, e precisam de testes pelo lado negativo no primeiro recorte real.

## O que não está decidido

Os itens abaixo não são decididos por esta ADR, nem por inferência a partir dela. Hospedagem, autenticação, busca, preservação e API pública são o objeto da issue #8.

- Hospedagem e provedor do PostgreSQL, residência de dados, custo e limites operacionais.
- Autenticação e autorização de usuários e da equipe, além do requisito de acesso separado por camada.
- Motor de busca, indexação textual e experiência de pesquisa.
- Preservação documental: onde artefatos capturados ficam guardados, retenção, cópias e política de remoção por privacidade ou ordem legal.
- Modelo de API pública, formato de exposição e condições de reuso por terceiros.
- Monólito modular ou serviços separados, conforme pendência da VB-DOC-007.
- Ferramenta de migração, ORM e processo de evolução do esquema físico.
- Observabilidade, backup testado e recuperação de desastre em detalhe operacional.
- Enumerações finais de estados processuais e regras jurídicas completas por ramo e órgão.
- Modelagem de estimativa e fluxo detalhado de contestação e direito de resposta, follow-ups nomeados FU-7.1 e FU-7.2 no documento companheiro; até a modelagem, nenhuma estimativa é publicada.
- Modelagem detalhada de orçamento, despesas, contratos, licitações, obras e processos.
- Geometria e malhas territoriais, incluindo extensão espacial, que acompanham o piloto territorial.
- Identidade de usuários, consentimentos, feed, comentários e moderação da futura rede social.
- Particionamento, réplicas e otimização de desempenho sem volume real medido.

## Revisão desta ADR

ADR aprovada não é editada em silêncio: mudança de decisão gera nova ADR que substitui esta, citando o que mudou e por quê, no mesmo espírito do histórico sem sobrescrita que o modelo impõe aos dados. Enquanto estiver em proposta, ajustes acontecem na própria revisão da issue #7.

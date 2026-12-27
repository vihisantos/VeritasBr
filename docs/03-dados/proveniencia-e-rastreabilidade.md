# Proveniência e rastreabilidade de dados

**Identificador:** VB-DOC-011  
**Status:** Diretriz operacional preliminar v1.

## 1. Regra central

Toda informação factual apresentada pelo VERITAS BRASIL deve permitir reconstruir seu caminho:

**fonte → artefato capturado → evidência → registro bruto → transformação → validação → afirmação/conjunto publicado → apresentação ao público.**

Nem todo conteúdo editorial é uma simples transformação de dados. Interpretações, análises e conclusões devem ser identificadas como tais e vinculadas às evidências e à metodologia utilizadas.

## 2. Registro de uma fonte

Cada fonte deve possuir ficha com:

- nome e entidade publicadora;
- natureza: API, portal, base para download, diário oficial, documento, relatório ou outra;
- endereço oficial e escopo coberto;
- responsável institucional, quando identificável;
- periodicidade e cobertura temporal/geográfica;
- formato e estrutura dos dados;
- licença, termos de uso e restrições de redistribuição;
- limitações conhecidas, atrasos e histórico de indisponibilidade;
- data da última avaliação e responsável pela avaliação.

"Oficial" descreve a origem, não garante completude, precisão ou neutralidade.

## 3. Captura de artefatos

Para cada captura, registrar:

- fonte de origem;
- URL ou identificador de origem;
- data/hora de publicação declarada, se houver;
- data/hora de coleta em UTC;
- formato, tamanho e codificação;
- hash SHA-256 ou equivalente;
- versão, ETag ou identificador fornecido pela origem, se disponível;
- licença aplicável no momento da captura;
- método e versão do coletor;
- status da coleta e mensagens de erro.

Não contornar autenticação, controles de acesso ou restrições técnicas. Respeitar termos, direitos autorais, limites de requisição e regras de proteção de dados. O hash ajuda a detectar alteração do arquivo, mas não atesta autenticidade nem veracidade por si só.

## 4. Evidências localizáveis

Uma evidência deve indicar exatamente onde está o suporte:

- PDF: página e, quando possível, seção/tabela;
- planilha: arquivo, aba, intervalo/célula ou linha identificável;
- API: endpoint, parâmetros relevantes, identificador do registro e data de resposta;
- página HTML: URL, título, seção e data de captura;
- diário oficial: edição, data, página, ato e trecho;
- base tabular: nome da tabela, chave do registro, período de referência e versão.

Trechos citados devem ser proporcionais à finalidade e respeitar direitos autorais. Quando a reprodução não for permitida, armazenar referência e metadados suficientes para localização.

## 5. Transformações reproduzíveis

Cada transformação relevante precisa registrar:

- identificador e versão;
- descrição do objetivo;
- código ou artefato executável versionado;
- parâmetros e regras;
- entradas e saídas identificadas;
- período de referência;
- data/hora de execução;
- ambiente/dependências relevantes;
- autor ou responsável;
- testes e validações;
- limitações conhecidas.

Correções de código ou metodologia geram nova versão. Não recalcular silenciosamente uma série publicada sem registrar a mudança e avaliar seu impacto.

## 6. Afirmações e grau de suporte

Para afirmações editoriais ou factuais, registrar:

- sujeito e predicado;
- valor, unidade e período;
- classificação: fato documentado, declaração atribuída, alegação, hipótese, análise ou opinião;
- evidências que apoiam, contradizem ou contextualizam;
- responsável pela revisão;
- estado editorial;
- data da última verificação;
- ressalvas e limites de inferência.

A força da afirmação não pode exceder o que as evidências permitem. Uma fonte que registra uma acusação prova a existência daquele registro, não a veracidade automática da acusação.

## 7. Conflitos entre fontes

Quando fontes divergem:

1. preservar as versões e referências conflitantes;
2. comparar competência, escopo, período de referência e método de cada fonte;
3. identificar se a divergência decorre de atualização, definição, arredondamento, cobertura ou erro;
4. documentar o critério de escolha ou manter a divergência explícita;
5. submeter casos relevantes à revisão editorial;
6. atualizar a publicação sem apagar o histórico.

Não aplicar regra automática de "fonte mais recente vence" sem considerar a natureza do dado.

## 8. Correções e versões públicas

Correções materiais devem conter:

- item e versão afetados;
- descrição clara do erro ou atualização;
- valor/texto anterior e atual, quando possível;
- motivo e evidência da alteração;
- data da correção;
- responsável e revisão;
- impacto em gráficos, relatórios, APIs e conteúdos derivados.

Versões antigas devem permanecer acessíveis quando legalmente possível e adequado, com indicação inequívoca de que foram substituídas. Dados pessoais ou conteúdo que exija restrição legal devem seguir fluxo específico de privacidade e preservação mínima de auditoria.

## 9. Indicadores de qualidade

Cada conjunto de dados deve expor, quando aplicável:

- cobertura temporal e territorial;
- percentual de registros com fonte identificada;
- percentual de campos essenciais ausentes;
- atraso entre publicação na origem e coleta;
- frequência de atualização;
- quantidade de conflitos e pendências;
- versão da metodologia;
- data da última validação.

Não converter esses indicadores em nota geral de qualidade sem metodologia publicada. Ausência de dados deve ser visível, nunca representada como zero.

## 10. Fluxo operacional mínimo

```mermaid
flowchart TD
  A[Catalogar e avaliar fonte] --> B[Capturar artefato]
  B --> C[Preservar original e hash]
  C --> D[Extrair registros brutos]
  D --> E[Normalizar com versão]
  E --> F[Validar qualidade]
  F --> G{Aprovado?}
  G -- Não --> H[Quarentena e análise]
  H --> E
  G -- Sim --> I[Vincular evidências e afirmações]
  I --> J[Revisão editorial quando necessária]
  J --> K[Publicar com metodologia e histórico]
  K --> L[Monitorar atualização e correções]
```

## 11. Critérios para considerar uma integração pronta

- fonte catalogada e licença avaliada;
- coletor documentado e com limites de uso;
- artefatos originais identificáveis e íntegros;
- transformações versionadas e reproduzíveis;
- validações automatizadas e revisão de exceções;
- rastreabilidade de registros publicados;
- monitoramento de falhas e defasagem;
- procedimento de correção e reprocessamento;
- documentação de cobertura e limitações;
- avaliação de privacidade e segurança.

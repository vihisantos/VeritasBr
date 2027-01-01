# Catálogo de fontes e registro de proveniência

**Issue:** #12, corte parcial. **Base:** VB-DOC-011, modelo lógico de
`docs/03-dados` (seções 4.1, 4.2, 5.4 e 5.6) e inventários de
`docs/06-fontes`.

## O que este corte entrega

- `db/migrations/0002_catalogo_fontes_proveniencia.sql`: identidade e
  versão de publicador, fonte e conjunto (`normalizado.source_*`),
  artefato capturado com hash SHA-256 (`bruto.source_artifacts`),
  transformação versionada e execução com linhagem
  (`normalizado.transformations`, `transformation_runs`,
  `transformation_inputs`, `transformation_outputs`) e registro de
  proveniência (`normalizado.provenance_records`) ligável a
  `bruto.ingestion_runs` da migration 0001.
- `apps/api/app/catalog/`: catálogo inicial em código, só biblioteca
  padrão, com validação forte e o rótulo de fonte que a interface
  pública consome (`public_source_label`).
- Carga inicial do catálogo na migration, espelho exato do código,
  conferida campo a campo em teste, incluindo publicadores, cobertura
  declarada e a fonte-mãe dos conjuntos. Nenhum literal SQL quebra no
  meio do valor: texto longo concatena com `||` entre palavras e campo
  de identidade, URL e `doc_ref`, vai em literal único ou concatenado
  na barra, sempre com o valor exato.
- IDs UUIDv5 reproduzíveis: namespace
  `4dfe51f9-772f-5dc4-a948-a44f620b2010`, que é o UUIDv5 no namespace
  URL padrão de `urn:veritasbr:catalogo-fontes`, e nome `<tipo>:<slug>`,
  com tipo em `publisher`, `publisher_version`, `source`,
  `source_version`, `dataset` e `dataset_version`. A fórmula vive em
  `catalog_uuid()` e o namespace é literal fixo nos modelos: regenerar
  a carga reproduz os mesmos IDs.

A 0001 não é quebrada: as colunas novas em `bruto.ingestion_runs` são
anuláveis e coletas antigas seguem válidas para auditoria. Coleta sem
vínculo com o catálogo não sustenta publicação até o vínculo existir.

## Método e status, sem aprovação inventada

Cada entrada aponta para o documento que a sustenta (`doc_ref`) e o
status reflete o que o documento dá:

- **IBGE, API de Localidades** é a única `approved_initial_ingestion`,
  recomendação 1 do inventário e já ingerida na #11. Cobertura parcial
  nomeada: 5.570 de 5.571 municípios, Brasília como exclusão nomeada e
  União sem código inventado.
- **IBGE, malhas territoriais** e **IBGE, séries estatísticas** entram
  como `pending_evaluation`, sem URL, licença ou periodicidade: os
  inventários citam as duas só como avaliação separada pendente, e
  ausência confirmada vira ausência nomeada, nunca endereço chutado. O
  nome e o slug das séries estatísticas seguem o documento, sem nome de
  sistema que o inventário não cita.
- **TSE, Portal de Dados Abertos** (`tse-dados-abertos-2026`) é a
  fonte-mãe dos conjuntos eleitorais e existe nos dois lados do
  espelho: linha em `normalizado.sources` na migration e entrada
  `kind=portal` no catálogo Python, mãe declarada em `parent_slug` de
  cada conjunto. Sem ela os conjuntos ficariam órfãos no banco; com
  ela declarada, nenhum conjunto existe só no banco ou só no código, e
  o `catalog_slug` da proveniência é sempre o slug da ficha do dado,
  fonte ou conjunto, sem ambiguidade com o portal.
- **Dez conjuntos TSE das Eleições 2026** (candidatos, resultados,
  contas eleitorais, contas partidárias, partido, eleitorado,
  comparecimento e abstenção, pesquisas, códigos UF/municípios e
  boletim de urna) entram como `inventoried_not_approved`, porque
  `fontes-eleitorais-2026.md` declara não autorizar publicação por si
  só. Licença e periodicidade são as declaradas no catálogo conferido;
  onde o catálogo não declara, como a licença de comparecimento e
  abstenção e a frequência das contas eleitorais, fica o motivo de
  ausência registrado.

## Regras impostas no código e no banco

O SQL é barreira igual ao Python, não só registro. As mesmas regras
valem dos dois lados, e divergência entre carga e catálogo reprova em
teste de espelho.

- Fonte aprovada sem URL oficial https não existe; URL fora de domínio
  oficial conhecido do corte, com espaço, quebra de linha, controle,
  credencial ou porta explícita reprova na validação em Python e em
  `CHECK` com o mesmo domínio oficial no banco. `doc_ref` é caminho
  `docs/.../*.md` limpo nos dois lados, sem espaço nem quebra.
- Motivo de ausência só do vocabulário controlado, no código e em
  `CHECK`; texto presente vazio ou só com espaços reprova dos dois
  lados, inclusive licença, periodicidade e descrição do que falta.
- Chaves compostas impedem versão, conjunto, artefato e coleta de outra
  fonte: versão sem fonte, conjunto sem fonte-mãe e artefato divergente
  da proveniência não entram no banco.
- Rótulo público (`public_source_label`) só sai para fonte
  `approved_initial_ingestion`, com URL oficial e coleta registrada
  (`ingestion_run_id` presente). Fonte inventariada ou pendente de
  avaliação e proveniência sem coleta registrada são recusadas, e o
  rótulo carrega `status` e `doc_ref` para a interface nunca adivinhar
  a situação da fonte.
- Hash do artefato é SHA-256 hexadecimal minúsculo, no código e em
  `CHECK` do banco. Hash prova integridade do capturado, não veracidade.
- Transformação aplicada é obrigatória e versionada, com parâmetros
  registrados ou motivo de ausência; execução sem parâmetros registrados
  não sustenta publicação.
- Cobertura parcial exige o que falta nomeado e observado menor que o
  esperado; completa exige denominador maior que zero, observado igual
  ao esperado e referência do total esperado, sobrecobertura é
  inconsistência nomeada e não completa; desconhecida não carrega
  contagem, falta nem referência. A cobertura declarada da ficha mora
  nas tabelas de versão do banco, com denominador: a parcial nomeada
  do IBGE, 5.570 de 5.571 com Brasília como exclusão, está na carga
  inicial e não só no código.
- Valor ausente exige motivo do vocabulário controlado e nunca é
  estimado nem preenchido, inclusive `CHECK absent_value_estimated =
  false` no banco.
- Datas de coleta exigem fuso, coleta no futuro reprova e publicação da
  fonte posterior à coleta reprova.
- Mesmos critérios para todos os partidos e governos, fato separado de
  alegação e opinião, presunção de inocência e LGPD seguem dos
  princípios do produto e das limitações registradas por conjunto.

## Cobertura e limitações deste corte

- Cobertura do catálogo é parcial por desenho: só IBGE e TSE 2026
  inventariados. Câmara, Senado, Portal da Transparência, TCU, DOU e
  dados.gov.br seguem no inventário, fora deste corte.
- A interface pública que mostra a fonte de cada informação ainda não
  existe; este corte entrega o contrato de exibição
  (`public_source_label`) e as tabelas, não a tela. Por isso a #12 não
  fecha com este corte.
- Entradas e saídas de transformação (`transformation_inputs` e
  `transformation_outputs`) são polimórficas por desenho do modelo
  lógico e não têm chave estrangeira para a linha citada; a coerência
  delas é do código que grava a execução, ainda por vir. É o resíduo
  nomeado de integridade deste corte.
- O vínculo fino por registro publicado (evidência localizável por
  afirmação, `publico.published_sources`) é das issues seguintes do
  modelo lógico; aqui o vínculo é por artefato, coleta e transformação,
  com `record_locator` livre para o localizador do registro.
- Nenhum banco foi provisionado e nenhum fornecedor novo entrou: a
  migration é SQL puro para o PostgreSQL local de desenvolvimento.
- As migrations 0001 e 0002 foram executadas em sequência em
  PostgreSQL 16.2 descartável em 01/01/2027, com COMMIT nas duas e a
  carga inicial completa: 2 publicadores, 4 fontes e 10 conjuntos com
  suas versões. A barreira de URL do banco reprovou barra invertida,
  espaço, domínio fora do oficial e porta explícita em teste contra o
  CHECK real, e a URL oficial válida passou.

## Follow-ups nomeados

1. Interface pública de fonte por informação exibida, consumindo
   `public_source_label`, com cobertura e data de coleta visíveis.
2. Vínculo fino por registro e evidência localizável (modelo lógico
   seções 5.5 e 7), fechando a garantia de ponta a ponta da #12.
3. Fluxo editorial de aprovação de fonte e conjunto, com decisão
   registrada antes de qualquer status virar aprovado.
4. Ficha e avaliação de IBGE Malhas e séries estatísticas, com URL oficial conferida,
   antes de qualquer coleta dessas fontes.
5. Auditoria periódica do catálogo: licença, endereço e formato
   reconferidos na fonte, mudança gera nova versão da ficha.

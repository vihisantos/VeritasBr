# Fontes eleitorais oficiais, Eleições Gerais de 2026

**Status:** Inventário e desenho, sem ingestão de dados neste corte
**Data do levantamento:** 01/01/2027
**Base:** documento fundador VB-DOC-001, arquitetura VB-DOC-007, roadmap VB-DOC-008, inventário de fontes oficiais VB-DOC-009 e proveniência VB-DOC-011
**Decisão de foco:** Vitor, em 01/01/2027, focar o VERITAS BRASIL nas informações das eleições de 2026 a partir de fonte oficial do TSE e dos dados abertos eleitorais

Este documento não autoriza, por si só, a publicação de nenhum dado. Cada ingestão continua precisando de proveniência registrada, validação contra a fonte real, revisão de privacidade e indicador de cobertura. Nenhum conjunto foi baixado ou ingerido neste corte, a conferência foi de catálogo e páginas oficiais.

## Contexto conferido

- O calendário oficial das Eleições Gerais de 2026 foi estabelecido pela Resolução TSE nº 23.760, de 2 de março de 2026, com 1º turno em 4 de outubro de 2026 e 2º turno, onde houve, em 25 de outubro de 2026, cargos de Presidente e Vice-Presidente, Governador e Vice-Governador, Senador, Deputado Federal, Estadual e Distrital. Fonte oficial conferida em 01/01/2027, https://www.tse.jus.br/comunicacao/noticias/2026/Marco/eleicoes-2026-confira-as-principais-datas-do-calendario-eleitoral e a página dinâmica https://www.tse.jus.br/eleicoes/calendario-eleitoral
- Na data deste levantamento o pleito já ocorreu e a diplomação tinha data limite de 18 de dezembro de 2026 segundo o mesmo calendário. Isso não significa que todos os conjuntos estejam fechados, prestação de contas e processos podem seguir com retificações e decisões posteriores, ver limitações por conjunto.
- O Portal de Dados Abertos do TSE é a via principal de arquivos, https://dadosabertos.tse.jus.br/ , com API de catálogo CKAN conferida ao vivo em 01/01/2027. Os conjuntos de 2026 abaixo existiam no catálogo nessa data, com os metadados citados.

## Regras que valem para todos os conjuntos

- Mesmos critérios para todos os partidos, federações, coligações e candidatos, sem recorte editorial disfarçado de recorte técnico.
- Fato separado de alegação, análise e opinião. Conta entregue, conta julgada, apontamento, denúncia e decisão são estados distintos e nunca se convertem automaticamente em juízo de ilícito.
- Presunção de inocência e direito de resposta em contas, bens, certidões, denúncias e processos.
- Cobertura parcial nunca vendida como completa, valor ausente nunca estimado nem preenchido, falha de dado complementar nunca derruba o principal.
- Identificadores com namespace. Código de município do TSE e código de município do IBGE não são o mesmo código, a ligação só pela tabela oficial de correspondência, mantendo os dois códigos e a fonte do mapeamento.
- Licença conferida por conjunto no momento de cada coleta, mesmo quando o catálogo declara Creative Commons Atribuição. Atribuição ao TSE sempre, por rastreabilidade.
- Arquivos grandes em fluxo, nunca em planilha. O próprio TSE alerta no catálogo que arquivos CSV e TXT com muitas linhas podem não abrir por inteiro em software comum.

## Conjuntos oficiais relevantes

### 1. Candidatos 2026, candidaturas, bens, coligações, vagas

- **Órgão:** TSE, área gestora declarada Assessoria de Gestão Eleitoral, AGEL
- **URL oficial conferida em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/candidatos-2026
- **Recursos declarados no catálogo:** Candidatos, Informações complementares, Bens de candidatos, Coligações, Vagas, Motivo da cassação, Redes sociais de candidatos e Histórico de candidaturas em CSV compactado, mais fotos em JPEG, propostas de governo e certidões criminais em PDF por UF, 93 recursos no total
- **Formato:** CSV, JPEG e PDF, arquivos por UF e consolidado conforme o recurso, layout no leiame do próprio conjunto, a conferir arquivo a arquivo na ingestão
- **Periodicidade declarada:** 4 vezes ao dia durante o ciclo, metadado do conjunto atualizado em 11/11/2026 no catálogo conferido
- **Cobertura declarada:** Brasil, Eleições Gerais de 2026, escopo geopolítico Brasil
- **Licença declarada:** Creative Commons Atribuição
- **Campos-chave e ligações:** identificação da candidatura no TSE, cargo, UF, município e zona quando aplicável, partido, federação ou coligação, número de urna, situação do registro e do resultado. Bens declarados ligam à candidatura, não à pessoa em abstrato. O desenho exato de colunas só se fecha lendo o leiame de 2026 na ingestão, layout muda entre eleições
- **Limitações e riscos:** situação de candidatura muda por decisão judicial, cassação e retificação, o registro de hoje não apaga o de ontem. Bens são declaração do candidato, não avaliação auditada de patrimônio, e evolução patrimonial entre eleições exige metodologia própria antes de qualquer comparação. Certidões criminais e fotos são dado pessoal sensível no uso, republicação só com revisão de privacidade e finalidade, nunca como insumo de ranking. Redes sociais declaradas não provam autoria de conteúdo

### 2. Resultados 2026, votação por cargo, município, zona e seção

- **Órgão:** TSE, AGEL
- **URL oficial conferida em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/resultados-2026
- **Recursos declarados:** votação nominal por município e zona, votação em partido por município e zona, detalhe da apuração por município e zona, detalhe da apuração por seção eleitoral, votação por seção eleitoral por UF e para Presidente, histórico de totalização de Presidente por turno e relatórios de totalização em PDF, 63 recursos
- **Formato:** CSV compactado e PDF
- **Periodicidade declarada:** diária, metadado atualizado em 03/11/2026
- **Cobertura declarada:** Brasil, 1º e 2º turnos de 2026
- **Licença declarada:** Creative Commons Atribuição
- **Campos-chave e ligações:** eleição, turno, cargo, UF, código TSE de município, zona, seção quando houver, candidatura ou partido, votos nominais, de legenda, brancos, nulos e aptos conforme o arquivo. Ligação com território IBGE só pela tabela de códigos, seção e zona são unidades eleitorais, não divisões do IBGE
- **Limitações e riscos:** durante a apuração o dado é parcial por definição e qualquer republicação histórica precisa marcar o instante da captura, hoje o risco é retotalização e decisão judicial posterior mudando votos válidos e eleitos. O catálogo registra ressalva própria sobre transferência temporária de eleitores e o quantitativo de aptos nos arquivos, a nota integral da fonte acompanha o dado publicado. Votação por seção é agregada, mas seção pequena pode permitir inferência indevida sobre grupos, publicação em granularidade fina exige avaliação de privacidade e nunca inferência de voto individual

### 3. Prestação de contas eleitorais 2026

- **Órgão:** TSE, área gestora declarada Assessoria de Exame de Contas Eleitorais e Partidárias, ASEPA
- **URL oficial conferida em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-eleitorais-2026
- **Recursos declarados:** CNPJ de campanha em TXT, prestação de contas de órgãos partidários, prestação de contas de candidatos, extratos bancários de partidos, extratos bancários de candidatos, documentos fiscais de despesa e de receita em CSV compactado, 7 recursos
- **Formato:** CSV e TXT compactados
- **Periodicidade declarada:** o catálogo conferido não declara frequência para este conjunto, metadado atualizado em 22/09/2026. Ausência registrada como ausência, não estimada
- **Cobertura declarada:** Brasil, campanha de 2026, órgãos partidários e candidatos
- **Licença declarada:** Creative Commons Attribution
- **Campos-chave e ligações:** candidatura e CNPJ de campanha, órgão partidário, receitas e despesas declaradas, doadores e fornecedores conforme o arquivo, documentos fiscais e extratos como evidência separada da declaração
- **Limitações e riscos:** o metadado de setembro de 2026 é anterior ao pleito e à entrega final, então a completude das contas finais neste conjunto não está provada pelo catálogo e precisa de conferência arquivo a arquivo, com data de geração, antes de qualquer afirmação de cobertura. Contas têm parcial, final e retificações, cada versão é uma versão. Receita declarada, despesa declarada, documento fiscal, extrato, julgamento e decisão são coisas distintas. Doador e fornecedor são dado pessoal e empresarial publicado pela fonte, republicação com minimização, sem exposição além da finalidade e sem transformar doação lícita em suspeita

### 4. Prestação de contas partidárias 2026 e Partido 2026

- **Órgão:** TSE, ASEPA nas contas partidárias e AGEL em Partido 2026
- **URLs oficiais conferidas em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-partidarias-2026 e https://dadosabertos.tse.jus.br/dataset/partido-2026
- **Recursos declarados:** contas anuais partidárias e notas fiscais em CSV, atualização semanal declarada, metadado em 10/07/2026; perfil de filiação partidária da eleição de 2026 em CSV, atualização sob demanda, metadado em 28/12/2026
- **Licença declarada:** Creative Commons Attribution e Creative Commons Atribuição, respectivamente
- **Limitações e riscos:** conta anual partidária não é conta de campanha, não somar as duas sem metodologia. Filiação é vínculo com intervalo temporal, perfil agregado não autoriza republicar filiação individual de eleitor, dado pessoal e político sensível na LGPD

### 5. Partidos e federações registrados

- **Órgão:** TSE
- **URLs oficiais conferidas em 01/01/2027:** https://www.tse.jus.br/partidos/partidos-registrados-no-tse e https://www.tse.jus.br/partidos/federacoes-registradas-no-tse
- **Conteúdo:** partidos com sigla, nome, deferimento, presidência nacional e número de legenda, federações com deferimento, presidência e partidos integrantes, estatutos e certidões a partir das páginas
- **Formato:** página HTML oficial, sem conjunto tabular equivalente confirmado neste levantamento
- **Periodicidade:** não declarada nas páginas conferidas, registro muda por decisão do TSE, inclusive depois do pleito, federação nova pode ser registrada a qualquer tempo conforme a lei
- **Licença:** não declarada nas páginas conferidas, citar a fonte e não republicar além do fato registral sem conferência de termos
- **Campos-chave e ligações:** sigla, número de legenda, nome, data de deferimento e, nas federações, composição com vigência. Coligação de 2026 vem do conjunto de candidatos, federação é ente próprio com duração mínima legal, não confundir os três
- **Limitações e riscos:** página viva reflete o registro atual, não o da eleição. Para 2026 vale o retrato capturado com data e cruzado com coligações e candidaturas do pleito, fusão, incorporação e mudança de sigla ou número exigem histórico versionado

### 6. Eleitorado 2026, locais de votação e comparecimento

- **Órgão:** TSE, AGEL no eleitorado e Corregedoria-Geral Eleitoral, CGE, em comparecimento e abstenção
- **URLs oficiais conferidas em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/eleitorado-2026 e https://dadosabertos.tse.jus.br/dataset/comparecimento-e-abstencao-2026
- **Recursos declarados:** eleitorado, perfil do eleitorado com deficiência, eleitorado por local de votação, transferência temporária e perfil por seção eleitoral por UF em CSV, 33 recursos, atualização sob demanda, metadado em 11/09/2026; comparecimento e abstenção, pessoas com deficiência e transferência temporária em CSV, 3 recursos, atualização a cada eleição, metadado em 21/10/2026
- **Licença declarada:** Creative Commons Attribution no eleitorado, sem licença declarada no catálogo conferido para comparecimento e abstenção, conferir antes de reutilizar
- **Campos-chave e ligações:** UF, código TSE de município, zona, local e seção de votação, quantitativos agregados de aptos, comparecimento e abstenção conforme o arquivo
- **Limitações e riscos, LGPD:** só agregado entra. Nada de dado pessoal de eleitor, nada de título, CPF, endereço individual ou lista nominal. Perfil por seção e deficiência em recorte pequeno pode reidentificar, aplicar limiar mínimo de agregação e supressão de célula pequena antes de publicar. Local de votação é endereço de equipamento público ou cedido, publicar só o necessário ao serviço ao cidadão e com a data do retrato, local muda entre eleições

### 7. Pesquisas eleitorais registradas 2026

- **Órgão:** TSE, Secretaria Judiciária, SJD
- **URL oficial conferida em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/pesquisas-eleitorais-2026
- **Recursos declarados:** pesquisas, contratantes e pagantes em CSV, notas fiscais, questionários e detalhamento de bairro e município em PDF, 6 recursos
- **Periodicidade declarada:** diária, metadado em 10/02/2026, anterior ao período principal de registro, completude a conferir na ingestão
- **Licença declarada:** Creative Commons Attribution
- **Campos-chave e ligações:** número de registro da pesquisa, instituto, contratante, pagante, cargo, abrangência, período de campo e questionário conforme o arquivo
- **Limitações e riscos:** registro na Justiça Eleitoral não é validação de qualidade nem de resultado. Pesquisa é estimativa com margem e metodologia do instituto, nunca fato de votação, e série de pesquisas sem metodologia de agregação publicada não vira média nem ranking. Questionário e nota fiscal são documento, citar sem reproduzir além do permitido

### 8. Códigos oficiais de UF e municípios, TSE e IBGE

- **Órgão:** TSE, com códigos do IBGE
- **URL oficial conferida em 01/01/2027:** https://dadosabertos.tse.jus.br/dataset/codigos-oficiais-de-uf-e-municipios-segundo-o-tse-e-o-ibge
- **Recurso declarado:** um CSV compactado com os códigos oficiais de UF e municípios segundo TSE e IBGE, atualização sob demanda, metadado em 24/06/2025, licença Creative Commons Attribution
- **Uso:** única ponte autorizada entre município eleitoral e município IBGE neste desenho, versionada por captura. Município sem correspondência, distrito, exterior e zona sem município único ficam nomeados como não correspondidos, nunca aproximados por nome parecido sem registro da decisão

### 9. Conjuntos de apoio e auditoria do pleito

Conferidos no catálogo em 01/01/2027 e úteis como evidência, fora do primeiro recorte de publicação:

- Boletim de urna 2026, https://dadosabertos.tse.jus.br/dataset/resultados-2026-boletim-de-urna , CSV por UF e turno com hash SHA2, licença Creative Commons Atribuição
- Correspondências esperadas e efetivadas por turno, com arquivo de retificação declarado no próprio catálogo, exemplo vivo de que retificação é nova versão
- Arquivos transmitidos para totalização e logs de preparação de urnas, material de auditoria, sem licença declarada em um dos conjuntos de logs no catálogo conferido
- Processual 2026, processos, assuntos, decisões, partes e recursos em CSV, atualização sob demanda, metadado em 08/09/2026. Parte processual é dado pessoal e alegação em juízo, presunção de inocência integral, fora de publicação nominal sem desenho jurídico próprio
- Denúncias eleitorais 2026 do Pardal em CSV, denúncia é alegação não apurada, nunca publicada como fato nem com identificação de denunciado sem decisão e desenho próprio
- Mesárias, mesários e funções especiais 2026, convocação é dado pessoal de cidadão comum, fora do produto, no máximo agregado operacional se houver finalidade

### 10. DivulgaCandContas, consulta oficial por candidatura

- **Órgão:** TSE
- **Estado da conferência em 01/01/2027:** a existência e o papel do sistema foram confirmados em páginas oficiais do TSE, inclusive notícia de setembro de 2026 sobre a prestação de contas parcial com declaração de bens, certidões, arrecadação e gastos por candidatura. O acesso direto ao sistema não foi confirmado neste levantamento, a requisição de leitura retornou bloqueio, então nenhuma URL de consulta é afirmada aqui além das páginas oficiais citadas no checkpoint
- **Papel no desenho:** fonte de conferência pontual e de contexto por candidatura, não via de ingestão em massa. Ingestão vem dos arquivos abertos, com hash e versão. Divergência entre consulta e arquivo vira achado registrado, não correção silenciosa

## Desenho de ingestão proposto, alto nível

1. **Catálogo primeiro.** Cada conjunto entra no catálogo de fontes da #12 com órgão, URL, licença conferida na coleta, periodicidade declarada ou ausência dela, cobertura declarada e limitações desta ficha.
2. **Bruto preservado.** Download do arquivo oficial como artefato imutável com URL exata, data e hora de coleta em UTC, tamanho, codificação, hash SHA-256 e data de geração declarada pela fonte quando houver. Nada de editar bruto.
3. **Layout versionado.** Leiame de 2026 guardado junto, parser por eleição e por arquivo, teste de contrato de colunas que falha alto quando o layout muda, em vez de mapear coluna errada em silêncio.
4. **Proveniência por registro.** Cada linha normalizada aponta para artefato, arquivo interno, chave de origem e transformação versionada, conforme VB-DOC-011. Afirmação publicada reconstrói o caminho até a fonte.
5. **Retificação como nova versão.** Nova captura gera nova versão do conjunto e dos registros alterados, histórico preservado e consultável, com o que mudou nomeado. Vale para candidatura, resultado retotalizado, conta retificada e correspondência de urna.
6. **Identidade com namespace.** Candidatura, pessoa, partido, federação, coligação, CNPJ de campanha, município TSE, município IBGE, zona e seção são entidades e códigos distintos, ligados por tabelas explícitas e datadas, conforme o dicionário de entidades. Pessoa não se funde por nome parecido.
7. **Cobertura divulgada.** Cada publicação declara denominador, o que a fonte cobre, o que falta, data do retrato e estado, parcial, final ou retificado. Ausente aparece como ausente.
8. **Privacidade por desenho.** Minimização na entrada, supressão de célula pequena, nada de dado pessoal de eleitor, doador e fornecedor só no necessário, certidão e denúncia fora do recorte inicial.
9. **Validação contra a fonte real.** Totais de controle por UF, cargo e turno reconciliados com relatórios oficiais de totalização, contagens de candidaturas por cargo e situação, somas de receita e despesa por candidatura conferidas em amostra rastreável, divergência vira relatório de qualidade, não ajuste manual.
10. **Ordem sugerida de recortes, sem fornecedor nem custo:** códigos TSE e IBGE, candidaturas e coligações, resultados por município e zona, bens declarados, contas eleitorais com estado parcial ou final explícito, eleitorado agregado e pesquisas registradas. Cada recorte é uma entrega auditável, não um pacote único.

## O que não entra e por quê

- Dado pessoal de eleitor, lista nominal, título, CPF, endereço individual e filiação individual, LGPD e finalidade ausente
- Inferência de voto individual ou de grupo pequeno a partir de seção, local ou perfil, o voto é secreto e a inferência seria falsa precisão
- Ranking de candidatos, partidos ou municípios sem metodologia publicada, denominador e incerteza, ranking sem método é opinião disfarçada
- Média ou projeção de pesquisas sem metodologia própria aprovada, registro oficial não valida estimativa
- Denúncia, processo e certidão apresentados como culpa, alegação não é fato e presunção de inocência é gate
- Estimativa de valor ausente, preenchimento de conta não entregue, bem não declarado tratado como zero e município sem correspondência aproximado em silêncio
- Scraping em massa do DivulgaCandContas como substituto dos arquivos abertos, sem hash, sem versão e contra o desenho de proveniência
- Comparação de patrimônio entre eleições sem metodologia de deflação, cobertura e declaração aprovada antes

## Não conferido ou ausente neste levantamento

- Layout coluna a coluna de cada arquivo de 2026, depende do leiame e dos arquivos na ingestão, nenhum arquivo foi baixado neste corte
- Completude das contas finais de 2026 no conjunto aberto, metadado anterior ao pleito, conferir data de geração por arquivo
- Acesso direto ao DivulgaCandContas, bloqueado na leitura, papel confirmado só pelas páginas oficiais do TSE
- Licença de comparecimento e abstenção e de um conjunto de logs de urna, não declarada no catálogo conferido
- Frequência de atualização da prestação de contas eleitorais 2026, não declarada no catálogo conferido
- Termos de uso das páginas de partidos e federações registrados, não declarados nas páginas conferidas

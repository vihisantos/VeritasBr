# Mapeamento inicial de fontes oficiais brasileiras

**Versão:** 1.0  
**Data da pesquisa:** 26/12/2026  
**Status:** levantamento preliminar; não representa homologação técnica nem autorização jurídica para republicação irrestrita.

## Objetivo

Identificar fontes primárias ou oficiais que possam alimentar o VERITAS BRASIL, registrando cobertura, formas de acesso, identificadores, atualização conhecida, limitações e pontos que ainda precisam ser validados.

A prioridade é preservar a origem de cada registro e permitir que qualquer afirmação publicada seja reconstruída a partir da fonte, do arquivo ou resposta capturada, da data de coleta e das transformações aplicadas.

## Princípios de integração

1. **Fonte primária primeiro.** Catálogos agregadores ajudam a descobrir conjuntos, mas a integração deve apontar para o órgão produtor ou custodiante sempre que possível.
2. **Não confundir publicação com verdade definitiva.** Dados oficiais também podem conter omissões, retificações, atrasos, inconsistências e decisões posteriormente revistas.
3. **Preservar o original.** Guardar URL, identificador externo, data/hora de coleta, versão ou data de geração, checksum do arquivo e cópia do artefato quando permitido.
4. **Não sobrescrever histórico.** Retificações e novas extrações devem gerar novas versões, mantendo o que foi recebido anteriormente.
5. **Identificadores com namespace.** Códigos IBGE, TSE, Câmara, Senado, CNPJ e números processuais devem ser guardados com o sistema emissor; não presumir que códigos de sistemas diferentes sejam equivalentes.
6. **Licença por conjunto.** A licença deve ser verificada na página de cada dataset e versão. Acesso público não significa automaticamente ausência de restrições.
7. **Alegações exigem contexto.** Dados de investigação, sanção administrativa, contas eleitorais não julgadas ou apontamentos de auditoria não podem ser apresentados como condenação ou prova automática de ilícito.

## Inventário inicial

### 1. IBGE — localidades e referência territorial

- **Papel:** base territorial de referência para estados, municípios e demais divisões territoriais.
- **Acesso:** API de Localidades do Serviço de Dados do IBGE, com respostas estruturadas em JSON.
- **Documentação:** https://servicodados.ibge.gov.br/api/docs/localidades
- **Exemplos de recursos:** https://servicodados.ibge.gov.br/api/v1/localidades/estados e https://servicodados.ibge.gov.br/api/v1/localidades/municipios
- **Autenticação:** a documentação pública e o catálogo governamental indicam acesso aberto à API de localidades.
- **Identificadores:** preservar o código oficial do IBGE como identificador externo, sem usá-lo como ID interno universal.
- **Usos no VERITAS:** cadastro territorial, associação de eleições, despesas, contratos e indicadores a municípios e UFs.
- **Cuidados:** alterações territoriais, nomes históricos e códigos de outros órgãos precisam de tabelas de correspondência versionadas. Para séries históricas, não assumir que a divisão territorial atual se aplica retroativamente.
- **Validação pendente:** confirmar endpoints necessários, cobertura de distritos/subdistritos e política de atualização; avaliar separadamente malhas geográficas e séries estatísticas do IBGE.

### 2. TSE — eleições, candidaturas e contas eleitorais

- **Papel:** fonte oficial para candidaturas, eleitorado, resultados, totalização, pesquisas registradas e prestações de contas eleitorais e partidárias.
- **Portal:** https://dadosabertos.tse.jus.br/
- **Documentação institucional:** https://www.tse.jus.br/comunicacao/noticias/2026/Marco/portal-de-dados-abertos-do-tse-amplia-acesso-a-informacoes-eleitorais-e-fortalece-transparencia
- **Exemplo de conjunto:** prestação de contas eleitorais 2024 — https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-eleitorais-2024
- **Formato/acesso:** catálogo de conjuntos com arquivos para download; os conjuntos consultados incluem CSV e TXT e documentação de variáveis. O portal informa licença Creative Commons Attribution para os conjuntos de prestação de contas consultados.
- **Identificadores:** guardar IDs de candidatura, partido, eleição, município e códigos próprios do TSE; mapear municípios para IBGE por tabela oficial de correspondência, sem supor igualdade entre códigos.
- **Usos no VERITAS:** histórico eleitoral, candidaturas, resultados por cargo/território, receitas e despesas de campanha e contas partidárias.
- **Cuidados:** arquivos podem ser grandes; não usar planilhas com limite de linhas como mecanismo de ingestão. Distinguir receita declarada, despesa declarada, documento fiscal, extrato bancário, julgamento de contas e eventual decisão judicial. A situação de contas não deve ser convertida automaticamente em juízo de fraude.
- **Validação pendente:** documentar, eleição por eleição, layout, data de geração, retificações, cobertura de cada arquivo, licença e regras de atualização. Confirmar como relacionar candidatura, pessoa, partido, federação/coligação e CNPJ de campanha ao longo do tempo.

### 3. Câmara dos Deputados — atividade parlamentar e legislativa

- **Papel:** fonte oficial sobre deputados, órgãos, proposições, tramitações, eventos, votações e despesas parlamentares.
- **API REST e documentação:** https://dadosabertos.camara.leg.br/swagger/api.html
- **Especificação OpenAPI:** https://dadosabertos.camara.leg.br/api/v2/api-docs
- **Acesso:** API REST com respostas JSON e XML; há também arquivos para download em vários formatos.
- **Recursos relevantes:** deputados; proposições; autores; tramitações; votações; votos; orientações de bancada; órgãos; eventos e despesas da Cota para o Exercício da Atividade Parlamentar (CEAP).
- **Atualização:** a documentação dos arquivos consultados informa atualização diária para diversos conjuntos, inclusive votações e despesas.
- **Identificadores:** preservar o identificador/URI da Câmara para parlamentar, proposição, votação, órgão e evento.
- **Cobertura histórica:** a documentação alerta que o acervo de proposições não é uniforme: há registros de algumas proposições entre 1934 e 1945; de 1946 a 2000, tipos específicos relacionados a normas; e, de 2001 em diante, cobertura mais ampla das proposições tramitadas.
- **Cuidados:** voto individual existe para votações nominais e abertas; registros de votações simbólicas podem ser parciais. A própria documentação alerta que a proposição efetivamente votada nem sempre está identificada de forma inequívoca. Arquivos CEAP têm organização e identificadores diferentes dos demais conjuntos.
- **Usos no VERITAS:** perfis históricos, mandatos, produção legislativa, tramitação, votação nominal, despesas e participação em órgãos.
- **Validação pendente:** medir limites de paginação e comportamento da API, testar consistência entre endpoints e arquivos anuais e definir política de captura de alterações retroativas.

### 4. Senado Federal — atividade parlamentar e legislativa

- **Papel:** fonte oficial sobre senadores, matérias, comissões, sessões, votações, discursos e informações administrativas.
- **Catálogo:** https://www12.senado.leg.br/dados-abertos
- **API legislativa:** https://legis.senado.leg.br/dadosabertos/api-docs/swagger-ui/index.html
- **Acesso:** a documentação da API legislativa informa acesso público sem autenticação. O catálogo oferece CSV, XML e Web Services, conforme o conjunto.
- **Identificadores:** preservar identificadores próprios de parlamentar, matéria, sessão, comissão e votação.
- **Usos no VERITAS:** mandatos e composição histórica, proposições, votações, discursos, despesas, orçamento, contratações e gestão de pessoas.
- **Cuidados:** os formatos e a disponibilidade variam por conjunto; não presumir que todos os dados administrativos tenham a mesma API, granularidade ou frequência de atualização.
- **Validação pendente:** mapear individualmente os serviços e arquivos prioritários, formatos de resposta, datas de referência, histórico disponível, licença e regras de atualização.

### 5. CGU — Portal da Transparência do Governo Federal

- **Papel:** dados de despesas, contratos, licitações, convênios, emendas, servidores, viagens, sanções e outros registros federais.
- **API e Swagger:** https://api.portaldatransparencia.gov.br/swagger-ui/index.html
- **Catálogo institucional:** https://www.gov.br/conecta/catalogo/apis/portal-da-transparencia-do-governo-federal
- **Acesso:** API REST documentada. A interface Swagger apresenta mecanismo de autorização; a integração deve prever credencial/chave e observar os limites e condições publicados pela CGU.
- **Identificadores:** preservar IDs de registros, códigos de órgão/unidade gestora, CNPJ/CPF quando legalmente publicáveis e referências a processos ou instrumentos.
- **Usos no VERITAS:** execução federal, transferências, contratos, licitações, emendas, sanções administrativas e despesas.
- **Cuidados:** escopo predominantemente federal; não tratar a ausência de registro como prova de inexistência do fato. Dados pessoais devem ser minimizados e tratados conforme a LGPD e as regras de acesso aplicáveis. CEIS, CNEP e CEPIM são cadastros com natureza e efeitos distintos.
- **Validação pendente:** inventariar endpoint por endpoint, confirmar cabeçalhos de autenticação, cotas, paginação, filtros de data e política de atualização; documentar semântica de cada cadastro sancionatório.

### 6. Tesouro Nacional — Siconfi

- **Papel:** informações contábeis, orçamentárias e fiscais da União, estados, DF e municípios, incluindo RREO, RGF, DCA e Matriz de Saldos Contábeis.
- **Documentação da API:** https://apidatalake.tesouro.gov.br/docs/siconfi/
- **Visão institucional:** https://www.tesourotransparente.gov.br/consultas/consultas-siconfi/siconfi-api-de-dados-abertos
- **Acesso:** API pública, sem identificação ou remuneração pelo uso, conforme orientação oficial; respostas JSON.
- **Limites documentados:** padrão de 5.000 itens por página e limite de uma requisição por segundo. A documentação recomenda respeitar as orientações para evitar bloqueio.
- **Identificadores:** usar o cadastro de entes e preservar código/identificação do ente, exercício, período, relatório, anexo e versão/entrega.
- **Usos no VERITAS:** comparação fiscal entre entes, receitas, despesas, limites legais, dívida e séries de execução/gestão fiscal.
- **Cuidados:** declarações podem ser retificadas e entregues em momentos diferentes. Comparações exigem compatibilizar exercício, período, esfera, anexo, estágio e classificação contábil. Não comparar valores nominais sem explicitar inflação, população e metodologia.
- **Validação pendente:** escolher um relatório piloto, mapear endpoints e parâmetros exatos, testar paginação, retificações e consistência entre dados publicados e documentos oficiais.

### 7. PNCP — Portal Nacional de Contratações Públicas

- **Papel:** fonte nacional de divulgação de planos de contratação, editais, avisos, atas, contratos e termos aditivos.
- **Portal de dados abertos:** https://www.gov.br/pncp/pt-br/acesso-a-informacao/copy_of_dados-abertos
- **Manual da API de consulta:** https://pncp.gov.br/manual-consulta/pt-br/latest/singlehtml/
- **Swagger de produção:** https://pncp.gov.br/api/consulta/swagger-ui/index.html
- **Acesso:** API REST com JSON; o PNCP informa que as consultas de dados abertos podem ser feitas sem cadastro ou login.
- **Identificadores:** preservar o número de controle PNCP e também CNPJ do órgão, ano e sequencial de origem quando disponíveis.
- **Usos no VERITAS:** rastrear planejamento, disputa, adjudicação/homologação, contratos, atas e aditivos.
- **Cuidados:** a documentação distingue API de consulta e API de integração; utilizar a primeira para leitura. A cobertura depende da publicação pelos órgãos e do regime aplicável. O PNCP não deve ser tratado como prova de que todos os atos de contratação de todos os entes estão completos.
- **Validação pendente:** testar endpoints e filtros de publicação/vigência, paginação, anexos e documentos, histórico de retificações e integridade de vínculos entre edital, item, ata, contrato e aditivo.

## Matriz de prioridade preliminar

| Fonte | Domínio principal | Acesso conhecido | Prioridade |
|---|---|---|---|
| IBGE | Território | API JSON | P0 — referência transversal |
| TSE | Eleições e contas eleitorais | Arquivos abertos | P0 — primeiro recorte histórico |
| Câmara | Legislativo federal e despesas | API + arquivos | P0 |
| Senado | Legislativo federal | API + catálogo | P0 |
| Siconfi | Contas fiscais subnacionais | API JSON | P1 |
| CGU | Execução e integridade federal | API com autorização | P1 |
| PNCP | Compras e contratos nacionais | API JSON | P1 |

Prioridade não é avaliação de qualidade institucional. Representa apenas a ordem sugerida para validação técnica e construção do primeiro conjunto de dados.

## Primeiro conjunto-piloto recomendado

**Eleições municipais de 2024**, com escopo inicial controlado:

1. Territórios: municípios e UFs do IBGE.
2. Eleição: identificação do pleito, turnos, cargos e circunscrições.
3. Candidaturas: pessoa/candidatura, partido e situação registrada pelo TSE.
4. Resultados: votos e situação eleitoral, respeitando cargo, turno e território.
5. Contas eleitorais: receitas e despesas declaradas, documentos e dados de prestação de contas disponíveis.
6. Correspondência territorial: tabela explícita TSE ↔ IBGE, mantendo ambos os códigos e a fonte do mapeamento.

**Por que este recorte:** exercita pessoas, organizações políticas, vínculos temporais, territórios, fontes, artefatos, afirmações e proveniência sem começar por um universo excessivamente grande. Também permite testar o modelo conceitual da PR #2 com dados reais antes de desenhar tabelas SQL.

**Fora do primeiro piloto:** inferir corrupção, ilegalidade, influência ou culpa a partir de valores, fornecedores, relações pessoais ou situação processual. Essas análises exigem evidências adicionais, contexto e revisão editorial.

## Checklist de homologação de cada fonte

- [ ] Órgão produtor/custodiante e finalidade do conjunto identificados.
- [ ] URL oficial, documentação e versão registradas.
- [ ] Licença/termos de uso verificados para o conjunto específico.
- [ ] Método de acesso, autenticação, limites e paginação testados.
- [ ] Formato, encoding, separador decimal, datas e timezone documentados.
- [ ] Identificadores, chaves e relações com outros sistemas mapeados.
- [ ] Cobertura temporal e geográfica avaliadas.
- [ ] Frequência real de atualização e retificação medidas.
- [ ] Amostra bruta preservada com checksum e data de coleta.
- [ ] Regras de qualidade, deduplicação e reconciliação documentadas.
- [ ] Dados pessoais e restrições legais avaliados.
- [ ] Responsável e data da última validação registrados.

## Próxima etapa técnica

Após a aprovação deste inventário, executar uma prova de conceito somente de leitura com os dados do TSE 2024 e a referência territorial do IBGE. A prova deve produzir um relatório de qualidade e mapeamento de entidades, sem publicar conclusões políticas e sem criar ainda o esquema definitivo do banco.

# Inventário de fontes oficiais e licenças

**Identificador sugerido:** VB-DOC-009
**Status:** Levantamento inicial para a Etapa 0, sujeito a conferência antes de cada ingestão
**Issue:** #6, inventário de fontes oficiais e licenças
**Base:** documento fundador VB-DOC-001, arquitetura VB-DOC-007 e roadmap VB-DOC-008
**Data do levantamento:** 26/12/2026

## Objetivo

Mapear as fontes oficiais que alimentam a Etapa 1, base pública e território, registrando para cada uma o que fornece, formato e API, frequência de atualização, licença e condições de reutilização, limites de uso, contato e link oficial. Ao final, recomendar as fontes aprovadas para a ingestão inicial.

Este documento não autoriza, por si só, a publicação de nenhum dado. Cada ingestão continua precisando de proveniência registrada, validação, revisão de privacidade e indicador de cobertura, conforme os princípios do documento fundador e os critérios de avanço do roadmap.

## Base legal comum

- Lei nº 12.527/2011, Lei de Acesso à Informação, direito de acesso a informações públicas.
- Decreto nº 8.777/2016, Política de Dados Abertos do Poder Executivo federal. Define dado aberto como dado acessível ao público, em meio digital, estruturado em formato aberto, processável por máquina, referenciado na internet e sob licença aberta que permite livre utilização, consumo ou cruzamento, limitando-se a creditar a autoria ou a fonte. Também prevê permissão irrestrita de reuso das bases publicadas em formato aberto.
- Lei nº 14.129/2021, Lei do Governo Digital, que amplia a lógica de dados abertos para os Poderes da União e órgãos como o TCU.
- Lei nº 13.709/2018, LGPD. Dado público não é autorização irrestrita para republicar dado pessoal. Toda fonte com dado pessoal exige minimização, finalidade e revisão antes da publicação.
- Lei nº 9.610/1998, direitos autorais. Atos oficiais, como leis, decretos e decisões, não são objeto de proteção autoral nos termos do art. 8º, o que ajuda no caso do Diário Oficial e da jurisprudência, mas não dispensa citar a fonte nem conferir os termos do serviço de acesso.

Regra prática do VERITAS BRASIL, derivada dos princípios fundadores: citar sempre a fonte oficial, a data de coleta e o link de origem, mesmo quando a licença não exige. Atribuição é parte da rastreabilidade, não só obrigação legal.

## Tabela completa

| Fonte | O que fornece para a Etapa 1 | Formato e API | Frequência de atualização | Licença e reutilização | Limites de uso | Contato e link oficial |
|---|---|---|---|---|---|---|
| IBGE, API de Localidades | Divisão territorial oficial, União, 27 UFs, municípios com código de 7 dígitos, distritos, regiões imediatas e intermediárias, hierarquia territorial completa. É a espinha dorsal do cadastro de entes federativos | API REST pública em JSON, sem chave. Endpoints de estados, municípios e distritos, com opção de visão nivelada em lista plana. Também há malhas territoriais em GeoJSON por API própria | Sem calendário fixo. A API reflete a base vigente e muda quando há criação, extinção ou reclassificação de localidade. Coletar com hash do conteúdo para detectar mudança, pois a API não informa ETag nem Last-Modified de forma confiável | Sem licença nomeada declarada na API. São dados abertos federais sob a LAI e o Decreto nº 8.777/2016, com reutilização livre inclusive comercial, citando o IBGE como fonte. Incerteza registrada abaixo | Sem limite publicado de requisições. Uso responsável, cache local e coleta espaçada, a base muda raramente. Microdados estatísticos são outro regime, com sigilo e termos próprios, e não fazem parte desta fonte | Atendimento do IBGE pelos canais oficiais do portal. Documentação em https://servicodados.ibge.gov.br/api/docs/localidades |
| Câmara dos Deputados, Dados Abertos | Deputados atuais e históricos, partidos, proposições, tramitações, votações e votos nominais, eventos, órgãos e cota parlamentar. Alimenta pessoas públicas, mandatos e atividade legislativa | API REST v2 em JSON, sem chave e sem cadastro, com paginação e links de navegação. Arquivos em massa em CSV por ano para proposições, votações, votos e eventos, e arquivo único de deputados | Diária. Os arquivos em massa são regerados durante a noite e a API reflete a base corrente | A página de dados abertos não declara licença nomeada nem termos próprios encontrados neste levantamento. Os termos de uso do portal da Câmara dizem que as informações publicadas são de domínio público, gratuitas e reproduzíveis desde que citada a fonte. Base adicional na LAI e no Decreto nº 8.777/2016. Citar sempre a Câmara dos Deputados | Sem limite publicado de requisições. Paginar em vez de pedir tudo de uma vez e preferir CSV em massa para carga histórica. Atenção a dado pessoal publicado na fonte, como nome civil e data de nascimento, que só entra no VERITAS se houver finalidade e revisão de privacidade | Canais oficiais da Câmara dos Deputados no portal institucional. Portal em https://dadosabertos.camara.leg.br/ e API em https://dadosabertos.camara.leg.br/api/v2 |
| Senado Federal, Dados Abertos Legislativos e Administrativos | Senadores, mandatos, filiações, matérias e processos legislativos, votações, comissões, agenda, legislação federal com referências ao Diário Oficial. A API administrativa traz despesas da cota, servidores e contratos | API pública sem chave. Legislativo em JSON ou XML pelo sufixo do endereço, com documentação Swagger. Administrativo em JSON próprio para cota e gestão | Varia por coleção, anual, mensal, diária ou não definida, conforme a própria descrição do serviço. Na prática, cadastros e votações mudam no ritmo da atividade legislativa, coleta diária é suficiente | A página oficial sobre dados abertos define dado aberto como liberado sob licença que permite uso livre por qualquer pessoa, em formato legível por máquina, exigindo no máximo citar a fonte. Não há licença nomeada padrão, como CC BY, anexada a todos os arquivos legislativos neste levantamento. Citar sempre o Senado Federal | Sem limite publicado de requisições. Volumes pequenos, 81 cadeiras, cache diário resolve. Conferir a periodicidade de cada coleção antes de prometer frescor na interface | Canais oficiais do Senado Federal. Legislativo em https://legis.senado.leg.br/dadosabertos e administrativo em https://adm.senado.gov.br/adm-dadosabertos |
| Portal da Transparência do Governo Federal, CGU | Despesas, receitas, contratos, licitações, convênios, emendas parlamentares, servidores, viagens e benefícios do Executivo federal. É a principal fonte da Etapa 2 e entra na Etapa 1 só como ingestão federal inicial de prova | API REST em JSON com documentação Swagger, exigindo chave de acesso gratuita vinculada a cadastro. Também há download de dados em arquivos CSV por mês e ano, com dicionário de dados por conjunto | Varia por conjunto. Despesas e pagamentos acompanham a execução no Siafi com defasagem própria de cada base, arquivos mensais fecham por competência. Conferir a data de atualização de cada conjunto antes de exibir | Dados abertos do Executivo federal sob LAI e Decreto nº 8.777/2016, reutilização livre citando a fonte. A chave da API é credencial de acesso, não licença, e não pode ser compartilhada nem publicada no repositório | Limites de requisição por minuto publicados na página oficial da API, com teto menor em consultas restritas e risco de suspensão da chave em caso de abuso. Números exatos devem ser reconferidos na página oficial no momento da implementação, pois podem mudar. Preferir download em massa para carga histórica e API para consulta pontual | Ouvidoria e canais da CGU e do portal. API em https://api.portaldatransparencia.gov.br/swagger-ui/index.html |
| TSE, Portal de Dados Abertos | Candidatos, bens declarados, coligações, resultados e votação por município e zona, eleitorado, prestação de contas eleitoral e partidária, códigos oficiais de UF e município. Alimenta memória política e o cruzamento territorial eleitoral | Arquivos ZIP por ano com CSV por UF e consolidado nacional, com arquivo leiame em PDF descrevendo o layout. CSV em Latin-1, separador ponto e vírgula e campos entre aspas. O portal de catálogo tem API de metadados | Conjuntos de candidatos e resultados declaram atualização diária durante o ciclo eleitoral. Prestação de contas não declara frequência no catálogo conferido. Fora de ano eleitoral, a base é essencialmente histórica | Conjuntos conferidos declaram Creative Commons Atribuição, CC BY, no catálogo. Reutilização livre inclusive comercial, com atribuição ao TSE. Conferir a licença de cada conjunto no momento da coleta, pois o catálogo é por conjunto | Sem limite publicado para download dos arquivos. Arquivos grandes exigem processamento em fluxo, nunca abrir em planilha. Cuidado com dupla contagem, o consolidado nacional repete os arquivos por UF. Dado pessoal de candidato segue o que a fonte publica e a resolução eleitoral vigente, com revisão de privacidade antes de republicar | Canais oficiais do TSE. Catálogo em https://dadosabertos.tse.jus.br/ |
| TCU, Dados Abertos e Jurisprudência | Acórdãos por ano, jurisprudência selecionada, súmulas, respostas a consultas e boletins. Alimenta auditorias e registros de controle com situação processual precisa | Download em CSV, acórdãos separados por ano, com dicionário de dados das bases. Arquivos grandes, centenas de MB por ano nos acórdãos recentes. Não foi identificada API pública geral equivalente neste levantamento | A página de jurisprudência exibe data de última atualização, conferida em 27/11/2026 no levantamento. Tratar como atualização periódica sem calendário garantido e registrar a data exibida a cada coleta | A página de dados abertos do TCU adota a definição da Open Knowledge Foundation, uso, reutilização e redistribuição livres, no máximo com crédito de autoria e mesma licença. Não há licença nomeada única identificada para todos os conjuntos neste levantamento. Citar sempre o TCU e conferir o conjunto específico | Sem limite publicado para download. O custo é de volume e processamento, não de acesso. Acórdão não é condenação definitiva por si só, a situação do processo precisa acompanhar o registro, conforme o princípio de presunção de inocência e classificação jurídica precisa | Ouvidoria 0800-644-2300 e sede (61) 3527-7222, conforme a página oficial. Portal em https://sites.tcu.gov.br/dados-abertos/ e jurisprudência em https://sites.tcu.gov.br/dados-abertos/jurisprudencia/ |
| Diário Oficial da União, Imprensa Nacional | Atos oficiais federais nas três seções, leis, decretos e normas na seção 1, atos de pessoal na seção 2, contratos, editais e avisos na seção 3, com edições extras. É a evidência primária de publicação oficial | XML estruturado e PDF por edição. INLABS dá acesso gratuito aos arquivos completos dos últimos 4 meses, com scripts oficiais de automação de download. Períodos anteriores ficam nas coleções de dados abertos da Imprensa Nacional, em ZIP por ano, mês e seção | Diário, em dias de publicação, com edições extras quando houver. Coleções históricas são fechadas por mês | Atos oficiais não têm proteção autoral pelo art. 8º da Lei nº 9.610/1998 e os conjuntos mensais aparecem catalogados como CC0 no dados.gov.br segundo levantamento secundário, a confirmar na página do conjunto. O acesso via INLABS segue os termos do serviço e exige cadastro. O XML não substitui o PDF certificado como prova formal | Janela de 4 meses no INLABS, histórico só pelas coleções. Cadastro necessário para o serviço diário. Volume alto se baixar tudo, coletar por seção e período com critério explícito | Canais oficiais da Imprensa Nacional. Coleções em https://www.in.gov.br/dados-abertos/base-de-dados/publicacoes-do-dou e automação em https://github.com/Imprensa-Nacional/inlabs |
| dados.gov.br, Portal Brasileiro de Dados Abertos | Catálogo federal de conjuntos de dados dos órgãos, com metadados, organização responsável, licença declarada, periodicidade e link para o recurso na origem. Não é fonte primária, é o índice para descobrir e auditar fontes | API REST em JSON para busca, listagem e detalhe de conjuntos, organizações, grupos e tags, com documentação Swagger. Os dados em si ficam no órgão de origem | Metadados acompanham a publicação dos órgãos e a coleta dos catálogos. A frequência que vale é a do conjunto na origem, declarada nos metadados | A licença é a de cada conjunto catalogado, declarada nos metadados. O portal exige licença aberta para catalogação, mas o VERITAS deve registrar a licença do conjunto específico, nunca presumir pela presença no catálogo | Sem limite publicado identificado neste levantamento para a API de catálogo. Usar para descoberta e auditoria de metadados, não como espelho de dados | Coordenação Geral de Transparência Ativa e Dados Abertos, suporte.dadosabertos@cgu.gov.br e (61) 2020-6538, conforme o catálogo de APIs governamentais. API em https://dados.gov.br/swagger-ui/index.html |

## Leitura por fonte

### IBGE, a base territorial

É a fonte mais simples e mais importante da Etapa 1. Sem código oficial de município e hierarquia territorial, nenhum cruzamento entre orçamento, eleição e indicador se sustenta. A API é pública, sem chave, em JSON, e a base muda raramente, o que combina com coleta espaçada, hash de conteúdo e versionamento do bruto. A fragilidade é a licença não nomeada, tratada nas incertezas.

### Câmara e Senado, o cadastro político federal

As duas Casas têm API pública sem chave e cobrem mandatos, partidos, proposições e votações. A Câmara ainda oferece CSV em massa por ano, ideal para carga histórica sem martelar a API. O Senado separa legislativo e administrativo, e a periodicidade varia por coleção, o que exige registrar o frescor por tipo de dado. Nenhuma das duas declara licença nomeada padrão neste levantamento, mas ambas publicam sob o regime de dados abertos e a Câmara afirma domínio público com citação da fonte nos termos do portal.

### Portal da Transparência, poderoso e com chave

É a fonte central da Etapa 2, orçamento e gestão. Para a Etapa 1, serve como prova de ingestão federal, um recorte pequeno e bem documentado, por exemplo contratos ou despesas de um órgão e período. Exige chave gratuita, tem limites por minuto e risco de suspensão em abuso, então o desenho certo é download em massa para histórico, API para consulta, chave guardada como segredo fora do repositório e respeito estrito aos limites publicados.

### TSE, licença clara e arquivo pesado

É a fonte com licença mais clara do levantamento, CC BY declarada por conjunto. O custo é operacional, ZIP por ano, CSV em Latin-1, consolidado que duplica as UFs e marcadores próprios de nulo e dado não divulgável descritos no leiame. Entra bem na Etapa 3, memória política, e na Etapa 1 só o conjunto de códigos oficiais de UF e município, útil para cruzar território eleitoral com território do IBGE.

### TCU, evidência de controle com volume alto

Acórdãos e jurisprudência são evidência primária de controle externo, mas os arquivos anuais têm centenas de MB e o conteúdo exige cuidado jurídico, situação do processo, colegiado, relator e acórdãos relacionados. Não é fonte de estreia. Entra quando houver modelo de proveniência e classificação jurídica prontos, provavelmente na Etapa 3.

### Diário Oficial, a prova de publicação

O DOU é onde o ato oficial existe formalmente. XML estruturado permite busca e cruzamento, e o INLABS automatiza o download recente. As limitações são cadastro, janela de 4 meses no serviço diário e volume. Para a Etapa 1, basta catalogar a fonte e, se houver piloto, coletar um recorte estreito por seção e período, sempre guardando edição, seção, página e link como evidência.

### dados.gov.br, o índice

Não fornece dado primário. Fornece descoberta, metadado e licença declarada por conjunto. O uso certo no VERITAS é alimentar o catálogo de fontes oficiais da Etapa 1 e auditar periodicamente se licença, periodicidade e link de origem continuam os mesmos.

## Recomendação para a ingestão inicial

Aprovadas para a ingestão inicial da Etapa 1, nesta ordem:

1. **IBGE, API de Localidades.** Primeira ingestão do projeto. Entrega União, UFs e municípios com código oficial, sustenta o cadastro de entes federativos e o piloto territorial. Sem chave, JSON, base estável.
2. **Câmara dos Deputados, Dados Abertos.** Cadastro de deputados e partidos pela API ou pelo CSV, como primeira base de pessoas públicas e mandatos. Sem chave, atualização diária, histórico em massa disponível.
3. **Senado Federal, Dados Abertos Legislativos.** Senadores, mandatos e filiações, completando o Congresso. Sem chave, volume pequeno, registrar periodicidade por coleção.
4. **dados.gov.br, API de catálogo.** Só metadados, para montar e auditar o catálogo de fontes oficiais com licença e periodicidade declaradas por conjunto.
5. **Portal da Transparência, recorte de prova.** Um conjunto pequeno e fechado, com chave cadastrada, limites respeitados e dicionário de dados registrado, para validar o pipeline de ingestão federal antes da Etapa 2. Não é carga completa de despesas.

Catalogadas, mas fora da ingestão inicial:

- **TSE**, exceto códigos oficiais de UF e município se o piloto precisar cruzar território eleitoral. Candidatos, resultados e contas entram na Etapa 3, com processamento de arquivo grande e revisão de privacidade.
- **TCU**, entra com modelo jurídico e de proveniência maduros, na Etapa 3.
- **Diário Oficial da União**, entra como evidência de publicação quando houver busca e armazenamento de documentos, com recorte por seção e período. Cadastro no INLABS só quando a coleta for aprovada.

Critérios que sustentam a recomendação, alinhados ao roadmap: fonte oficial primária, acesso sem custo, formato aberto processável por máquina, licença ou regime de reuso compreensível, volume compatível com manutenção enxuta e utilidade direta para território, catálogo, proveniência e piloto.

## Regras de coleta derivadas deste inventário

- Toda coleta guarda o arquivo bruto intacto, com data e hora, endereço de origem, hash e licença registrada naquele dia.
- Toda informação publicada aponta para a fonte, com link e data de coleta visíveis.
- Chave de API é segredo, fica fora do repositório e nunca aparece em documento, issue ou log.
- Limite publicado de requisições é teto, não meta. Coleta espaçada, cache e arquivo em massa sempre que existirem.
- Dado pessoal publicado na fonte não entra automaticamente. Nome civil, nascimento, CPF quando presente e bens declarados exigem finalidade, minimização e revisão registrada.
- Cobertura parcial aparece como parcial, com indicador por ente, período e tipo de registro.
- Mudança de licença, endereço ou formato detectada na auditoria do catálogo gera registro de correção e reavaliação da fonte.

## Incertezas nomeadas

1. **Licença nomeada ausente em IBGE, Câmara, Senado e TCU.** Nenhuma dessas fontes apresentou, neste levantamento, uma licença padrão nomeada, como CC BY ou CC0, anexada de forma geral aos dados. A base de reuso é o regime federal de dados abertos, LAI, Decreto nº 8.777/2016 e Lei nº 14.129/2021, mais os termos de cada portal quando existem. Antes de redistribuir bases derivadas em massa ou de uso comercial relevante, confirmar por escrito com cada órgão ou registrar parecer. Para publicação com atribuição e link para a origem, o risco é baixo, mas não é zero.
2. **Limites exatos do Portal da Transparência.** Os tetos por minuto e as consultas restritas devem ser reconferidos na página oficial da API no momento da implementação. Este documento registra a existência dos limites e o risco de suspensão da chave, sem fixar número que pode mudar.
3. **Licença CC0 dos conjuntos do DOU no dados.gov.br.** A indicação de CC0 veio de levantamento secundário e precisa de confirmação na página oficial de cada conjunto antes de ser afirmada no produto. O fundamento do art. 8º da Lei nº 9.610/1998 cobre o ato oficial, não necessariamente todo o conteúdo publicado no Diário, como avisos de terceiros na seção 3.
4. **Periodicidade real por coleção no Senado e no TCU.** O Senado declara periodicidades variadas e o TCU exibe data de atualização sem calendário garantido. O frescor exibido na interface precisa nascer da data de coleta e da data declarada pela fonte, nunca de promessa genérica.
5. **Contatos diretos das equipes de dados abertos.** Fora dados.gov.br e TCU, este levantamento registrou os canais oficiais gerais de cada órgão, não e-mails de equipes específicas, para não publicar endereço não confirmado. Completar quando houver contato real com cada fonte.
6. **Termos do INLABS.** O serviço exige cadastro e tem termos próprios de uso que precisam ser lidos e aceitos pela conta do projeto antes de qualquer automação. Nada foi cadastrado neste levantamento.
7. **Estabilidade de endereços e formatos.** APIs e arquivos de órgãos públicos mudam sem aviso longo. O catálogo de fontes precisa de auditoria periódica e o pipeline precisa falhar de forma visível, sem publicar dado parcial como se estivesse completo.

## Próximos passos sugeridos

1. Aprovar as cinco fontes da ingestão inicial e registrar a decisão na issue #6.
2. Criar a conta e a chave do Portal da Transparência só quando o recorte de prova for definido, guardando a chave como segredo.
3. Ligar este inventário ao modelo de dados e proveniência da issue #7, com campos de fonte, licença, endereço, data de coleta e hash.
4. Na auditoria do catálogo, reconferir licença e periodicidade de cada conjunto no dados.gov.br e nas páginas oficiais.

## Fontes consultadas neste levantamento

- Roadmap, arquitetura e documento fundador do próprio repositório, VB-DOC-008, VB-DOC-007 e VB-DOC-001.
- IBGE, documentação da API de Localidades, https://servicodados.ibge.gov.br/api/docs/localidades
- Câmara dos Deputados, Dados Abertos, https://dadosabertos.camara.leg.br/
- Senado Federal, Dados Abertos Legislativos, https://legis.senado.leg.br/dadosabertos e Administrativos, https://adm.senado.gov.br/adm-dadosabertos
- Portal da Transparência, API REST, https://api.portaldatransparencia.gov.br/swagger-ui/index.html
- TSE, Portal de Dados Abertos, https://dadosabertos.tse.jus.br/
- TCU, Dados Abertos, https://sites.tcu.gov.br/dados-abertos/ e Jurisprudência, https://sites.tcu.gov.br/dados-abertos/jurisprudencia/
- Imprensa Nacional, publicações do DOU em dados abertos, https://www.in.gov.br/dados-abertos/base-de-dados/publicacoes-do-dou e INLABS, https://github.com/Imprensa-Nacional/inlabs
- dados.gov.br, API do Portal Brasileiro de Dados Abertos, https://dados.gov.br/swagger-ui/index.html e catálogo de APIs governamentais, https://www.gov.br/conecta/catalogo/apis/api-portal-de-dados-abertos
- Decreto nº 8.777/2016, texto oficial da Política de Dados Abertos do Poder Executivo federal.

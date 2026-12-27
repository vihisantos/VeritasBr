# ADR 0002 — Monólito modular ou serviços separados

**Status:** Proposta, aguardando aprovação. Nenhum esqueleto, migração ou separação de serviços deve ser criado a partir desta ADR antes disso.
**Data:** 27/12/2026
**Issue:** #8, ADRs das decisões pendentes
**Base:** documento fundador VB-DOC-001, arquitetura VB-DOC-007, ADR 0001 (issue #7, modelo de dados e proveniência) e issue #10 (esqueleto web e API).
**Relação com a ADR 0001:** a ADR 0001 deixou explicitamente para a issue #8 a escolha entre monólito modular e serviços separados. Esta ADR trata só dessa escolha; as demais pendências da VB-DOC-007 continuam abertas, listadas ao final.

## Contexto

A arquitetura VB-DOC-007 lista uma stack candidata a validar, não uma stack fechada: Next.js com TypeScript, Tailwind, Python com FastAPI, PostgreSQL, Supabase Auth, Redis, Meilisearch ou OpenSearch, MapLibre com OpenStreetMap, ECharts, ETL em Python, object storage compatível com S3, Cloudflare e Vercel. Os objetivos declarados são rastreabilidade, separação entre ingestão, validação, armazenamento e publicação, histórico e proveniência, modularidade entre domínios, segurança e privacidade, acessibilidade e desempenho, auditoria e evolução gradual sem complexidade desnecessária.

Os domínios previstos são muitos: identidade e acesso, catálogo de fontes e evidências, ingestão e qualidade, finanças públicas, território e entes, pessoas públicas, mandatos e partidos, legislação e jurisprudência, processos e auditorias, indicadores, relações internacionais, publicação editorial e checagem e, no futuro, comunidade. Nem todos existem nas Etapas 0 e 1, e nem todos têm o mesmo ritmo, volume ou sensibilidade.

O estado real hoje é pequeno: site estático e funções serverless na Vercel, projeto `veritasbr`, equipe essencialmente de uma pessoa e custo que precisa caber em orçamento ainda não dimensionado nesta ADR. A issue #10 pede o esqueleto com web em Next.js/TypeScript, API em Python/FastAPI e PostgreSQL. Ou seja, mesmo a primeira versão já terá mais de um processo em execução, o que obriga a distinguir processo de serviço antes de decidir qualquer coisa.

Os princípios do produto valem como gate e condicionam a forma do sistema, não só o conteúdo: fonte rastreável em tudo que publica, mesmos critérios para todos os partidos e governos, fato separado de alegação, análise e opinião, presunção de inocência e direito de resposta, privacidade e LGPD, cobertura parcial nunca vendida como completa, valor ausente nunca estimado nem preenchido e falha de dado complementar nunca derrubando o principal. Uma arquitetura que permita publicar sem proveniência, aplicar critério diferente por sujeito ou apagar histórico por acidente reprova nesses gates, seja monólito ou não.

A ADR 0001 já propôs, em desenho, PostgreSQL como referência, quatro schemas por camada (`bruto`, `normalizado`, `editorial` e `publico`), UUID interno, histórico sem sobrescrita e proveniência estrutural. Esta ADR não reabre isso; ela decide como o código se organiza em volta dessas camadas.

## Decisão proposta

Adotar um **monólito modular**: um único sistema, versionado e implantado de forma coordenada, dividido internamente em módulos de domínio com fronteiras explícitas e regras de dependência verificáveis. Não adotar, neste momento, serviços de domínio separados, com deploy, banco ou ciclo de vida próprios.

Três distinções sustentam a decisão:

1. **Módulo não é processo.** Módulo é fronteira de responsabilidade e de código. Processo é unidade de execução. O mesmo monólito roda em papéis de processo diferentes conforme o trabalho: processo web, processo de API e processos de job ou worker de ingestão. Separar processo por papel não cria serviço de domínio.
2. **Processo não é serviço.** Serviço, aqui, significa unidade autônoma de domínio, com interface de rede própria, deploy independente e, em geral, dados próprios. Papéis de processo do mesmo sistema, implantados na mesma versão e compartilhando o mesmo banco e as mesmas regras, não são serviços nesse sentido.
3. **Camada não é módulo.** As camadas da ADR 0001 (`bruto`, `normalizado`, `editorial`, `publico`) governam o fluxo do dado e o acesso a ele. Os módulos governam quem é dono de cada regra e de cada tabela. Um módulo pode escrever em mais de uma camada ao longo do fluxo, e uma camada recebe escrita de módulos diferentes, sempre sob as regras abaixo.

Na prática, a proposta é:

- **Um sistema, uma versão.** Web, API e jobs saem da mesma base versionada e são promovidos de forma coordenada. Não há compatibilidade entre versões diferentes de módulos para manter, porque não há deploy independente de módulo.
- **Um banco de referência.** O PostgreSQL do desenho da ADR 0001 é compartilhado pelos módulos, com os quatro schemas por camada. Não há banco por módulo nem por domínio nesta fase. Compartilhar o banco não autoriza acesso livre: vale a regra de propriedade de tabela abaixo.
- **Módulos só onde há domínio real.** Nas Etapas 0 e 1, criam-se apenas os módulos que a fila exige, na ordem dela: catálogo de fontes e evidências, ingestão e qualidade, território e entes, publicação editorial e checagem e o núcleo compartilhado mínimo. Domínios futuros, como legislação, relações internacionais e comunidade, não ganham esqueleto vazio antecipado; quando entrarem, entram como módulo novo seguindo as mesmas regras.
- **Comunicação interna em processo.** Dentro da API e dos jobs, um módulo chama outro pela sua interface pública, no mesmo processo, sem rede, sem serialização e sem fila distribuída obrigatória. A única fronteira de rede interna prevista é a da web falando com a API, que é fronteira de apresentação, não de domínio.
- **Extração futura é exceção com gatilho.** Um módulo só vira serviço separado quando um dos gatilhos objetivos desta ADR for atingido e registrado, com nova ADR. A fronteira de módulo de hoje é o que torna essa extração possível depois, sem pagar o custo dela agora.

## Desenho de fronteiras e regras de dependência

### Módulos e responsabilidade

| Módulo | Responsabilidade | Escreve em | Não faz |
| --- | --- | --- | --- |
| Núcleo compartilhado | Identidade interna, vocabulários controlados, tempo e temporalidade, classificação de dado pessoal, tipos de proveniência | Tabelas próprias de referência | Regra de domínio de nenhum outro módulo; não é depósito de utilidades |
| Catálogo de fontes e evidências | Publicador, fonte, conjunto, ficha versionada, artefato capturado, evidência localizável | Catálogo e `bruto` (artefato e evidência) | Interpretar conteúdo nem publicar |
| Ingestão e qualidade | Coleta por fonte, registro bruto preservado, transformação versionada, validação, quarentena | `bruto` e `normalizado` | Escrever em `editorial` ou `publico`; corrigir dado na origem |
| Domínios de conteúdo (território e entes primeiro; depois finanças, pessoas e mandatos, legislação, processos, indicadores) | Entidades, versões, vínculos temporais e afirmações do seu domínio, com os mesmos vocabulários para todos os sujeitos | `normalizado` e, via fluxo editorial, `editorial` | Publicar direto; criar vocabulário ou critério próprio fora do núcleo |
| Publicação editorial e checagem | Revisão, classificação epistemológica, decisão de revisão, projeção pública versionada, correção, contestação e direito de resposta | `editorial` e `publico` | Alterar bruto ou normalizado para fazer a publicação fechar |
| Identidade e acesso | Quem acessa o quê, por camada e por papel, quando a autenticação for decidida | Tabelas próprias | Decidir conteúdo; a escolha de provedor e mecanismo segue aberta |

A tabela é o desenho de fronteira, não uma lista de pastas. Se uma responsabilidade nova não couber em um módulo existente sem forçar, ela é candidata a módulo novo, e a decisão fica registrada; ela não entra no núcleo compartilhado por conveniência.

### Regras de dependência

1. **Dependência só pela interface pública do módulo.** Cada módulo expõe uma interface pública pequena, de casos de uso e consultas, e esconde o resto. Importar arquivo interno de outro módulo é violação, mesmo dentro do mesmo processo e da mesma linguagem.
2. **Grafo acíclico.** Módulo de domínio pode depender do núcleo compartilhado e do catálogo de fontes e evidências. Publicação depende dos domínios e do catálogo. Ingestão depende do catálogo e do núcleo, e entrega dado normalizado sem conhecer publicação. Nenhum módulo depende da web, e o núcleo não depende de módulo algum. Ciclo entre dois módulos é sinal de fronteira errada e se resolve redesenhando a interface, não com import circular tolerado.
3. **Propriedade de tabela.** Cada tabela tem um módulo dono, registrado junto ao desenho físico. Só o dono escreve nela. Outro módulo lê pelo dono, pela interface pública ou por visão de leitura explicitamente aprovada e nomeada como tal; nunca escreve na tabela alheia nem depende de coluna interna sem passar pela interface.
4. **Fluxo de camadas em um sentido.** Escrita segue `bruto`, depois `normalizado`, depois `editorial`, depois `publico`, com a exceção já nomeada na ADR 0001: o catálogo de fontes é referência prévia e a camada bruta aponta para ele. Nenhum caminho pula camada: ingestão não publica, domínio não projeta público, web não lê `bruto`, `normalizado` ou `editorial`.
5. **Publicação é o único caminho para o público.** Só o módulo de publicação escreve em `publico`, e só a partir de afirmação ou versão aprovada, com fonte, evidência, cobertura e classificação conforme a ADR 0001. Não existe atalho de publicação por script, job ou endpoint administrativo fora desse módulo; correção e retirada também passam por ele, gerando nova versão, sem sobrescrita.
6. **Mesmo critério, código único.** Vocabulários, estados processuais, classificação epistemológica e regras de ausência e cobertura vivem no núcleo e nos módulos donos, uma vez só, valendo para todos os partidos, governos e sujeitos. Regra específica por sujeito, quando a lei ou a fonte realmente diferir, entra como dado ou parâmetro registrado com justificativa, nunca como ramo de código escondido por nome.
7. **Falha complementar isolada.** Ingestão e validação são independentes por fonte e conjunto, com quarentena, como na ADR 0001. Falha de uma fonte, de um job ou de um recurso complementar da interface, como mapa ou gráfico, não apaga nem bloqueia o que já está publicado e validado; o frescor antigo permanece visível. Módulo fora do ar não pode derrubar a leitura do já publicado.
8. **Privacidade por camada e por módulo.** Acesso a schema é concedido por papel de processo e de usuário, no mínimo necessário. Dado pessoal e sensível seguem a classificação da ADR 0001; módulo que não precisa de dado pessoal não recebe acesso a ele, mesmo estando no mesmo sistema e no mesmo banco.
9. **Fronteira verificável, não combinada.** As regras 1 a 4 precisam de verificação automática no repositório, por teste de arquitetura ou regra de importação equivalente, rodando na integração contínua quando ela existir para o código. Fronteira que só existe em documento é considerada inexistente para efeito desta ADR; se a verificação automática não for viável na stack escolhida, isso volta como bloqueio registrado, não como exceção silenciosa.

### Web, API, ingestão e jobs sem serviços prematuros

- **Web (Next.js/TypeScript candidato, issue #10)** é apresentação. Renderiza o que a API entrega da camada pública e, nas telas internas futuras, o que a API autorizar. Não acessa banco, não contém regra de domínio nem critério editorial, e não decide o que é fato, alegação ou cobertura; ela exibe a classificação que veio da publicação. Acessibilidade e desempenho são requisitos dela, sem reabrir decisão de conteúdo.
- **API (Python/FastAPI candidato, issue #10)** é a fronteira de aplicação do monólito. Ela expõe os casos de uso dos módulos para a web e para uso interno, aplica autorização por camada e papel quando a autenticação for decidida e traduz erro de domínio em resposta sem vazar estrutura interna. A API não é um módulo de domínio nem um serviço por domínio: é um processo só, com as rotas agrupadas por módulo dono, para a fronteira continuar visível.
- **Ingestão e ETL (Python candidato)** rodam como jobs ou workers, processos separados da API por papel, não por domínio. Job de coleta escreve em `bruto`; transformação versionada escreve em `normalizado`; validação aprova ou põe em quarentena. Job não publica, não edita editorial e não corrige publicação. Cada execução registra fonte, versão da ficha, parâmetros, início, fim, resultado e quarentena, para a proveniência da ADR 0001 fechar.
- **Jobs em geral** são idempotentes ou declaram por que não são, têm dono (o módulo cuja regra executam), janela e limite de recurso próprios e podem ser reexecutados sem duplicar artefato, registro ou projeção. Agendamento é mecanismo operacional, não arquitetura: esta ADR não escolhe agendador, fila nem cache, e nenhum deles vira pré-requisito para o primeiro recorte funcionar. Se uma fila for adotada depois, ela transporta comando para o módulo dono; ela não vira dona de regra.
- **Mesma versão, papéis diferentes.** Web, API e jobs são implantados de forma coordenada a partir da mesma versão do sistema. Rodar o worker em máquina ou horário diferente da API, para não competir por recurso, é decisão operacional permitida e não transforma o worker em serviço, desde que versão, banco, regras e ciclo de vida continuem os do monólito.
- **Sem rede interna entre domínios.** Não há chamada HTTP, fila ou evento distribuído entre módulos nesta fase. Evento interno, se usado, é registro no mesmo banco e na mesma transação do fato que o gerou, consumido por job do módulo interessado; ele não substitui a interface pública nem cria consistência eventual entre domínios sem decisão própria.

## Alternativas consideradas

### Microsserviços desde já, um por domínio

Rejeitada para este momento. Com equipe essencialmente de uma pessoa, cada serviço cobra o seu custo fixo: deploy próprio, configuração, segredos, observabilidade, compatibilidade de versão entre serviços, falha parcial de rede e transação distribuída onde hoje há transação local, justamente nos pontos em que a proveniência pede atomicidade, como aprovar e projetar. Os domínios ainda nem existem todos, e as fronteiras reais entre eles só vão aparecer com os primeiros dados de verdade, a começar pelo recorte territorial. Separar agora congelaria fronteira chutada e multiplicaria superfície operacional sem ganho demonstrado de escala, isolamento ou ritmo de entrega. Nada nesta rejeição é definitivo: ela vale até um gatilho objetivo ser atingido.

### Monólito sem fronteiras, código único por camada técnica

Rejeitada. Um único bloco organizado só por tipo técnico, com acesso livre a tabelas e regras espalhadas entre web, API e scripts, é o caminho mais rápido nas primeiras semanas e o mais caro depois: publicação sem passar pela revisão, critério diferente por sujeito escondido em consulta, correção sobrescrevendo histórico e extração futura impossível sem reescrever. Também reprova nos gates do produto, porque nada no código impediria publicar sem fonte ou tratar cobertura parcial como completa. A economia de não desenhar fronteira é falsa para um sistema cuja razão de existir é auditoria.

### Separar só a ingestão como serviço próprio, com API e banco dela

Rejeitada como serviço; adotada como processo. A ingestão é mesmo a parte com perfil mais diferente: roda em janela, consome fonte externa instável, processa volume em lote e não pode competir com a leitura pública. Isso justifica processo worker separado, com limite de recurso e horário próprios, desde o primeiro recorte. Não justifica, agora, serviço autônomo com interface de rede, deploy independente e dados próprios: a fronteira entre ingestão, catálogo e normalizado é exatamente onde a proveniência precisa de chave estrangeira e transação, e cortá-la com rede trocaria integridade verificável por reconciliação manual. Se o volume ou a janela apertarem, o primeiro passo é escalar o processo worker; serviço próprio só com gatilho e nova ADR.

### Funções soltas por endpoint como arquitetura principal

Rejeitada como arquitetura, sem prejuízo do estado atual. O site de hoje usa funções serverless e isso serve para o que ele é. Como desenho do sistema inteiro, função por endpoint espalha regra de domínio por handlers, enfraquece transação e teste de fronteira e torna o caminho de publicação difícil de auditar de ponta a ponta. Função serverless pode continuar existindo como forma de hospedar um papel de processo, se a hospedagem assim decidir; o que se rejeita é ela definir a fronteira dos módulos.

## Consequências

Positivas:

- Custo operacional compatível com equipe de uma pessoa: um sistema para implantar, configurar, observar e recuperar, sem matriz de compatibilidade entre serviços.
- Transação local onde a auditoria pede atomicidade: coleta e registro de proveniência, validação e quarentena, aprovação e projeção pública fecham ou falham juntas.
- Refatoração de fronteira barata enquanto os domínios são poucos: mover responsabilidade entre módulos é mudança de código com teste, não migração entre serviços.
- Critério igual verificável num lugar só: vocabulário, classificação e regra de publicação únicos para todos os sujeitos, sem risco de dois serviços divergirem.
- Caminho de saída preservado: módulo com interface pública, tabela com dono e dependência acíclica é extraível depois; monólito sem fronteira não seria.

Negativas e custos assumidos:

- Escala é do conjunto: pico de ingestão ou de um domínio pesado pede recurso para o processo inteiro ou separação de papel bem feita, não escala fina por módulo. O worker separado mitiga, não elimina.
- Raio de falha maior: defeito grave num módulo pode derrubar a API inteira. Leitura do já publicado precisa de proteção própria para não cair junto, e isso é requisito, não enfeite.
- Disciplina de fronteira custa desde o primeiro dia: interface pública, dono de tabela e teste de arquitetura são trabalho antes de qualquer tela nova, e a tentação de atalho volta a cada prazo.
- Duas linguagens candidatas, TypeScript na web e Python na API e no ETL, já cobram contrato entre web e API e duplicação de tipos na borda. O monólito modular não elimina esse custo; ele só evita multiplicá-lo por domínio.
- Banco compartilhado concentra contenção e risco: consulta pesada de domínio ou job mal limitado afeta os demais, e acesso mal concedido expõe camada que não devia. Limite por papel e revisão de concessão são parte do desenho, não tarefa posterior.
- Extração futura, se um gatilho disparar, terá custo real de migração de dados, interface e operação. Esta ADR assume esse custo futuro como menor do que o custo certo de operar serviços agora, e registra a aposta para ser cobrada depois.

## Gatilhos para extrair um módulo no futuro

Extração não acontece por preferência, moda ou tamanho de pasta. Acontece quando pelo menos um gatilho abaixo for medido, registrado com evidência e aprovado em nova ADR que substitua esta parte da decisão. Os limites numéricos são proposta inicial e devem ser revistos quando houver linha de base real das Etapas 0 e 1; sem medição, gatilho não dispara.

- **Escala assimétrica sustentada:** um módulo consome, por quatro semanas seguidas, mais da metade do recurso do processo que o hospeda, ou exige escala que os demais módulos não acompanham, e separar processo por papel já não resolve.
- **Janela de ingestão estourada:** a coleta e transformação de uma fonte, já com worker separado e limite próprio, não cabe na janela entre atualizações da fonte em três ciclos seguidos, atrasando publicação validada de forma visível ao leitor.
- **Contenção que degrada o principal:** consultas ou jobs de um módulo degradam a leitura pública de forma medida e repetida, por exemplo tempo de resposta da camada pública fora do objetivo definido para ela em dias distintos dentro do mesmo mês, com causa atribuída ao módulo e não à hospedagem.
- **Falha que vaza:** incidentes causados por um módulo derrubam ou bloqueiam os demais pelo menos três vezes em um trimestre, depois de aplicadas as proteções de isolamento dentro do monólito.
- **Ritmo de entrega travado:** mudanças de um módulo ficam bloqueadas por deploy, migração ou revisão de outro módulo de forma recorrente e registrada, a ponto de atrasar correção de dado publicado. Correção de erro publicado tem prioridade sobre qualquer conveniência de arquitetura.
- **Equipe e responsabilidade:** passam a existir responsáveis distintos e simultâneos por domínios diferentes, com conflito de merge e de migração recorrente e medido, e não apenas mais de uma pessoa contribuindo.
- **Isolamento exigido:** requisito legal, de segurança ou de privacidade passa a exigir credencial, rede ou residência separadas para um domínio, por exemplo dado sensível que não pode compartilhar processo nem banco com o restante. Este gatilho não espera repetição: exigência comprovada basta, com registro da fonte da exigência.
- **Tecnologia incompatível:** um domínio passa a exigir runtime, biblioteca ou modelo de execução que o processo atual não comporta sem comprometer os demais, demonstrado por tentativa registrada, não por preferência.

Antes de extrair, a nova ADR precisa mostrar: interface pública já existente e usada pelos demais módulos, tabelas do módulo com dono claro e sem escrita alheia, plano de migração e de volta, efeito na proveniência e nas transações que hoje são locais, custo operacional novo estimado com fonte e quem opera o serviço depois. Módulo que ainda escreve em tabela alheia ou é chamado por dentro não está pronto para extrair; primeiro arruma-se a fronteira dentro do monólito.

## Riscos e mitigação

- **Fronteira virar papel.** Sem verificação automática, import interno e escrita em tabela alheia voltam pelo caminho mais curto. Mitigação: regra 9 das dependências, teste de arquitetura na integração contínua e revisão que trate violação de fronteira como defeito, não como estilo.
- **Núcleo compartilhado virar depósito.** Tudo que é comum a dois módulos tenta morar no núcleo, até ele virar o monólito sem fronteira dentro do monólito. Mitigação: núcleo só com identidade, vocabulário, tempo, classificação e tipos de proveniência; regra de domínio mora no dono, e entrada nova no núcleo exige justificativa registrada.
- **Banco compartilhado como acoplamento escondido.** Módulos podem se acoplar por consulta direta e por migração coordenada mesmo com código separado. Mitigação: dono de tabela, leitura pela interface ou visão aprovada, migração revisada por impacto nos módulos leitores e proibição de chave estrangeira nova entre domínios sem registrar a dependência criada.
- **Ingestão competindo com leitura.** Job pesado no mesmo banco pode degradar a camada pública, violando o princípio de que o complementar não derruba o principal. Mitigação: worker em processo separado, limite de recurso e janela próprios, leitura pública protegida e medição de contenção alimentando os gatilhos.
- **Publicação contornada por urgência.** Correção urgente ou pedido editorial pode tentar atalho fora do módulo de publicação. Mitigação: só esse módulo tem escrita em `publico`, inclusive para correção e retirada, e o caminho rápido é tornar o fluxo dele rápido, não criar outro.
- **Critério desigual por acúmulo de exceção.** Exceções por sujeito ou por fonte, somadas, viram critério diferente sem decisão. Mitigação: exceção como dado registrado com justificativa e visibilidade na projeção, conforme a ADR 0001, e revisão periódica das exceções vigentes.
- **Crescimento sem revisão da decisão.** O monólito pode passar do ponto em que serve, por inércia, sem ninguém medir os gatilhos. Mitigação: os gatilhos entram na rotina de revisão do ciclo quando houver dado real de uso, e a ausência de medição é registrada como pendência, não como prova de que está tudo bem.
- **Segurança concentrada.** Um processo com acesso a várias camadas aumenta o estrago de uma credencial vazada ou de uma falha de autorização. Mitigação: acesso por schema e papel no mínimo necessário, web sem acesso a banco, segredo fora do banco e fora do código, e isolamento como gatilho de extração quando a sensibilidade exigir.

## O que não está decidido

Os itens abaixo não são decididos por esta ADR, nem por inferência a partir dela. Continuam na issue #8 e em especificações próprias, um por vez.

- Hospedagem e residência de dados: provedor, região, custo, limites e onde cada papel de processo roda, incluindo se a Vercel atual continua sendo a casa de alguma parte.
- Autenticação e autorização: mecanismo, provedor, papéis, sessão e recuperação de acesso, além do requisito de acesso separado por camada e por módulo.
- Busca: motor, indexação, relevância e experiência de pesquisa, incluindo a escolha entre as opções candidatas da VB-DOC-007 ou nenhuma delas.
- Preservação documental: onde artefatos capturados ficam guardados, retenção, cópias, integridade ao longo do tempo e remoção por privacidade ou ordem legal.
- Licenças: licenças de código, de dados, de mapas, de fontes e de conteúdo publicado, e condições de reuso por terceiros.
- API pública: existência, formato, versionamento, limites de uso e condições de acesso. A API interna entre web e monólito não é, por si, API pública.
- Observabilidade e recuperação: logs, métricas, alertas, backup testado, recuperação de desastre e objetivos de disponibilidade e de tempo de resposta, dos quais alguns gatilhos desta ADR dependem para serem medidos.
- Stack final além do candidato: confirmação ou troca de cada item da lista da VB-DOC-007, incluindo framework web, framework de API, cache, fila, biblioteca de mapa e de gráfico e object storage.
- Ferramenta de migração, ORM e processo de evolução do esquema físico, já pendentes desde a ADR 0001.
- Domínio público definitivo e patrocínio, que só entram quando forem pedidos e aprovados fora desta ADR.

## Revisão desta ADR

ADR aprovada não é editada em silêncio: mudança de decisão gera nova ADR que substitui esta, citando o que mudou, qual gatilho ou evidência motivou e o que acontece com os módulos afetados, no mesmo espírito do histórico sem sobrescrita que a ADR 0001 impõe aos dados. Enquanto estiver em proposta, ajustes acontecem na própria revisão da issue #8. Se nenhum gatilho disparar, esta decisão continua valendo por ausência de evidência contrária, e não por esquecimento: a revisão periódica dos gatilhos faz parte do ciclo quando houver operação real para medir.

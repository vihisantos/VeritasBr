# Requisitos de segurança, privacidade e acessibilidade

**Identificador:** a atribuir na numeração documental do projeto  
**Status:** Proposta de requisitos para as próximas entregas; não é declaração de conformidade  
**Origem:** issue #9, como critério de aceite das issues seguintes  
**Documentos relacionados:** documento fundador (VB-DOC-001), princípios institucionais (VB-DOC-002), governança (VB-DOC-003), política editorial (VB-DOC-004), política de fontes (VB-DOC-005), política de correções (VB-DOC-006), arquitetura (VB-DOC-007) e proveniência e rastreabilidade (VB-DOC-011)

## 1. Finalidade e como usar este documento

Este documento transforma em requisitos verificáveis as diretrizes de segurança, privacidade e acessibilidade já assumidas pelo VERITAS BRASIL: menor privilégio, segredos protegidos, autenticação forte para administração, logs e backups testados, proteção de dados pessoais conforme a LGPD (Lei nº 13.709/2018), presunção de inocência, direito de resposta e acessibilidade com linguagem clara.

Ele vale como critério de aceite das entregas seguintes. Toda issue ou PR que toque identidade, acesso, dados, publicação, ingestão, operação ou interface deve declarar, no corpo da PR, quais requisitos daqui se aplicam, como foram atendidos e qual evidência comprova isso (teste, captura, registro de execução, revisão). Requisito aplicável sem evidência não está cumprido.

Regras de leitura:

- **Obrigatório**: precisa estar cumprido para a entrega ser aceita, salvo exceção registrada conforme a seção 10.
- **Condicional**: obrigatório quando a condição descrita existir (por exemplo, quando houver conta administrativa, dado pessoal ou mapa interativo).
- Onde o estado atual do projeto ainda não cumpre um requisito, ele é **requisito para as próximas entregas**. Este documento não afirma que auditoria, teste de conformidade ou revisão jurídica já tenham sido feitos.
- Este documento não escolhe provedor de autenticação, hospedagem, banco, busca ou qualquer fornecedor. Essas escolhas são da issue #8 e dos ADRs dela decorrentes; aqui ficam só as propriedades que a escolha precisa satisfazer.
- Requisito não se cumpre por intenção nem por configuração presumida: cumpre-se com evidência reproduzível no ambiente real da entrega.

## 2. Menor privilégio e papéis

Papéis previstos, sem presumir pessoas nem órgãos já instalados (a governança formal ainda é proposta, VB-DOC-003): visitante público (sem conta), usuário cadastrado (quando existir), colaborador de dados/ingestão, editor/revisor, moderador (quando houver comunidade), operador de infraestrutura, administrador e auditor somente leitura. Papéis são conjuntos de permissões, não cargos; uma pessoa pode acumular papéis apenas quando a separação de funções da seção 2 não for violada.

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| SEG-PAP-01 | Obrigatório. Todo acesso a função não pública exige conta individual identificável. Conta compartilhada é proibida, inclusive para administração, publicação e infraestrutura. | Inventário de contas sem nenhuma conta compartilhada; teste mostrando que ação administrativa registra o autor individual. |
| SEG-PAP-02 | Obrigatório. Cada papel tem só as permissões necessárias à sua função, descritas em matriz de permissões versionada no repositório ou em documento referenciado. Permissão nova entra por alteração revisada da matriz, não por concessão informal. | Matriz publicada e versionada; PR que adiciona permissão altera a matriz na mesma entrega. |
| SEG-PAP-03 | Obrigatório. Separação de funções: quem ingere ou altera dado bruto não aprova sozinho a própria alteração para publicação; quem publica conteúdo sensível não é o único revisor dele; quem administra acesso não aprova o próprio acesso. | Teste ou registro de fluxo mostrando bloqueio de autoaprovação nos três casos, ou exceção registrada com prazo quando a equipe for de uma pessoa só. |
| SEG-PAP-04 | Condicional. Acesso de escrita a produção (banco, armazenamento de documentos, configuração) é temporário, com justificativa e prazo, e expira sozinho. Acesso permanente de escrita a produção só existe para contas de serviço da seção 2, item SEG-PAP-06. | Registro de concessão com prazo e expiração automática demonstrada; lista de acessos permanentes de escrita a produção vazia para pessoas. |
| SEG-PAP-05 | Obrigatório. Concessão, alteração e revogação de papel são registradas em log de auditoria (seção 5) com autor, alvo, motivo e data. Saída de colaborador revoga todos os acessos no mesmo dia. | Log com os quatro campos; procedimento de desligamento documentado e executável em um passo de conferência. |
| SEG-PAP-06 | Condicional. Contas de serviço (ingestão, jobs, integrações) têm escopo mínimo por tarefa, credencial própria e dono responsável nomeado. Coletor de uma fonte não escreve fora da área daquela fonte nem publica conteúdo. | Lista de contas de serviço com escopo e dono; teste de negação ao tentar escrita fora do escopo. |
| SEG-PAP-07 | Obrigatório. Revisão periódica de acessos: ao menos a cada trimestre, conferir contas ativas, papéis e contas de serviço, revogando o que não tiver justificativa atual. | Registro datado da revisão com resultado e revogações feitas; ausência de registro no trimestre conta como não cumprido. |
| SEG-PAP-08 | Condicional. Chaves de API pública, quando existirem, têm escopo de leitura, limite de uso e revogação individual. Nenhuma chave pública concede escrita nem acesso a dado não publicado. | Teste com chave pública tentando escrita e leitura de rascunho, ambos negados. |
| SEG-PAP-09 | Obrigatório. Ambiente de desenvolvimento e de prévia (preview) não contém dado pessoal real nem segredo de produção. Prévia de PR com dado não publicado exige autenticação. | Conferência do ambiente de prévia sem dado real; acesso anônimo à prévia negado quando houver conteúdo não publicado. |

## 3. Segredos

Segredo é qualquer credencial, token, chave privada, senha ou parâmetro cuja divulgação permita acesso indevido. Segredo não é dado de configuração comum e não segue o mesmo caminho de código ou de documentação.

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| SEG-SEC-01 | Obrigatório. Nenhum segredo em repositório, issue, PR, log, captura de tela, documento ou mensagem. Configuração no repositório usa apenas nomes de variáveis e valores de exemplo fictícios. | Varredura de segredos no repositório e no histórico da PR sem achados; arquivo de exemplo só com valores fictícios identificáveis como fictícios. |
| SEG-SEC-02 | Obrigatório. Segredos vivem em cofre ou mecanismo equivalente do ambiente de execução, com acesso por papel (seção 2) e registro de leitura quando o mecanismo permitir. A escolha do mecanismo é decisão pendente (seção 11), mas a propriedade é obrigatória desde a primeira entrega que use segredo. | Lista de segredos por nome (sem valor), dono e finalidade; demonstração de que papel sem necessidade não lê o segredo. |
| SEG-SEC-03 | Condicional. Cada segredo tem escopo mínimo e, quando o provedor permitir, prazo de validade. Segredo de leitura não serve para escrita; segredo de uma fonte ou serviço não abre outro. | Teste de negação fora do escopo para ao menos um segredo de cada serviço usado. |
| SEG-SEC-04 | Obrigatório. Rotação: segredo é trocado ao sair colaborador com acesso a ele, ao suspeitar de vazamento e periodicamente conforme prazo definido por tipo de segredo. Troca não exige alteração de código. | Procedimento de rotação documentado por tipo; registro da última rotação de cada segredo, sem o valor. |
| SEG-SEC-05 | Obrigatório. Vazamento presumido trata o segredo como comprometido: revogar primeiro, investigar depois. Apagar o segredo de um commit não resolve, porque histórico e cópias permanecem. | Procedimento de incidente (seção 5, item SEG-LOG-07) cobre revogação imediata; nenhum fechamento de incidente por simples remoção do texto. |
| SEG-SEC-06 | Condicional. Criptografia em trânsito em toda comunicação externa e interna entre serviços; criptografia em repouso para banco, documentos preservados e backups, com chaves separadas dos dados que protegem. | Conferência dos endpoints sem texto claro; descrição de onde ficam as chaves, separadas dos dados. |

## 4. Autenticação forte para administração

Vale para qualquer função administrativa, editorial de publicação, de moderação ou de infraestrutura, qualquer que seja o provedor escolhido na issue #8. Usuário público de leitura não precisa de conta para consultar conteúdo publicado.

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| SEG-AUT-01 | Condicional. Conta com papel administrativo, editorial ou de infraestrutura exige segundo fator (MFA) ativo antes do primeiro uso do papel. Sem segundo fator, o papel não é exercido. | Teste com conta administrativa sem segundo fator: acesso à função negado. |
| SEG-AUT-02 | Condicional. Preferir fator resistente a phishing (chave de segurança ou passkey) para administração; código temporário por aplicativo autenticador é o mínimo aceitável. Código por SMS ou e-mail, sozinho, não basta para administração. | Lista de métodos habilitados por papel mostrando o mínimo acima; método fraco desabilitado para papéis privilegiados. |
| SEG-AUT-03 | Condicional. Ação crítica exige confirmação reforçada recente (step-up): conceder papel, revogar acesso, publicar ou restringir conteúdo sensível, alterar segredo, restaurar backup, exportar dado pessoal. | Teste executando ação crítica com sessão antiga: sistema pede nova confirmação antes de concluir. |
| SEG-AUT-04 | Condicional. Sessão privilegiada tem prazo curto e expira por inatividade; encerrar sessão em um dispositivo é possível e revogar todas as sessões de uma conta é possível em incidente. | Configuração de prazos registrada; teste de revogação total de sessões com efeito imediato. |
| SEG-AUT-05 | Condicional. Recuperação de conta privilegiada não pode ser mais fraca que o acesso normal: redefinir senha não dispensa o segundo fator, e perda do segundo fator segue procedimento com verificação de identidade e registro em log. | Teste de recuperação sem segundo fator negado; procedimento de perda documentado com registro exigido. |
| SEG-AUT-06 | Condicional. Tentativas repetidas de acesso sofrem limitação progressiva e geram alerta (seção 5), sem revelar se a conta existe ou qual fator falhou. | Teste de tentativas repetidas com limitação e alerta; mensagens de erro genéricas conferidas. |
| SEG-AUT-07 | Condicional. Senhas, quando existirem, seguem recomendação vigente de comprimento e bloqueio de senhas vazadas ou triviais, sem exigência de troca periódica arbitrária. Autenticação acessível é requisito da seção 8, item ACE-INT-08. | Política de senha registrada; teste com senha trivial ou conhecida sendo recusada. |

## 5. Logs e auditoria sem dado pessoal desnecessário

Log existe para reconstruir o que aconteceu, responder a incidente e auditar alterações relevantes (princípio já assumido em VB-DOC-002 e na proveniência, VB-DOC-011). Log não é instrumento de vigilância de visitante nem depósito de dado pessoal.

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| SEG-LOG-01 | Condicional. Eventos de auditoria mínimos: concessão e revogação de papel, acesso privilegiado, publicação, correção e restrição de conteúdo, alteração de segredo, exportação de dados, restauração de backup, decisão sobre contestação e direito de resposta. | Cada evento gerado em teste aparece no log com autor, ação, alvo, resultado e data/hora em UTC. |
| SEG-LOG-02 | Obrigatório. Log de auditoria é somente acréscimo para quem opera o sistema: papel comum não edita nem apaga registro. Correção de registro se faz por novo registro que referencia o anterior. | Teste de edição e de exclusão de log com papel operacional, ambos negados. |
| SEG-LOG-03 | Obrigatório. Log não contém segredo, senha, token, conteúdo integral de documento sensível nem dado pessoal além do necessário para identificar autor e alvo. Identificador interno substitui nome, e-mail e documento sempre que bastar. | Amostra de logs conferida sem segredo e sem dado pessoal desnecessário; regra de redação documentada. |
| SEG-LOG-04 | Condicional. Log de acesso e de erro tem retenção definida e curta em relação ao log de auditoria, com descarte automático ao fim do prazo. Prazo de cada tipo é decisão pendente (seção 11), mas nenhum log é retido por tempo indeterminado sem justificativa registrada. | Configuração de retenção por tipo com descarte automático demonstrado em ambiente de teste. |
| SEG-LOG-05 | Obrigatório. Acesso a log segue menor privilégio: quem opera não lê log de auditoria das próprias ações críticas sem papel de auditoria; leitura de log também é registrada. | Teste de leitura negada para papel operacional; leitura permitida gera registro próprio. |
| SEG-LOG-06 | Condicional. Alertas para eventos críticos: concessão de papel administrativo, repetição de falha de autenticação privilegiada, exportação de dado pessoal, falha de backup e de restauração. Alerta tem destinatário responsável nomeado. | Disparo de teste de cada alerta chegando ao responsável registrado. |
| SEG-LOG-07 | Obrigatório. Procedimento de resposta a incidente documentado antes de operar dado pessoal ou conta privilegiada: conter, revogar credencial, preservar evidência, avaliar dado pessoal afetado, comunicar conforme seção 7 e registrar lições. | Procedimento publicado no repositório ou documento referenciado, com responsáveis por etapa. |
| SEG-LOG-08 | Condicional. Falha de log ou de alerta não passa despercebida: ausência inesperada de registros gera aviso, e falha de componente complementar não derruba a publicação de conteúdo já validado. | Teste interrompendo a geração de log em ambiente de teste gera aviso; página publicada continua acessível. |

## 6. Backup e restauração testada

Backup que nunca foi restaurado é hipótese, não backup. Vale para banco de dados, documentos e evidências preservadas, configuração e segredos (estes, no cofre, com recuperação própria).

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| SEG-BKP-01 | Condicional. Todo dado cuja perda impeça reconstruir o publicado (banco, artefatos capturados, evidências, histórico de correções) tem backup automático com frequência e retenção definidas. Objetivos de perda máxima aceitável (RPO) e de tempo máximo de retorno (RTO) são decisão pendente (seção 11) e precisam estar definidos antes de operar em produção com dado insubstituível. | Agendamento ativo com registro de execuções; RPO e RTO registrados ou pendência explícita bloqueando a operação descrita. |
| SEG-BKP-02 | Condicional. Ao menos uma cópia fica separada do ambiente principal, de modo que comprometimento ou exclusão no ambiente principal não apague todas as cópias. Cópia é criptografada e seu acesso segue menor privilégio. | Descrição das cópias e de onde ficam; teste mostrando que papel operacional do ambiente principal não apaga a cópia separada. |
| SEG-BKP-03 | Condicional. Restauração é testada periodicamente em ambiente isolado, com registro datado do resultado, do tempo gasto e de conferência de integridade (contagem de registros e hash de amostras, conforme VB-DOC-011). Periodicidade mínima: trimestral, e a cada mudança relevante de esquema ou de provedor. | Registro do último teste de restauração dentro do prazo, com tempo e conferência; teste vencido conta como não cumprido. |
| SEG-BKP-04 | Condicional. Falha de backup gera alerta (SEG-LOG-06) e é tratada como incidente operacional até haver cópia íntegra nova. | Falha simulada gera alerta; registro de tratamento até a cópia íntegra. |
| SEG-BKP-05 | Condicional. Exclusão ou restrição de dado pessoal por obrigação legal ou direito do titular (seção 7) alcança também as cópias em backup no ciclo de retenção, ou o dado restaurado volta a ser excluído antes de qualquer uso. Restaurar não ressuscita dado que devia estar excluído. | Procedimento documentado e exercitado no teste de restauração com um registro marcado para exclusão. |
| SEG-BKP-06 | Condicional. Restauração em produção exige papel privilegiado com confirmação reforçada (SEG-AUT-03) e registro em log de auditoria com motivo. | Teste de restauração sem confirmação reforçada negado; restauração executada consta no log. |

## 7. LGPD, dado pessoal e direitos das pessoas

O VERITAS trata dado pessoal mesmo quando ele vem de fonte oficial pública: disponibilidade pública não é autorização irrestrita de republicação (VB-DOC-001, seção 8; VB-DOC-005). Esta seção fixa requisitos de desenho e de processo; não substitui assessoria jurídica, e nenhuma conformidade com a LGPD é aqui declarada como já alcançada.

### 7.1 Inventário, finalidade e base legal

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| PRI-LGP-01 | Obrigatório. Toda categoria de dado pessoal tratada consta de inventário de tratamentos versionado: finalidade, categorias de titulares, dados, fonte, base legal, retenção, quem acessa e com quem é compartilhado. Categoria fora do inventário não entra em produção. | Inventário publicado internamente e atualizado na mesma PR que introduz dado pessoal novo. |
| PRI-LGP-02 | Obrigatório. Cada finalidade tem base legal identificada entre as hipóteses do art. 7º da LGPD (e do art. 11, para dado sensível), registrada no inventário com justificativa curta. "Está público" não é base legal. | Inventário com base legal e justificativa por finalidade; revisão jurídica registrada quando a base for legítimo interesse ou dado sensível. |
| PRI-LGP-03 | Condicional. Legítimo interesse só é usado com avaliação de balanceamento registrada (finalidade, necessidade, expectativa do titular, salvaguardas) e canal de oposição funcionando. | Avaliação arquivada por finalidade que use essa base; oposição recebida gera registro e decisão. |
| PRI-LGP-04 | Obrigatório. Dado pessoal manifestamente público ou tornado público pelo titular continua sujeito a finalidade, boa-fé e necessidade: republicar só o que serve ao interesse público documentado, sem montar dossiê de vida privada a partir de fragmentos públicos. | Ficha da fonte ou do conjunto registra finalidade e recorte republicado; revisão editorial confere o recorte antes de publicar. |
| PRI-LGP-05 | Condicional. Se alguma frente alegar hipótese de não incidência da LGPD (por exemplo, finalidade exclusivamente jornalística, art. 4º), isso é decisão jurídica registrada caso a caso, nunca presumida pela equipe técnica, e os requisitos desta seção continuam valendo como padrão interno. | Decisão jurídica arquivada quando alegada; sem decisão, vale o padrão integral desta seção. |
| PRI-LGP-06 | Condicional. Operadores e fornecedores que tratam dado pessoal por conta do projeto (hospedagem, autenticação, busca, e-mail) constam do inventário com papel, país de tratamento e garantias contratuais ou termos aplicáveis. Transferência internacional, se houver, tem hipótese do art. 33 identificada. A escolha de fornecedores é da issue #8; o registro é obrigatório quando ela for feita. | Inventário completo por fornecedor antes de o dado pessoal fluir para ele. |
| PRI-LGP-07 | Condicional. Relatório de impacto à proteção de dados (RIPD) é elaborado antes de tratamento de alto risco: dado sensível em escala, cruzamento que monte perfil de pessoas, comunidade com conteúdo de usuários ou qualquer tratamento que a avaliação inicial classifique como alto risco. | RIPD arquivado ou avaliação inicial registrada concluindo por risco não alto, com responsável e data. |
| PRI-LGP-08 | Obrigatório. Encarregado pelo tratamento de dados pessoais (DPO) e canal público de contato são definidos antes de tratar dado pessoal de usuário cadastrado ou de receber pedidos de titulares em rotina. Enquanto não houver definição, a pendência fica registrada e nenhum dado de usuário é coletado. | Nome ou função e canal publicados, ou pendência explícita com coleta de dado de usuário bloqueada. |

### 7.2 Minimização e recorte por tipo de pessoa

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| PRI-MIN-01 | Obrigatório. Coletar, armazenar e exibir só o necessário à finalidade registrada. Campo sem finalidade no inventário não é coletado; se vier na fonte, é descartado ou mascarado na ingestão. | Esquema de dados conferido contra o inventário; teste de ingestão descartando ou mascarando campo fora do recorte. |
| PRI-MIN-02 | Obrigatório. Identificadores diretos de pessoa física (CPF, RG, título de eleitor, endereço residencial, telefone e e-mail pessoais, dados bancários) não são publicados. Quando um identificador for indispensável para distinguir homônimos em contexto público, usa-se forma mascarada ou parcial, com justificativa registrada. | Varredura do conteúdo publicado sem identificador direto; exceções mascaradas com justificativa na ficha do conjunto. |
| PRI-MIN-03 | Obrigatório. Agente público no exercício da função: nome, cargo, órgão, mandato, remuneração e atos oficiais são publicáveis quando pertinentes à fiscalização, com fonte e período. A vida privada do mesmo agente (família, saúde, endereço, patrimônio sem relação com a função, rotina) não é objeto da plataforma. | Página de agente conferida: só dados da função e atos oficiais; dado privado ausente ou removido com registro. |
| PRI-MIN-04 | Obrigatório. Particular mencionado em ato público (sócio de fornecedor, beneficiário de programa, testemunha, servidor sem função de decisão, familiar de agente) recebe exposição mínima: só o necessário para entender o ato, sem enriquecer perfil com dados de outras fontes. | Revisão editorial registrada para conjuntos com particulares; perfil de particular inexistente como página própria, salvo interesse público justificado e revisado. |
| PRI-MIN-05 | Obrigatório. Dado sensível (art. 5º, II, da LGPD: saúde, religião, opinião política fora do exercício público de mandato, filiação partidária ou sindical de particular, origem racial, vida sexual, biometria, genética) não é coletado nem publicado, salvo hipótese do art. 11 registrada com revisão jurídica e editorial. Partido e votação de parlamentar no mandato são ato público, não dado sensível de particular. | Inventário sem dado sensível ou com hipótese registrada; varredura de conjuntos publicados sem os campos vedados. |
| PRI-MIN-06 | Obrigatório. Crianças e adolescentes, vítimas de crime e pessoas em situação de vulnerabilidade não são identificadas em conteúdo publicado, mesmo que a fonte oficial as nomeie, salvo obrigação legal e revisão jurídica registrada. Segredo de justiça é respeitado: conteúdo sob segredo não é republicado nem confirmado. | Revisão editorial com item específico para esses casos; nenhum registro publicado identificando essas pessoas sem a revisão registrada. |
| PRI-MIN-07 | Condicional. Estatística e indicador são publicados de forma agregada sempre que a finalidade permitir. Grupo pequeno o bastante para identificar pessoa é suprimido ou agregado a grupo maior, com a supressão indicada sem revelar o valor. Valor ausente nunca é estimado nem preenchido. | Regra de supressão documentada e aplicada em teste; célula suprimida exibida como suprimida, nunca como zero. |
| PRI-MIN-08 | Condicional. Cruzamento de bases que crie perfil novo de pessoa (renda, localização, relações, comportamento) exige finalidade e base legal próprias no inventário e avaliação de risco (PRI-LGP-07). Cruzar só porque é tecnicamente possível é proibido. | Cruzamento em produção consta do inventário com finalidade própria; sem registro, não é executado. |

### 7.3 Presunção de inocência, contestação e direito de resposta

Estes requisitos operacionalizam VB-DOC-004 (processos e acusações) e VB-DOC-006 (correções e direito de resposta) como critério de aceite técnico e editorial.

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| PRI-INO-01 | Obrigatório. Investigação, indiciamento, denúncia e processo em curso nunca são apresentados como culpa. Todo registro desse tipo exibe a etapa processual precisa, o tribunal ou órgão, a data da informação e a fonte, com os mesmos critérios para todos os partidos e governos. | Amostra de registros conferida com etapa, órgão, data e fonte; nenhum texto afirmando culpa antes de decisão definitiva. |
| PRI-INO-02 | Obrigatório. Fato, alegação, análise e opinião são rotulados e visualmente distinguíveis, e a força da afirmação não excede a evidência (VB-DOC-011). Título e resumo não afirmam mais que o corpo sustenta. | Rótulo presente em cada conteúdo; revisão editorial confere título e resumo contra a evidência antes de publicar. |
| PRI-INO-03 | Obrigatório. Atualização de situação processual (recurso, reforma, absolvição, arquivamento, anulação) entra no registro com a mesma visibilidade da informação original e sem apagar o histórico, salvo restrição legal registrada. Registro desatualizado conhecido é marcado como pendente de atualização. | Histórico do registro mostra a atualização datada; busca e página exibem a situação mais recente primeiro. |
| PRI-INO-04 | Obrigatório. Canal público e acessível de contestação e direito de resposta, sem exigir conta, com protocolo de recebimento, prazo de resposta publicado e decisão fundamentada ao solicitante, conforme o fluxo de VB-DOC-006. | Canal no ar e testado de ponta a ponta; protocolo e prazo exibidos antes do envio do pedido. |
| PRI-INO-05 | Condicional. Resposta de pessoa ou instituição mencionada, quando pertinente, é vinculada ao conteúdo original com contexto e data, sem que a plataforma adote a versão apresentada. Pedido de remoção segue os níveis de VB-DOC-006: correção, atualização, esclarecimento, retificação ou, excepcionalmente, restrição fundamentada. | Conteúdo com resposta vinculada exibindo data e contexto; decisão de cada pedido registrada com nível aplicado. |
| PRI-INO-06 | Obrigatório. Dado pessoal de solicitante de contestação não é publicado nem usado para outra finalidade; acesso ao pedido segue menor privilégio e retenção definida. | Pedido conferido fora do conteúdo público; acesso restrito aos papéis de revisão. |

### 7.4 Direitos do titular, retenção e incidentes

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| PRI-DIR-01 | Condicional. Direitos do art. 18 da LGPD (confirmação, acesso, correção, anonimização, bloqueio, eliminação quando cabível, portabilidade, informação sobre compartilhamento, revogação de consentimento) têm canal, responsável e prazo interno publicados, compatíveis com os prazos regulamentares vigentes. | Canal e prazos publicados; pedido de teste respondido dentro do prazo com registro. |
| PRI-DIR-02 | Condicional. Identidade de quem pede é verificada de forma proporcional, sem coletar dado novo desnecessário para atender ao pedido. Negativa de pedido é fundamentada e registrada, inclusive quando prevalecer obrigação de preservação de registro público ou liberdade de informação, com revisão jurídica nos casos sensíveis. | Procedimento documentado; negativas de teste fundamentadas e registradas. |
| PRI-DIR-03 | Obrigatório. Cada categoria do inventário tem prazo de retenção e destino ao fim dele (eliminação, anonimização ou arquivamento histórico justificado). Retenção indeterminada sem justificativa é proibida, inclusive para log (SEG-LOG-04) e pedido de contestação. | Inventário com retenção e destino por categoria; descarte automático ou rotina datada demonstrada. |
| PRI-DIR-04 | Condicional. Incidente de segurança com dado pessoal segue o procedimento de SEG-LOG-07 e avalia comunicação à ANPD e aos titulares nos prazos regulamentares vigentes, com registro da decisão mesmo quando concluir por não comunicar. | Procedimento cita a avaliação de comunicação; exercício simulado gera registro de decisão datado. |
| PRI-DIR-05 | Condicional. Consentimento, quando for a base legal (por exemplo, comunidade futura ou boletim), é específico, destacado e revogável com a mesma facilidade da concessão, sem condicionar leitura de conteúdo público a cadastro ou consentimento. | Fluxo de concessão e revogação testados; conteúdo público acessível sem conta. |
| PRI-DIR-06 | Condicional. Comunidade futura (rede social prevista na arquitetura) só entra com desenho próprio de privacidade aprovado antes do lançamento: identidade, consentimentos, moderação, denúncias, retenção e separação total das ferramentas editoriais e de dados internos. | Documento de desenho aprovado antes de qualquer código de comunidade em produção. |

## 8. Acessibilidade WCAG 2.2 AA e linguagem clara

Meta: conformidade com WCAG 2.2 nível AA nas páginas e fluxos públicos e administrativos. É requisito para as próximas entregas: nenhuma conformidade é aqui declarada como já alcançada, e a conferência atual foi leitura de código e de conteúdo, não auditoria de acessibilidade. Âncoras no estado atual, lidas em `index.html` e `styles.css`: o explorador territorial é um mapa interativo cuja informação de município aparece em tooltip acionado por passar o mouse (hover) e por toque, com instrução textual centrada no cursor ("passe o mouse"); o tooltip já usa `role="status"` e `aria-live="polite"` e o contêiner do mapa tem `aria-label`, mas não há, na página inicial, busca ou lista equivalente para chegar a um município sem o mapa; há textos muito pequenos (7 a 9px) e cores de apoio de baixo contraste aparente sobre fundo escuro; não há estilos de foco visível definidos nem regra de movimento reduzido, e o canvas do mapa recebe `outline: none`. Cada um desses pontos vira requisito abaixo.

### 8.1 Percepção e apresentação

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| ACE-PER-01 | Obrigatório. Contraste mínimo AA: 4,5:1 para texto comum, 3:1 para texto grande e para componentes de interface e objetos gráficos essenciais. Texto pequeno de apoio (rodapé, atribuição, legenda, status do mapa) cumpre o mesmo mínimo; tamanho não dispensa contraste. | Medição registrada dos pares de cor usados, incluindo textos de apoio; nenhum par abaixo do mínimo. |
| ACE-PER-02 | Obrigatório. Informação nunca depende só de cor, só de posição ou só de ícone sem rótulo. Estado selecionado, erro, sucesso e categoria de dado têm também texto ou forma distinguível. | Conferência de cada estado sem cor (escala de cinza) mantendo a distinção; ícones funcionais com rótulo acessível. |
| ACE-PER-03 | Obrigatório. Conteúdo funciona com zoom de 200% e reflui sem rolagem horizontal nem perda de conteúdo a 320px de largura CSS (equivalente a 400% em tela comum), salvo mapa e tabela larga, que têm alternativa da seção 8.3. | Teste registrado a 200% e a 320px nas páginas principais sem perda nem sobreposição. |
| ACE-PER-04 | Obrigatório. Espaçamento de texto ajustável pelo usuário não quebra o layout nem corta conteúdo. Tamanho de fonte base legível: texto corrido e de interface não usa corpo abaixo do equivalente a 12px, e instrução essencial nunca é o menor texto da tela. | Teste com espaçamento aumentado sem corte; inventário de tamanhos sem texto essencial abaixo do piso. |
| ACE-PER-05 | Condicional. Imagem informativa tem texto alternativo que transmite a informação; imagem decorativa é ignorada por tecnologia assistiva. Gráfico tem título, descrição do achado principal e tabela de dados equivalente acessível. | Leitor de tela anuncia alternativa e tabela; gráfico sem tabela equivalente não é publicado. |
| ACE-PER-06 | Condicional. Documento publicado para leitura (PDF ou similar) é acessível: texto selecionável, ordem de leitura, títulos marcados e alternativa para tabelas e imagens, ou vem acompanhado de versão HTML equivalente. Documento-fonte preservado como evidência mantém o original e ganha versão acessível quando for apresentado ao público. | Conferência do documento com leitor de tela ou verificador, registrada; original preservado sem alteração. |

### 8.2 Operação: teclado, toque, foco e movimento

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| ACE-OPE-01 | Obrigatório. Toda função operável por mouse ou toque é operável por teclado, em ordem lógica, sem armadilha de foco. Atalho de teclado de caractere único, se existir, pode ser desligado ou remapeado. | Percurso completo só com teclado nas páginas principais registrado, sem ponto inacessível. |
| ACE-OPE-02 | Obrigatório. Foco de teclado sempre visível, com contraste mínimo de 3:1 contra o fundo e sem ser escondido por elemento fixo ou sobreposto (WCAG 2.4.7 e 2.4.11). Remover contorno de foco sem substituto visível é proibido, inclusive no canvas do mapa e em campos de busca. | Capturas do foco em cada elemento interativo principal; nenhum elemento focável sem indicador visível. |
| ACE-OPE-03 | Obrigatório. Alvo de toque e clique com no mínimo 24 por 24px CSS ou espaçamento equivalente (WCAG 2.5.8); ação principal e navegação miram 44px sempre que o layout permitir. | Medição dos alvos principais registrada; alvo abaixo do mínimo corrigido ou espaçado. |
| ACE-OPE-04 | Obrigatório. Nenhuma função exige arrastar, gesto complexo ou caminho preciso sem alternativa simples de toque ou clique (WCAG 2.5.7). Mover e ampliar o mapa têm botões equivalentes. | Ampliar, reduzir e recentralizar o mapa só com botões, registrado em teste. |
| ACE-OPE-05 | Obrigatório. Conteúdo que aparece ao passar o mouse ou ao focar (tooltip do mapa incluído) é dispensável sem mover o ponteiro, pode ser alcançado pelo ponteiro sem sumir e permanece até ser dispensado ou deixar de ser válido (WCAG 1.4.13). | Teste do tooltip nos três comportamentos, com mouse e com foco de teclado. |
| ACE-OPE-06 | Obrigatório. Animação e movimento respeitam a preferência de movimento reduzido do sistema; zoom automático que segue o cursor, rolagem suave e transições são desligados ou reduzidos nessa preferência, e movimento essencial tem pausa. Nenhum conteúdo pisca acima dos limites de segurança. | Teste com movimento reduzido ativo: mapa não amplia sozinho seguindo o cursor e página não rola suavemente. |
| ACE-OPE-07 | Obrigatório. Tempo limite, quando existir (sessão, código de verificação), avisa antes de expirar e permite estender, salvo exceção de segurança registrada. | Fluxo com prazo testado exibindo aviso e extensão funcionando. |

### 8.3 Mapa e visualizações: alternativa não visual e não dependente de hover

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| ACE-MAP-01 | Condicional. Todo dado alcançável pelo mapa é alcançável sem o mapa: busca por nome e lista ou tabela navegável de unidades da federação e municípios levam à mesma página e aos mesmos dados do clique no mapa. O mapa é um caminho, nunca o único. | Chegar a um município escolhido só pela busca e só pela lista, registrado em teste com teclado e com leitor de tela. |
| ACE-MAP-02 | Condicional. Informação do tooltip (nome, população, território e demais campos) aparece também em texto estável na página ao selecionar o município por qualquer meio, sem depender de hover nem de toque prolongado. Toque simples seleciona e mostra a informação; segundo toque ou botão abre o perfil, com instrução textual disso. | Seleção por toque, por teclado e pela lista exibindo o mesmo bloco de texto estável. |
| ACE-MAP-03 | Condicional. Seleção no mapa por teclado: o mapa focável permite navegar entre municípios ou, no mínimo, a alternativa da ACE-MAP-01 é alcançável por teclado na mesma tela, antes ou logo depois do mapa na ordem de foco, com instrução visível. Instrução da página não presume mouse: texto como "passe o mouse" vem acompanhado da alternativa por toque, teclado e busca. | Percurso de teclado até um município sem mouse; instrução da tela citando as alternativas. |
| ACE-MAP-04 | Condicional. Mudança de seleção anunciada a leitor de tela de forma contida: anúncio só da seleção confirmada, sem despejar cada município sobrevoado pelo cursor. Região ao vivo existente no tooltip é mantida com esse comportamento e sem interromper a leitura. | Teste com leitor de tela: sobrevoar não anuncia em sequência; selecionar anuncia nome e dado principal uma vez. |
| ACE-MAP-05 | Condicional. Sem JavaScript, sem WebGL ou com falha ao carregar a malha territorial, a página mantém busca, lista e conteúdo textual acessíveis e explica a falha em linguagem clara, sem tela vazia nem erro técnico cru. Falha do mapa não derruba o restante da página. | Teste com mapa bloqueado: busca e lista funcionam e mensagem clara é exibida. |
| ACE-MAP-06 | Condicional. Coroplético e legenda: escala de cor acompanhada de valores numéricos na tabela equivalente (ACE-PER-05), legenda com rótulos textuais e padrão ou contorno distinguível além da cor para categorias essenciais. | Tabela equivalente com os valores da escala; legenda legível em escala de cinza. |

### 8.4 Compreensão, formulários e linguagem clara

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| ACE-INT-01 | Obrigatório. Idioma da página declarado (`lang="pt-BR"`) e trechos em outro idioma marcados. Título de página descritivo e único; cabeçalhos em hierarquia sem salto que quebre a estrutura. | Conferência de código e de árvore de acessibilidade das páginas principais. |
| ACE-INT-02 | Obrigatório. Link e botão dizem o destino ou a ação fora de contexto: nada de "clique aqui" ou "saiba mais" isolado. Navegação consistente entre páginas e identificação consistente do mesmo componente. | Lista de links e botões das páginas principais revisada sem rótulo genérico isolado. |
| ACE-INT-03 | Condicional. Formulário com rótulo visível associado a cada campo, instrução antes do campo, erro identificado em texto junto ao campo e resumo de erros focável, sem depender só de cor. Dado já informado não é pedido de novo no mesmo fluxo (WCAG 3.3.7). | Envio com erro testado com teclado e leitor de tela; campos rotulados conferidos. |
| ACE-INT-04 | Obrigatório. Linguagem clara em todo texto público: frases curtas, voz ativa, termo técnico explicado na primeira ocorrência e sigla expandida, número com unidade e período, e glossário para termos recorrentes (empenho, liquidação, mandato, etapa processual). Simplificação jurídica indica que não substitui o texto legal. | Revisão editorial com lista de conferência de linguagem clara registrada por página ou conjunto novo. |
| ACE-INT-05 | Obrigatório. Cobertura e limitação ditas com clareza na própria tela: o que o dado cobre, de quando é, o que falta e o que não pode ser concluído. Cobertura parcial nunca é apresentada como completa; ausência de dado aparece como ausência, nunca como zero nem como estimativa. | Tela de dado conferida exibindo cobertura, período, fonte e limitação junto ao número. |
| ACE-INT-06 | Condicional. Ajuda consistente: canal de contato, contestação e direito de resposta (PRI-INO-04) alcançável do mesmo lugar em todas as páginas, em linguagem clara e sem exigir conta. | Conferência nas páginas principais do acesso ao canal no mesmo lugar. |
| ACE-INT-07 | Obrigatório. Mensagem de erro e de estado em linguagem clara, dizendo o que aconteceu e o que a pessoa pode fazer, sem código técnico cru nem culpa ao usuário. | Erros principais revisados e testados, incluindo falha do mapa (ACE-MAP-05). |
| ACE-INT-08 | Condicional. Autenticação acessível (WCAG 3.3.8): entrar não exige teste cognitivo como transcrever código de imagem ou resolver quebra-cabeça; colar código, gerenciador de senhas e passkey funcionam, e alternativa existe quando houver verificação anti-robô. | Fluxo de entrada testado com colagem e gerenciador de senhas; nenhum bloqueio cognitivo sem alternativa. |
| ACE-INT-09 | Condicional. Conteúdo de usuário, quando existir, nasce com os mesmos requisitos: editor que produz marcação acessível, alternativa obrigatória para imagem enviada e moderação que não apaga recurso de acessibilidade. | Publicação de teste com imagem sem alternativa bloqueada ou sinalizada antes de publicar. |

### 8.5 Robustez e verificação de acessibilidade

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| ACE-ROB-01 | Obrigatório. Nome, função e valor de cada componente expostos corretamente a tecnologia assistiva; componente customizado só quando o elemento nativo não bastar, seguindo padrão reconhecido. Mensagem de estado usa região ao vivo sem roubar foco. | Árvore de acessibilidade conferida nos componentes principais; estados anunciados sem mudança de foco indevida. |
| ACE-ROB-02 | Obrigatório. Verificação de acessibilidade em camadas antes de publicar mudança de interface: checagem automatizada, percurso só com teclado, teste com leitor de tela e conferência de contraste e zoom. Ferramenta automatizada sozinha não aprova entrega. | Registro da verificação em camadas anexado à PR que muda interface, com achados e correções. |
| ACE-ROB-03 | Condicional. Teste com pessoas com deficiência é buscado antes de declarar qualquer nível de conformidade e ao lançar fluxo principal novo; enquanto não houver, a comunicação pública diz apenas a meta (WCAG 2.2 AA) e o estado do trabalho, sem selo nem declaração de conformidade. | Comunicação pública conferida sem declaração indevida; registro de testes com usuários quando existirem. |
| ACE-ROB-04 | Obrigatório. Declaração de acessibilidade pública, quando publicada, informa meta, limitações conhecidas, data da última avaliação e canal para relatar barreira, com prazo de resposta. Limitação conhecida sem alternativa é tratada como defeito priorizado, não como nota de rodapé permanente. | Declaração publicada com os quatro itens ou ausência assumida como pendência; relatos de barreira com registro e prazo. |

## 9. Segurança de aplicação e de dados publicados

| ID | Requisito | Critério de aceite verificável |
|---|---|---|
| SEG-APL-01 | Obrigatório. Entrada externa (formulário, parâmetro, arquivo de fonte, conteúdo de usuário) é validada e tratada como não confiável; saída é escapada conforme o contexto. Arquivo de fonte não é executado. | Testes de entrada maliciosa representativa sem efeito indevido; coletor trata arquivo como dado. |
| SEG-APL-02 | Obrigatório. Dependências com versão fixada, revisão de vulnerabilidade conhecida antes de publicar e atualização registrada. Componente sem manutenção ativa não entra sem justificativa. | Lista de dependências conferida na PR; vulnerabilidade crítica conhecida sem correção bloqueia a publicação ou vira exceção da seção 10. |
| SEG-APL-03 | Condicional. Coletor respeita termos, limites de requisição e controles de acesso da fonte, sem contornar autenticação nem restrição técnica (VB-DOC-011). Credencial de fonte segue a seção 3. | Ficha da fonte registra termos e limites; coletor com limitação demonstrada. |
| SEG-APL-04 | Obrigatório. Dado publicado carrega fonte, período e metodologia acessíveis a partir da própria tela ou da API, e correção posterior propaga para derivados (gráfico, API, exportação) ou marca o derivado como desatualizado. | Correção de teste refletida ou sinalizada em todos os derivados. |
| SEG-APL-05 | Condicional. API pública, quando existir, expõe só dado publicado, com limite de uso, versionamento e os mesmos rótulos de cobertura, etapa processual e limitação da interface. API não é atalho para dado mais exposto que a página. | Conferência de paridade entre API e página para um conjunto com dado sensível e um com processo em curso. |

## 10. Exceções

Exceção a requisito obrigatório só existe registrada, nunca tácita. Cada exceção contém: requisito afetado, motivo, risco aceito, medida compensatória, responsável pela decisão e prazo de validade. Exceção vencida volta a bloquear a entrega. Exceção não vale para: segredo em repositório (SEG-SEC-01), conta compartilhada (SEG-PAP-01), publicação de identificador direto de particular (PRI-MIN-02), apresentação de acusação como culpa (PRI-INO-01) e mapa como único caminho para o dado (ACE-MAP-01). Decisão editorial, jurídica ou arquitetural sensível que uma exceção envolva sobe para decisão do responsável pelo projeto, uma por vez, com justificativa, consequências e riscos.

## 11. Decisões pendentes

Nenhuma decisão abaixo é tomada neste documento. Cada uma vira ADR ou registro próprio quando for tomada, e a entrega que depender dela declara a pendência em vez de presumir a escolha.

| Tema | O que falta decidir | Onde se decide |
|---|---|---|
| Provedor de autenticação e métodos de segundo fator disponíveis | Fornecedor, passkey, recuperação e custo | Issue #8 e ADR |
| Hospedagem, residência de dados e países de tratamento | Fornecedor, região, transferência internacional | Issue #8 e ADR |
| Cofre de segredos e mecanismo de rotação | Ferramenta e prazos por tipo de segredo | Issue #8 e ADR |
| Prazos de retenção de logs por tipo | Dias de retenção de acesso, erro e auditoria | Registro operacional com revisão de privacidade |
| RPO, RTO, frequência e retenção de backup | Valores por tipo de dado | Registro operacional |
| Encarregado de dados (DPO) e canal do titular | Nome ou função, canal e prazos internos | Governança, com assessoria jurídica |
| Bases legais por finalidade e eventual hipótese de não incidência | Enquadramento de cada frente, inclusive jornalística | Revisão jurídica registrada |
| Forma jurídica do projeto e responsabilidade por conteúdo | Constituição, responsáveis e seguros | Governança (VB-DOC-003) |
| Ferramentas de verificação de acessibilidade e rotina de teste com usuários | Ferramentas, leitores de tela e recrutamento | Registro operacional |
| Política de preservação documental e licenças de reutilização | Prazos, formatos e licenças aceitas | ADR, conforme VB-DOC-007 |

## 12. Lista de conferência para PR

Copiar para o corpo da PR e preencher com evidência ou "não se aplica" justificado:

- [ ] Requisitos aplicáveis listados por identificador, com evidência de cada um
- [ ] Nenhum segredo novo em código, documento ou log; segredo novo registrado por nome e dono
- [ ] Papéis e permissões alterados refletidos na matriz; sem conta compartilhada
- [ ] Dado pessoal novo no inventário, com finalidade, base legal, retenção e recorte de minimização
- [ ] Particular, dado sensível, menor, vítima e segredo de justiça conferidos quando houver pessoa no dado
- [ ] Etapa processual e rótulo fato/alegação/análise/opinião conferidos quando houver acusação ou processo
- [ ] Log de auditoria cobre as ações novas, sem dado pessoal desnecessário
- [ ] Backup e restauração cobrem o dado novo, ou pendência registrada
- [ ] Interface verificada em camadas: automatizada, teclado, leitor de tela, contraste e zoom
- [ ] Mapa e visualização com alternativa sem hover, sem mouse e sem cor sozinha
- [ ] Linguagem clara revisada: termo explicado, sigla expandida, cobertura e limitação na tela
- [ ] Exceções registradas com prazo, ou nenhuma exceção
- [ ] Decisões pendentes da seção 11 tocadas pela entrega declaradas, sem escolha presumida

# Páginas públicas de metodologia, fontes e correções, issue #14

Corte parcial e honesto da issue #14, busca e páginas de metodologia.
Este documento registra as rotas entregues, a fonte do conteúdo e os
follow-ups nomeados. **Não fecha a #14**: a busca pública de entes
entrou em corte posterior sobre a API de entes, ver a seção própria
abaixo, e busca sobre dados ingeridos além do cadastro e o canal de
contestação continuam pendentes.

## Rotas entregues em `apps/web`

- `/metodologia`, `apps/web/src/app/metodologia/page.tsx`
- `/fontes`, `apps/web/src/app/fontes/page.tsx`
- `/correcoes`, `apps/web/src/app/correcoes/page.tsx`
- Componente compartilhado de navegação e estrutura em
  `apps/web/src/app/_components/pagina-publica.tsx`, com `aria-current`
  na rota atual, foco visível nos links e semântica `main`, `header`,
  `nav`, `section` e `footer`, um `h1` por página.
- A home (`apps/web/src/app/page.tsx`) ganhou a mesma navegação e uma
  seção ligando as três páginas. Nenhuma outra rota, layout ou estilo
  global foi tocado, e a raiz em produção segue intocada.

Metodologia e correções são páginas estáticas, sem chamada a API,
banco ou serviço externo, sem dependência nova, sem login e sem
telemetria, na mesma linha do esqueleto da Etapa 1
(`esqueleto-etapa1.md`). A página de fontes passou a consumir o
catálogo da API própria em corte posterior da issue #12, ver a seção
própria abaixo.

## Fonte do conteúdo, sem política nova

Cada página resume documentos existentes do repositório e os cita pelo
nome, com o status que eles têm hoje, inclusive quando é proposta para
revisão:

- Metodologia: documento fundador VB-DOC-001, princípios institucionais
  VB-DOC-002, política editorial VB-DOC-004, cadastro de entes
  federativos da issue #11 e ADR 0005.
- Fontes: política de fontes VB-DOC-005 e inventário de fontes oficiais
  VB-DOC-009, incluindo os links oficiais registrados no inventário e a
  incerteza de licença nomeada de IBGE, Câmara, Senado e TCU.
- Correções: política de correções VB-DOC-006, com fluxo de contestação,
  direito de resposta e níveis de alteração.

Decisões de honestidade:

- **Cobertura parcial declarada.** A página de metodologia cita a coleta
  de referência do cadastro de entes, 5.570 municípios carregados de
  5.571 registros do endpoint de municípios do IBGE, com a exclusão
  nomeada de Brasília (5300108), versões em rascunho e vigência
  histórica desconhecida, conforme `docs/03-dados/cadastro-entes-federativos.md`.
  Nada é apresentado como dado publicado nesta base, que segue sem
  publicar dado nenhum.
- **Nenhuma busca fingida.** O campo de pesquisa só entrou quando
  passou a consultar dado real servido, a busca de entes abaixo. Busca
  textual ampla segue conforme a ADR 0005, aprovada em 01/01/2027, no
  banco relacional quando ele for aprovado para produção, com motor
  dedicado só com gatilho medido e comparação aprovada.
- **Canal de contestação não inventado.** A página de correções declara
  que o canal público ainda não está publicado nesta base e não exibe
  endereço de contato nenhum.
- **Fato separado de alegação, presunção de inocência e direito de
  resposta** aparecem como nos documentos citados, sem placar, ranking
  nem conclusão nova.

## Busca pública de entes, corte posterior da #14

Rota `/busca` em `apps/web`, formulário GET que funciona sem
JavaScript, consultando no servidor a lista já existente `GET /entes`
da API pública de entes, sem provedor novo e sem fornecedor novo. A
API não tem filtro por nome, então a busca lê a lista paginada
inteira, valida proveniência, cobertura parcial 5.570 de 5.571 com
Brasília nomeada e hierarquia do conjunto inteiro na mesma forma
estrita da página de ente, e só então filtra pelo termo, nome com ou
sem acento ou código IBGE exato, mesmos critérios para todos, sem
ranking e sem pontuação, ordem do cadastro, teto de 50 resultados
exibidos com o total dito. As páginas da lista podem vir do cache do
servidor por até uma hora, declarado na tela, e a página de cada ente
confere ao vivo. Estados honestos, termo inválido ou curto sem chamar
a API, sem resultado no cadastro servido sem afirmar inexistência na
fonte, exclusão nomeada correspondente ao termo dita como exclusão e
dado indisponível sem API configurada ou com resposta fora do
contrato, sem resultado inventado. Registro também em
`docs/03-dados/pagina-publica-ente.md`.

## Catálogo de fontes servido, corte posterior da #12

A rota `/fontes` consome no servidor `GET /fontes` e o rótulo da
fonte aprovada da interface pública de fontes da issue #12, com
validação estrita do catálogo conhecido, status real de cada entrada,
só IBGE Localidades aprovada com cobertura parcial 5.570 de 5.571 e
Brasília nomeada, conjuntos do TSE inventariados e não aprovados
explícitos e nenhum rótulo de dado publicado sem proveniência com
coleta registrada. Sem API configurada ou com resposta fora do
contrato, a página mantém a política de fontes e declara o catálogo
ao vivo indisponível, sem exibir status de memória. Registro completo
em `docs/03-dados/interface-publica-fontes.md`.

## Follow-ups nomeados, o restante da #14

1. **Busca sobre dados ingeridos além do cadastro de entes**, acessível
   e rápida no celular, quando houver camada pública aprovada e
   provedor conforme a ADR 0005, com cobertura declarada na tela,
   resultado vazio honesto e expurgo testado de correção e restrição.
2. **Canal público de contestação** publicado, com confirmação de
   recebimento e protocolo, antes de conteúdo contestável entrar no ar
   nesta base, conforme o fluxo do VB-DOC-006.
3. **Ligação do conteúdo publicado às páginas**: quando um registro for
   publicado nesta base, ele aponta para metodologia, fontes e correções.
   A página de fontes já reflete o catálogo de fontes da issue #12
   servido pela API própria, além do inventário documental, ver a seção
   abaixo.
4. **Revisão dos documentos em proposta**: VB-DOC-001, 002, 004, 005 e
   006 seguem como proposta para revisão; quando o status mudar, as
   páginas atualizam a citação no mesmo movimento.

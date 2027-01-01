# Páginas públicas de metodologia, fontes e correções, issue #14

Corte parcial e honesto da issue #14, busca e páginas de metodologia.
Este documento registra as rotas entregues, a fonte do conteúdo e os
follow-ups nomeados. **Não fecha a #14**: a interface de pesquisa sobre
entes e dados ingeridos continua pendente, ver follow-ups.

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

São páginas estáticas, sem chamada a API, banco ou serviço externo, sem
dependência nova, sem login e sem telemetria, na mesma linha do esqueleto
da Etapa 1 (`esqueleto-etapa1.md`).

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
- **Nenhuma busca fingida.** Não há campo de pesquisa. A página de
  metodologia declara que a busca depende de dado ingerido publicado e
  do provedor conforme a ADR 0005, aprovada em 01/01/2027: busca textual
  no banco relacional quando ele for aprovado para produção, navegação e
  listas como modo atual e degradado, motor dedicado só com gatilho
  medido e comparação aprovada.
- **Canal de contestação não inventado.** A página de correções declara
  que o canal público ainda não está publicado nesta base e não exibe
  endereço de contato nenhum.
- **Fato separado de alegação, presunção de inocência e direito de
  resposta** aparecem como nos documentos citados, sem placar, ranking
  nem conclusão nova.

## Follow-ups nomeados, o restante da #14

1. **Interface de pesquisa** sobre entes e dados ingeridos, acessível e
   rápida no celular, quando houver camada pública aprovada e provedor
   conforme a ADR 0005, com cobertura declarada na tela, resultado vazio
   honesto e expurgo testado de correção e restrição.
2. **Canal público de contestação** publicado, com confirmação de
   recebimento e protocolo, antes de conteúdo contestável entrar no ar
   nesta base, conforme o fluxo do VB-DOC-006.
3. **Ligação do conteúdo publicado às páginas**: quando um registro for
   publicado nesta base, ele aponta para metodologia, fontes e correções,
   e a página de fontes passa a refletir o catálogo de fontes da issue
   #12 em vez de só o inventário.
4. **Revisão dos documentos em proposta**: VB-DOC-001, 002, 004, 005 e
   006 seguem como proposta para revisão; quando o status mudar, as
   páginas atualizam a citação no mesmo movimento.

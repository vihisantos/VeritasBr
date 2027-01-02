# Preparação de contestação em /correcoes, issue #14

Corte parcial da issue #14. **Não fecha a #14** e não provisiona canal de
envio. Documento novo, sem tocar o documento compartilhado das páginas
públicas, para o coordenador reconciliar quando publicar.

## Verificação prévia, nenhum canal oficial definido

Antes deste corte, os documentos e a página atual foram conferidos: a
política de correções (VB-DOC-006, proposta para revisão, em
`docs/02-editorial/politica-de-correcoes.md`) define princípios, fluxo com
confirmação de recebimento e protocolo, direito de resposta e níveis de
alteração, mas não registra e-mail, formulário nem outro canal oficial
provisionado. A página `/correcoes` declarava o mesmo. Sem canal
registrado, nenhum endereço foi inventado e nenhum prazo de resposta é
prometido.

## O que entrou

- `apps/web/src/app/correcoes/_components/formulario-contestacao.tsx`,
  componente de cliente com formulário acessível de preparação:
  tipo de pedido nas categorias do VB-DOC-006, página ou dado contestado,
  fonte exibida, o que está errado, evidência com link oficial e correção
  proposta ou manifestação, todos obrigatórios.
- `apps/web/src/app/correcoes/page.tsx`, seção do canal substituída pela
  preparação estruturada, mantendo princípios, fluxo, direito de resposta
  e níveis de alteração como já estavam.

Comportamento, declarado na própria página:

- Gerar o texto acontece só no navegador da pessoa. Nada é enviado, nada
  é armazenado, nenhum dado sai do navegador, sem chamada de rede, sem
  telemetria e sem dependência nova.
- Campo obrigatório vazio ou link de evidência inválido não gera texto
  como se estivesse pronto: o erro é dito em texto, ligado ao campo, e o
  foco vai ao primeiro campo com problema.
- O texto gerado é fiel aos campos e se apresenta como alegação de quem
  contesta, ainda não verificada, com presunção de inocência e direito de
  resposta. Alterar qualquer campo depois de gerar descarta o texto
  anterior, para não copiar versão desatualizada.
- Aviso de privacidade na página: não incluir dado pessoal sensível, em
  linha com a LGPD, porque o pedido só precisa identificar conteúdo,
  fonte exibida, erro alegado e evidência oficial.
- Registro e histórico públicos seguem como o VB-DOC-006 já registra,
  registro de correção com data, natureza do erro, alteração e
  responsável editorial ou unidade revisora, histórico público quando
  apropriado, sem dado pessoal de solicitante exposto. Nenhum compromisso
  novo foi criado neste corte.

## Follow-ups nomeados

1. **Provisionar o canal oficial de envio**, com confirmação de
   recebimento e protocolo conforme o fluxo do VB-DOC-006. Escolher o
   canal e qualquer prazo de resposta é decisão editorial e jurídica de
   Vitor, uma por vez, não entra por inferência neste corte.
2. **Ligar o conteúdo publicado à preparação**, quando um registro for
   publicado, pré-preenchendo página, dado e fonte exibida a partir do
   próprio conteúdo, sem dado pessoal.
3. **Restante da #14**, busca sobre dados ingeridos além do cadastro de
   entes, conforme já registrado nos documentos das páginas públicas.

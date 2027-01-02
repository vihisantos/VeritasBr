# Página pública de ente federativo

Corte parcial da issue #11. A issue não fecha neste corte.

## O que entrega

Rotas públicas em `apps/web`, renderizadas no servidor, consumindo a
API pública de entes já existente (`GET /entes/{codigo}`, ver
`api-publica-entes.md`).

- `/entes`, entrada pelo código IBGE, com formulário de código e a
  cobertura declarada.
- `/busca`, busca pública de entes por nome ou código IBGE, issue
  #14, formulário GET sem depender de JavaScript, consultando no
  servidor a lista `GET /entes` já existente, sem provedor novo, sem
  ranking e sem pontuação, ordem do cadastro, teto de 50 resultados
  exibidos com o total dito. A lista inteira é validada antes do
  filtro, proveniência, cobertura parcial 5.570 de 5.571 com Brasília
  nomeada e hierarquia do conjunto, e as páginas da lista podem vir
  do cache do servidor por até uma hora, declarado na tela. Termo
  inválido ou curto não chama a API, sem resultado no cadastro
  servido não afirma inexistência na fonte, exclusão nomeada
  correspondente ao termo é dita como exclusão e sem API configurada
  a busca mostra dado indisponível.
- `/entes/[codigo]`, página do ente por código IBGE de unidade
  federativa (2 dígitos) ou de município (7 dígitos), e
  `/entes/uniao` para a União, que não tem código IBGE e nenhum é
  inventado para ela.

A página mostra nome oficial, tipo, sigla quando a fonte informa,
código IBGE, ente pai com link, contagem de filhos no cadastro e
vigência. Vigência `unknown` aparece como desconhecida, nunca
estimada. Junto do conteúdo vão a proveniência e a cobertura vindas
da API, fonte oficial IBGE Localidades, URLs da coleta, data da
coleta, texto de cobertura parcial com exclusões nomeadas (Brasília,
5300108, com o Distrito Federal 53 como ente distrital) e os hashes
sha256 do conteúdo coletado.

## Configuração

A URL base da API vem só da variável de ambiente de servidor
`VERITASBR_API_BASE_URL`, documentada em `apps/web/.env.example`, sem
valor padrão, sem URL de produção inventada e sem segredo no
frontend. A consulta de detalhe do ente é feita no servidor, sem
cache, com limite de tempo, sem seguir redirect e com teto de tamanho da resposta. A
resposta só é exibida se conferir campo a campo com a forma conhecida
do contrato, fonte IBGE Localidades com as URLs oficiais exatas,
hashes sha256 dos dois endpoints, coleta plausível e não futura,
cobertura parcial 5.570 de 5.571 com a exclusão nomeada de Brasília,
identidade do ente igual ao código pedido, hierarquia, filhos e
vigência só nas formas que a fonte informa. Qualquer desvio, campo
malformado ou campo extra recusa a resposta inteira como dado
indisponível, nada é descartado em silêncio nem preenchido com padrão
inventado, e cobertura completa falsa ou fonte inventada não saem
com selo de fonte oficial.

## Estados honestos

- API não configurada, indisponível, com erro 503, fora do contrato
  ou sem proveniência, a página mostra dado indisponível e não inventa
  nome, código nem cobertura. Indisponibilidade não afirma que o ente
  não exista.
- 404 `ente_excluded_named`, página da exclusão nomeada só se o
  objeto da exclusão conferir com a exclusão conhecida de Brasília
  (5300108), com o link para o Distrito Federal montado do dado
  validado. Exclusão fora dessa forma vira dado indisponível.
- 404 `ente_not_found`, ente fora do cadastro servido, sem estimar
  ente parecido.
- 422 `invalid_ibge_code`, código inválido com os formatos aceitos.

Os textos de estado são locais e fixos por estado. A mensagem de erro
da API nunca é republicada na página pública, e o código informado só
aparece no título da aba no formato válido, com teto.

Os estados de erro são renderizados na própria rota, com o mesmo
código HTTP de página comum neste corte e `noindex` até o status
próprio pousar. Status HTTP próprio para cada estado fica como
follow-up nomeado abaixo.

## Limitações e follow-ups nomeados

- Provisionar a API e o artefato de entes no ambiente servido e
  configurar `VERITASBR_API_BASE_URL` lá. Sem isso, a página mostra
  dado indisponível, que é o comportamento honesto esperado.
- Busca sobre dados ingeridos além do cadastro de entes e canal de
  contestação, restante da issue #14, a #14 segue aberta.
- Vigência histórica, regiões e supersessão, que a fonte atual não
  informa.
- Status HTTP próprio nos estados 404 e 422 renderizados, sem perder
  o contexto da exclusão nomeada.
- Ligar a entrada de entes na navegação principal e na página inicial
  quando a frente do piloto pousar, para não colidir nos arquivos
  compartilhados. A reconciliação de navegação com a rota do piloto
  fica para o coordenador no merge, este corte não toca os arquivos
  compartilhados.
- A página `/entes` é estática e declara a cobertura em texto próprio,
  hoje verdade do contrato conferido a cada detalhe. Derivar essa
  declaração da API ou revalidar a página quando a cobertura puder
  mudar, para o texto não envelhecer sem a API.
- A issue #11 segue aberta, este corte é só a página web sobre a API
  já mergeada.

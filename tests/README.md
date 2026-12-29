# Testes dos endpoints

Suíte versionada dos endpoints próprios, critério 11 da issue #19: códigos,
ausência de dados, respostas inválidas e falhas de API.

## Como rodar

Requer Node.js 22 ou superior. Nenhuma dependência precisa ser instalada,
a suíte usa só o runner embutido do Node (`node:test` e `node:assert`).
O `package.json` da raiz é mínimo, sem dependências e sem
`"type": "module"`, para não alterar o formato CommonJS das funções em
`api/`; o deploy continua sendo conferido no preview da Vercel a cada PR.

```sh
npm test
```

ou, sem npm:

```sh
node --test "tests/*.test.js"
```

## O que cobre

Um arquivo por handler, importando o handler CommonJS real de `api/` e
simulando `fetch`, `req` e `res`. Nenhum teste acessa a rede nem baixa dado
das fontes oficiais: os municípios são sintéticos, gerados
programaticamente em `helpers.js`, porque os handlers exigem mais de 5.000
municípios válidos.

- `api-municipios.test.js`, cadastro de municípios: método não GET com 405,
  códigos de sete dígitos, ausência divulgada como cobertura `partial` com
  códigos nomeados, duplicidade divulgada, erro HTTP, JSON malformado,
  formato inesperado e falha de rede como 502 controlado, cadastro
  incompleto não publicado, cabeçalhos de cache.
- `api-malha.test.js`, malha municipal: os mesmos cenários, mais campo de
  código alternativo, feição sem código válido descartada, código
  inesperado divulgado e falha da fonte complementar de referência
  rebaixando a cobertura para `unverified` com cache curto, sem derrubar a
  malha.
- `api-populacao.test.js`, população do Censo 2022: os mesmos cenários,
  mais ano diferente de 2022 com 400, valor não publicado na fonte tratado
  como ausência nomeada sem estimativa, e referência inválida rebaixando a
  cobertura para `unverified`.

## O que não cobre

Renderização e interação no navegador, toque em aparelho real, leitor de
tela, topologia completa das geometrias e o comportamento das fontes
oficiais ao vivo. Valor ausente nunca é estimado nos testes nem no código:
ausência aparece nomeada na cobertura, e é isso que a suíte verifica.

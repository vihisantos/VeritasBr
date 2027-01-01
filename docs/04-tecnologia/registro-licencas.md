# Registro único de licenças

Registro da ADR 0007 para as dependências diretas novas do esqueleto da
issue #10. Nenhuma dependência nova entra sem linha neste registro.

Aprovado por, direção da ADR 0007 aprovada por Vitor em 01/01/2027,
adoção neste esqueleto sujeita à auditoria do ciclo.

## Como foi conferido

Licenças conferidas em 01/01/2027 na metadata oficial de cada registro,
`npm view` para os pacotes npm, JSON oficial do PyPI para os pacotes
Python, campo de expressão de licença, página oficial do PostgreSQL
para a imagem do banco local e repositórios oficiais das actions. As
linhas das actions valem para o workflow de CI desenhado, cujo arquivo
ainda não entrou no repositório por falta de permissão de workflows da
integração em 01/01/2027, ver esqueleto-etapa1.md. O
que está abaixo é o que a fonte diz, sem interpretação além da
compatibilidade declarada.

Nota de versão, o TypeScript fica em 5.9.3 porque o
`eslint-config-next` 16.5.3 declara peer de TypeScript abaixo de 6.1.0
na metadata do npm. É a versão estável mais nova compatível com o
conjunto adotado. O `@types/node` fica na linha 22, que é a versão de
Node do CI e dos testes existentes da raiz.

## Dependências diretas

| Nome | Versão pinada | Origem | Licença | Endereço oficial conferido | Data | Atribuição exigida | Restrições relevantes | Compatibilidade |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| next | 16.5.3 | npm | MIT | https://nextjs.org | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| react | 19.3.1 | npm | MIT | https://react.dev/ | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| react-dom | 19.3.1 | npm | MIT | https://react.dev/ | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| @tailwindcss/postcss | 4.3.5 | npm, dev | MIT | https://tailwindcss.com | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| @types/node | 22.20.8 | npm, dev | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped/tree/master/types/node | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| @types/react | 19.3.4 | npm, dev | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped/tree/master/types/react | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| @types/react-dom | 19.3.0 | npm, dev | MIT | https://github.com/DefinitelyTyped/DefinitelyTyped/tree/master/types/react-dom | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| eslint | 10.17.0 | npm, dev | MIT | https://eslint.org | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| eslint-config-next | 16.5.3 | npm, dev | MIT | https://nextjs.org/docs/app/api-reference/config/eslint | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| postcss | 8.5.35 | npm, dev | MIT | https://postcss.org/ | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| tailwindcss | 4.3.5 | npm, dev | MIT | https://tailwindcss.com | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| typescript | 5.9.3 | npm, dev | Apache-2.0 | https://www.typescriptlang.org/ | 01/01/2027 | Manter avisos de copyright, licença e NOTICE quando houver | Concessão de patente com término em litígio de patente, sem garantia | Compatível, permissiva, sem copyleft |
| fastapi | 0.170.9 | PyPI | MIT | https://github.com/fastapi/fastapi | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| uvicorn | 0.58.0 | PyPI | BSD-3-Clause | https://uvicorn.dev/ | 01/01/2027 | Manter aviso de copyright, condições e disclaimer nas cópias | Não usar nome do projeto ou dos contribuidores para endosso, sem garantia | Compatível, permissiva, sem copyleft |
| pytest | 9.2.0 | PyPI, dev | MIT | https://docs.pytest.org/en/latest/ | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| httpx | 0.29.0 | PyPI, dev | BSD-3-Clause | https://www.python-httpx.org | 01/01/2027 | Manter aviso de copyright, condições e disclaimer nas cópias | Não usar nome do projeto ou dos contribuidores para endosso, sem garantia | Compatível, permissiva, sem copyleft |
| ruff | 0.17.8 | PyPI, dev | MIT | https://docs.astral.sh/ruff | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| postgres, imagem Docker oficial | 19, major pinada | Docker Hub, só desenvolvimento local | PostgreSQL License | https://www.postgresql.org/about/licence/ | 01/01/2027 | Manter aviso de copyright e os parágrafos da licença nas cópias | Licença permissiva similar a BSD e MIT, sem taxa, sem garantia | Compatível, permissiva, sem copyleft |
| actions/checkout | v7, major pinada | GitHub Actions, só CI | MIT | https://github.com/actions/checkout | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| actions/setup-node | v7, major pinada | GitHub Actions, só CI | MIT | https://github.com/actions/setup-node | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |
| actions/setup-python | v7, major pinada | GitHub Actions, só CI | MIT | https://github.com/actions/setup-python | 01/01/2027 | Manter aviso de copyright e texto da licença nas cópias | Nenhuma além do aviso, sem garantia | Compatível, permissiva, sem copyleft |

## Transitivas

As dependências transitivas ficam inventariadas nos lockfiles,
`apps/web/package-lock.json` para o npm e as versões pinadas dos
arquivos de requisitos da API para o Python, onde as transitivas são
resolvidas pelo instalador na versão compatível declarada por cada
pacote direto. A revisão completa das licenças transitivas é
follow-up nomeado, revisão de licenças transitivas do esqueleto, e não
foi feita nesta entrega. Nenhuma licença não permissiva clara foi
encontrada entre as diretas conferidas acima.

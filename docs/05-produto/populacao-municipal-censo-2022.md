# População municipal — Censo 2022

## Fonte e conceito
- Fonte: IBGE, Censo Demográfico 2022, SIDRA, tabela 4709.
- Variável 93: população residente.
- Nível territorial: município (N6).
- Período: 2022.
- Data de referência censitária: 1º de agosto de 2022.
- API nacional: https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022
- Consulta individual por código IBGE: https://apisidra.ibge.gov.br/values/t/4709/n6/{codigo_ibge}/v/93/p/2022
- Tabela oficial: https://sidra.ibge.gov.br/tabela/4709

## Integração
A homepage carrega a série municipal nacional uma vez e indexa os valores pelo código territorial de sete dígitos (campo D1C), nunca pelo nome. O tooltip mostra população residente e o ano do Censo. A ficha municipal consulta o município selecionado individualmente.

## Regras editoriais
- Exibir sempre o conceito (população residente), o ano e a fonte.
- Não chamar o dado de estimativa anual: é resultado censitário de 2022.
- Não interpolar nem estimar municípios sem valor.
- Falha ou indisponibilidade do SIDRA não deve impedir o carregamento da malha.
- A estimativa populacional anual deve ser integrada em etapa separada, com seu próprio ano e data de referência (normalmente 1º de julho), sem substituir silenciosamente o Censo 2022.

## Próxima etapa
Integrar estimativas anuais mais recentes do IBGE como série distinta, permitir alternância entre Censo e estimativa e registrar a edição da fonte e eventuais revisões.

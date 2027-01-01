# Dados territoriais e população municipal — Censo 2022

## Endpoints públicos do VERITAS

A interface consome endpoints próprios hospedados como funções serverless na Vercel:

| Endpoint | Conteúdo |
| --- | --- |
| `/api/v1/territorio/malha` | GeoJSON municipal do IBGE, com código IBGE normalizado em `veritas_code`. |
| `/api/v1/territorio/municipios` | Cadastro municipal com nome, UF e código IBGE. |
| `/api/v1/indicadores/populacao?year=2022` | População residente municipal do Censo 2022. |

Os endpoints aceitam somente GET, validam a resposta upstream e retornam erro 502 quando a fonte oficial falha. As respostas usam cache HTTP da plataforma Vercel (`s-maxage=86400`, `stale-while-revalidate=604800`), com uma exceção: resposta de malha ou população com cobertura `unverified`, por falha transitória da consulta complementar ao cadastro de referência, usa cache curto (`s-maxage=300`, `stale-while-revalidate=600`) para a divulgação de cobertura ser refeita logo depois. Não há credenciais no navegador.

## Fontes e conceitos

### Território e localidades
- Fonte: IBGE, API de Malhas e API de Localidades.
- Nível territorial: municípios.
- Identificador de relacionamento: código IBGE de sete dígitos.
- A geometria só é publicada após validação de GeoJSON e cobertura mínima de 5.000 feições com código municipal válido.

### População
- Fonte: IBGE, Censo Demográfico 2022, SIDRA, tabela 4709.
- Variável 93: população residente.
- Nível territorial: município (N6).
- Período: 2022.
- Data de referência censitária: 1º de agosto de 2022.
- API SIDRA: https://apisidra.ibge.gov.br/values/t/4709/n6/all/v/93/p/2022
- Tabela oficial: https://sidra.ibge.gov.br/tabela/4709
- Unidade: habitantes.

## Regras editoriais e técnicas
- O código IBGE é a chave de relacionamento; nomes não são usados para cruzamentos.
- Censo 2022 não é estimativa anual. Não misturar as séries.
- O valor deve sempre aparecer junto do conceito, ano, data de referência e fonte.
- Valores ausentes não são estimados ou preenchidos artificialmente.
- A indisponibilidade de dados complementares não deve impedir a renderização do mapa.
- Cada endpoint informa fonte, URL, identificador, nível territorial, horário de coleta e cobertura em `metadata.coverage`.
- A API não persiste cópias históricas dos arquivos brutos nesta etapa; o cache HTTP reduz chamadas repetidas, mas não substitui armazenamento histórico.

## Cobertura nos metadados

Cada endpoint publica `metadata.coverage`, calculado na coleta, sem remover nem mudar o significado dos campos que já existiam:

- `status`: `complete`, `partial` ou `unverified`. O status mede ausência em relação à referência: código retornado fora do cadastro de referência é divulgado em `unexpectedCodes` e, sozinho, não muda o status, então `complete` não afirma igualdade exata entre os conjuntos retornado e de referência. Em malha e população, código duplicado no conjunto retornado também é divulgado em `duplicateCodes` e, sozinho, não muda o status, porque a ausência é calculada por conjunto de códigos contra a referência independente e o duplicado não a mascara; duplicado acompanhado de ausente continua `partial` pelo ausente nomeado, e `complete` não afirma unicidade. No endpoint do próprio cadastro, código duplicado na resposta da fonte também rebaixa o status para `partial`, porque os códigos únicos retornados ficam abaixo do total de linhas, sem que o município eventualmente ausente possa ser identificado a partir da resposta.
- `referenceUniverse`, `referenceSource` e `referenceSourceUrl`: em relação a quê a cobertura é medida. Para malha e população, o universo de referência é o cadastro de municípios da API de Localidades do IBGE. Para o próprio cadastro, a referência é a resposta da fonte, e a completude dela em relação ao universo real de municípios não é verificada de forma independente nesse endpoint.
- `referenceCount` e `returnedCount`: tamanho do universo de referência e quantidade de itens retornados pelo endpoint. `returnedCount` conta itens, inclusive duplicados, enquanto ausência e inesperado são calculados por conjunto de códigos.
- `duplicateCount` e `duplicateCodes`: códigos repetidos no conjunto retornado e quantos itens excedem os códigos únicos. São calculados do próprio conjunto retornado, inclusive quando a cobertura é `unverified`. Em malha e população, os itens repetidos continuam publicados em `data` como retornados pela fonte, sem escolha nem fusão entre eles, então a contagem de itens, e na população a soma dos registros, não deve ser lida como contagem ou soma de municípios únicos quando `duplicateCount` é maior que zero.
- `missingCount`, `missingCodes` e `missingMunicipalities`: municípios da referência ausentes no conjunto retornado. Em malha e população, código, nome e UF vêm do cadastro de referência, e nome ou UF podem ser nulos quando a linha do cadastro tem código válido mas não traz nome ou UF: a linha continua no universo de referência, nunca é descartada em silêncio. No endpoint do próprio cadastro, a lista reúne as linhas descartadas por código ou nome inválidos, podendo trazer nome nulo ou código inválido, e `missingCount` pode ser maior que a quantidade de códigos listáveis, como no caso de duplicidade.
- `unexpectedCount` e `unexpectedCodes`: códigos retornados que não constam no cadastro de referência.
- `limitation`: o que a ausência significa e o que não é afirmado.

Malha e população consultam o cadastro de referência em paralelo à fonte principal, com os dois corpos de resposta consumidos em paralelo, de modo que lentidão da consulta complementar não derruba o dado principal: no máximo atrasa a resposta até o timeout complementar de 8 segundos. Se essa consulta complementar falhar, inclusive quando o cadastro de referência traz código inválido ou duplicado, o que tornaria o universo de referência menor ou ambíguo em silêncio, o dado principal continua publicado e a cobertura sai como `unverified`, com contagens de referência, de ausentes e de inesperados nulas, nunca lista vazia: cobertura não verificada nunca deve ser lida como completa. Município ausente não recebe geometria nem população estimada ou preenchida; em população, conta como ausente também o município presente na tabela sem valor publicado, sem população publicada neste endpoint. A causa de uma ausência na fonte oficial não é afirmada sem verificação.

Divergência conhecida, revalidada contra as fontes oficiais em 27/12/2026: o cadastro tem 5.571 municípios, a malha tem 5.570 feições e a população do Censo 2022 tem 5.570 registros. O único divergente é 5101837, Boa Esperança do Norte (MT), presente no cadastro e ausente na malha e na população, ou seja, cobertura parcial de 5.570 de 5.571 nesses dois conjuntos. Para a população, a causa está verificada: Boa Esperança do Norte (5101837) foi instalado oficialmente em 01/01/2025, segundo a página do IBGE Cidades e Estados (https://www.ibge.gov.br/cidades-e-estados/mt/boa-esperanca-do-norte.html), depois da data de referência do Censo 2022, 1º de agosto de 2022, por isso não há valor do Censo 2022 para ele como município no conjunto consultado, e nenhum valor é estimado. A ausência de 5101837 na malha segue divulgada nos metadados sem causa afirmada neste documento, e a explicação da instalação não é estendida à geometria. Como a divulgação é calculada a cada coleta, uma correção na fonte aparece nos metadados sem mudança de código.

## Limitações e próxima evolução
A primeira versão oferece malha municipal, cadastro territorial e população do Censo 2022. Estimativas anuais, séries históricas e outros indicadores serão integrados separadamente, com ano, data de referência, conceito e metodologia próprios.

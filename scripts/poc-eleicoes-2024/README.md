# Prova de conceito: eleições municipais de 2024

Esta prova de conceito verifica o acesso às fontes e descobre os layouts reais antes de definir qualquer transformação ou esquema relacional.

## Escopo da primeira coleta

| Origem | Recurso | Abrangência | Formato |
|---|---|---|---|
| IBGE | API de localidades / municípios | Brasil | JSON |
| TSE | Candidaturas 2024 | Brasil | ZIP com CSV |
| TSE | Relatório de resultado da totalização 2024 | São Paulo | ZIP com CSV |

O arquivo de candidaturas nacional é útil para descobrir o layout completo. Para reduzir o volume do primeiro teste de resultados, usamos o arquivo estadual de SP. A coleta posterior poderá ser ampliada para outras UFs.

## Fontes oficiais consultadas

- TSE — [Candidatos 2024](https://dadosabertos.tse.jus.br/dataset/candidatos-2024). A página identifica a área gestora AGEL, informa atualização diária, escopo Brasil, licença CC BY e data de geração por arquivo. Ela disponibiliza CSV nacional, informações complementares, bens, coligações, vagas e outros recursos.
- TSE — [Resultados 2024](https://dadosabertos.tse.jus.br/dataset/resultados-2024). O conjunto disponibiliza votação nominal e por partido por município/zona, detalhes de apuração e resultados por seção, além de relatórios de totalização por UF.
- TSE — [Prestação de Contas Eleitorais 2024](https://dadosabertos.tse.jus.br/dataset/prestacao-de-contas-eleitorais-2024). Disponibiliza dados de candidatos e órgãos partidários, CNPJ de campanha e extratos bancários. A página identifica a área gestora ASEPA e alerta para o tamanho dos arquivos.
- IBGE — [Códigos dos Municípios](https://www.ibge.gov.br/explica/codigos-dos-municipios.php). O código municipal tem sete dígitos e a tabela é atualizada para refletir criação, desmembramento, fusão e mudança de nome de municípios.
- IBGE — [API de Localidades](https://servicodados.ibge.gov.br/api/docs/localidades). O endpoint usado nesta prova é `https://servicodados.ibge.gov.br/api/v1/localidades/municipios`.

## Executar

Requer Python 3.10+ e acesso HTTPS às fontes oficiais. Não exige dependências externas.

Na raiz do repositório:

```bash
python scripts/poc-eleicoes-2024/inspect_sources.py
```

Para testar somente o endpoint territorial do IBGE:

```bash
python scripts/poc-eleicoes-2024/inspect_sources.py --skip-tse
```

Os arquivos serão gravados em `data/raw/eleicoes-2024/` por padrão. Para escolher outro diretório:

```bash
python scripts/poc-eleicoes-2024/inspect_sources.py --data-dir /caminho/seguro/eleicoes-2024
```

O script:
1. baixa os recursos por HTTPS, em blocos, para arquivo temporário;
2. calcula SHA-256 durante a transferência;
3. preserva URL original, URL final, status HTTP, tamanho e horário UTC;
4. conta os municípios retornados pelo IBGE e guarda uma pequena amostra;
5. lista os membros dos ZIPs e inspeciona até oito CSVs por arquivo, descobrindo encoding, delimitador e cabeçalhos;
6. grava um manifesto JSON reproduzível.

O script não extrai ZIPs para o sistema de arquivos, não altera dados e não envia informações às fontes. Os arquivos brutos e o manifesto local não devem ser versionados no Git.

## Segurança e limites

- Baixar somente de URLs oficiais HTTPS explicitamente listadas no script.
- Não executar arquivos baixados.
- Não tratar o nome de arquivo como versão; registrar sempre hash e data de geração quando disponível.
- A amostra de cabeçalho é exploratória. Encoding, delimitador e largura precisam ser validados no arquivo completo antes da ingestão.
- A URL de resultado SP limita este recorte a São Paulo; não representa uma amostra nacional de resultados.
- O conjunto de prestação de contas ainda não é baixado nesta primeira execução. Será integrado depois que os identificadores de candidatura e campanha forem inspecionados.
- A licença CC BY indicada nas páginas dos conjuntos do TSE deve ser acompanhada da atribuição e da versão/data do conjunto. A licença e as condições do IBGE devem ser confirmadas para cada recurso antes da redistribuição.
- Dados eleitorais e financeiros publicados são declarações e registros administrativos. Não permitem, isoladamente, concluir fraude, corrupção, ilegalidade ou culpa.

## Critérios de aceite da POC

- [ ] Coleta concluída para IBGE, candidaturas TSE e resultados SP.
- [ ] Manifesto registra hashes e metadados de cada artefato.
- [ ] Quantidade de municípios IBGE reconciliada com a referência territorial vigente.
- [ ] Cabeçalhos CSV e tipos aparentes documentados sem inferir significado não definido pelo TSE.
- [ ] Código de município do TSE comparado ao código IBGE com tabela de correspondência explícita.
- [ ] Candidaturas relacionadas a resultados usando identificadores oficiais, nunca apenas nome.
- [ ] Duplicidades, valores ausentes e registros sem correspondência relatados.
- [ ] Amostras e relatório de qualidade revisados antes de propor modelo lógico.

## Estado desta entrega

Esta PR entrega o coletor/inspector reproduzível e seu protocolo. A execução integral dos downloads e a validação dos dados devem ser realizadas em ambiente com acesso às fontes; não se declara que os arquivos foram baixados ou que os critérios de aceite já foram cumpridos.

# Explorador geográfico

Documento vivo, atualizado em 29/12/2026 para descrever o comportamento implementado. As contagens citadas são conferência datada, e a fonte viva das contagens são os metadados de cobertura de cada coleta.

## Escopo
A homepage prioriza a exploração territorial visual no mapa interativo MapLibre GL, com destaque do município sob o cursor ou toque e página individual por código IBGE. Não há campo de pesquisa de municípios.

## Fontes
A interface consome endpoints próprios do VERITAS, e as fontes oficiais por trás deles são nomeadas em cada conjunto:

- Malha municipal: endpoint próprio `/api/v1/territorio/malha`, com fonte na API de Malhas do IBGE, nível país com recorte intrarregional de município e qualidade mínima. O pedido à fonte é em GeoJSON.
- Cadastro de municípios: endpoint próprio `/api/v1/territorio/municipios`, com fonte na API de Localidades do IBGE.
- População municipal: endpoint próprio `/api/v1/indicadores/populacao?year=2022`, com fonte no IBGE, Censo Demográfico 2022, SIDRA, tabela 4709. O detalhe de conceito, referência e cobertura está em `docs/05-produto/populacao-municipal-censo-2022.md`.

## Como a visualização funciona
- A geometria municipal chega ao navegador em GeoJSON pelo endpoint próprio da malha, sem conversão de formato no navegador.
- Malha, cadastro e população são associados pelo código oficial de sete dígitos. O nome nunca é usado como chave.
- O mapa usa preenchimento plano dos municípios, com destaque de contorno no município sob o cursor ou toque. Nenhuma altura representa altitude, população, orçamento ou qualquer indicador.
- Ao passar o cursor sobre um município, o tooltip mostra nome, UF, código IBGE, população do Censo 2022 em habitantes ou a ausência nomeada quando não há valor, e a linha de referência e fonte, Censo 2022, IBGE/SIDRA, referência de 01/08/2022.
- Com ponteiro fino, o clique em um município abre a página individual dele pelo código IBGE.
- No comportamento implementado no código para aparelho sem hover, o primeiro toque em um município revela o tooltip com as mesmas informações, e o segundo toque no mesmo município abre a página individual dele.
- A página municipal ainda é uma estrutura inicial, com população do Censo 2022 exibida com referência e fonte. Indicadores socioeconômicos, eleitorais, fiscais e de gestão não foram integrados.

## Limites conhecidos
- O mapa depende dos endpoints próprios e da disponibilidade das fontes oficiais do IBGE e do SIDRA por trás deles. O estilo do mapa usa fundo próprio, sem fonte de tiles de mapa base.
- A cobertura da malha e da população é parcial e divulgada nos metadados de cada coleta, com as contagens calculadas a cada coleta. Na conferência de 29/12/2026, malha e população retornavam 5.570 de 5.571 municípios do cadastro de referência, com o divergente 5101837, Boa Esperança do Norte (MT), nomeado como ausente na malha e na população e presente no cadastro, sem valor estimado. Esses números são exemplo datado, não propriedade permanente, e os metadados são a fonte viva.
- A população do Censo 2022 é exibida no tooltip e na página do município com conceito, data de referência e fonte. Município sem valor na fonte aparece com ausência nomeada, sem estimativa, e a cobertura parcial segue nomeada. Outros indicadores seguem não integrados.
- A interface ainda não contém bandeiras ou brasões municipais. Não serão exibidos símbolos sem fonte oficial validada.

## Próximas etapas
1. Validar visualmente o carregamento e o desempenho da malha completa.
2. Preparar camadas progressivas por UF e níveis de detalhe.
3. Ampliar a ficha municipal com fontes, indicadores, gestores e histórico documentado, a partir da estrutura inicial atual.

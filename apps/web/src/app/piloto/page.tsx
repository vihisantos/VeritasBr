import type { Metadata } from "next";
import Link from "next/link";
import {
  Lista,
  PaginaPublica,
  Referencias,
  Secao,
} from "../_components/pagina-publica";

export const metadata: Metadata = {
  title: "Piloto territorial | Veritas Brasil",
  description:
    "Recorte do piloto territorial do Veritas Brasil, região imediata de Piracicaba segundo o IBGE, com os municípios, a fonte oficial e o indicador de cobertura ainda desconhecido, sem percentual inventado.",
};

// Retrato datado da fonte oficial, conferido ao vivo em 01/01/2027
// (America/Sao_Paulo) nas URLs da seção "Fonte oficial e retrato" abaixo.
// O mesmo retrato vive em docs/03-dados/piloto-territorial.md e em
// apps/api/app/piloto/cobertura.py (RECORTE_PILOTO). Se a divisão oficial
// mudar, os três são atualizados no mesmo corte, nunca em silêncio.
const municipiosDoRecorte = [
  { codigo: "3500600", nome: "Águas de São Pedro" },
  { codigo: "3510401", nome: "Capivari" },
  { codigo: "3511706", nome: "Charqueada" },
  { codigo: "3526407", nome: "Laranjal Paulista" },
  { codigo: "3530904", nome: "Mombuca" },
  { codigo: "3538709", nome: "Piracicaba" },
  { codigo: "3542107", nome: "Rafard" },
  { codigo: "3544004", nome: "Rio das Pedras" },
  { codigo: "3545159", nome: "Saltinho" },
  { codigo: "3547007", nome: "Santa Maria da Serra" },
  { codigo: "3550407", nome: "São Pedro" },
] as const;

const urlsDaFonte = [
  "https://servicodados.ibge.gov.br/api/v1/localidades/municipios/3538709",
  "https://servicodados.ibge.gov.br/api/v1/localidades/regioes-imediatas/350040",
  "https://servicodados.ibge.gov.br/api/v1/localidades/regioes-imediatas/350040/municipios",
] as const;

const classeLink =
  "font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

export default function PilotoTerritorial() {
  return (
    <PaginaPublica
      atual="/piloto"
      titulo="Piloto territorial"
      resumo="O piloto territorial do Veritas Brasil cobre a região geográfica imediata de Piracicaba, divisão oficial do IBGE. Esta página apresenta o recorte, os municípios que o compõem e a fonte oficial, e declara o estado honesto da cobertura, ainda desconhecida, sem percentual inventado. O piloto não está no ar completo e nenhum dado de orçamento, saúde, educação ou eleição é publicado aqui."
    >
      <Secao id="recorte" titulo="O recorte">
        <p>
          O recorte é a <strong>região geográfica imediata de Piracicaba</strong>,
          código IBGE <strong>350040</strong>, na região intermediária{" "}
          <strong>3510, Campinas</strong>, estado de São Paulo (SP). Não é uma
          lista montada à mão nem um raio em quilômetros, pertence ao piloto
          todo município que a fonte oficial lista nessa região imediata na
          data da conferência. Se a divisão oficial mudar, o recorte muda com
          ela e a mudança é registrada, nunca ajustada em silêncio.
        </p>
        <p>
          Os mesmos critérios de cobertura e qualidade valem para todos os
          municípios do recorte, sem exceção por tamanho, partido ou governo.
          Não há ranking entre eles nesta página nem em nenhum conteúdo do
          piloto.
        </p>
      </Secao>

      <Secao id="municipios" titulo="Municípios do recorte">
        <p>
          Composição conferida na fonte oficial em 01/01/2027, 11 municípios,
          na ordem do código IBGE:
        </p>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left">
            <caption className="sr-only">
              Municípios da região imediata de Piracicaba, código IBGE 350040,
              com o código IBGE de cada município
            </caption>
            <thead>
              <tr className="border-b border-neutral-300">
                <th scope="col" className="py-2 pr-4 font-semibold">
                  Código IBGE
                </th>
                <th scope="col" className="py-2 font-semibold">
                  Município
                </th>
              </tr>
            </thead>
            <tbody>
              {municipiosDoRecorte.map((municipio) => (
                <tr
                  key={municipio.codigo}
                  className="border-b border-neutral-200"
                >
                  <td className="py-2 pr-4 tabular-nums">{municipio.codigo}</td>
                  <td className="py-2">{municipio.nome}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>
          Piracicaba, código IBGE 3538709, é o município que dá nome à região
          imediata. Ainda não há página por município nesta base, a ausência é
          declarada aqui em vez de preenchida com conteúdo inventado.
        </p>
      </Secao>

      <Secao id="fonte" titulo="Fonte oficial e retrato">
        <p>
          A fonte é a API de Localidades do IBGE, a mesma fonte aprovada no
          catálogo do projeto como <code className="break-all">ibge-localidades</code>,
          com ficha no inventário de fontes oficiais. As três URLs abaixo
          foram conferidas ao vivo em 01/01/2027 (America/Sao_Paulo), todas
          com resposta HTTP 200, e a lista de municípios retornada é exatamente
          a da tabela acima, código e nome:
        </p>
        <Lista
          itens={urlsDaFonte.map((url) => (
            <a key={url} href={url} className={`${classeLink} break-all`}>
              {url}
            </a>
          ))}
        />
        <p>
          Esta página exibe um retrato datado dessa fonte, não uma consulta ao
          vivo a cada visita. Antes de qualquer nova publicação do piloto, a
          composição é reconferida na URL oficial e, se tiver mudado, o
          retrato desta página e o documento do piloto são atualizados no
          mesmo corte. A reconferência periódica do recorte é um compromisso
          registrado no documento, não uma promessa solta desta página.
        </p>
      </Secao>

      <Secao id="indicador" titulo="Indicador de cobertura, ainda desconhecido">
        <div className="rounded-lg border border-neutral-300 bg-white p-5">
          <p>
            <strong>Estado atual do indicador: desconhecido (unknown).</strong>{" "}
            O numerador do piloto ainda não foi medido contra carga, catálogo e
            coletas reais do recorte, então nenhum percentual é exibido.
            Valor ausente nunca é estimado, preenchido com zero nem
            reaproveitado de números nacionais como se fosse medição do
            piloto. Cobertura parcial, quando for medida, será dita como
            parcial, com os faltantes nomeados, nunca vendida como completa.
          </p>
        </div>
        <p>O estado por tipo de registro, neste corte, é o mesmo:</p>
        <Lista
          itens={[
            <>
              <strong>Cadastro de entes</strong> (tipo principal),
              desconhecido. O denominador são os 11 códigos do recorte, o
              numerador ainda não foi medido contra uma carga aplicada do
              recorte.
            </>,
            <>
              <strong>Fontes</strong> (tipo principal), desconhecido. Só a
              IBGE Localidades está aprovada no catálogo, conjuntos eleitorais
              do TSE seguem inventariados e não aprovados, sem aprovação por
              inferência.
            </>,
            <>
              <strong>Ingestão</strong> (tipo principal), desconhecido. O
              pipeline existe em âmbito nacional, coleta do recorte,
              agendamento real e banco provisionado seguem pendentes.
            </>,
            <>
              <strong>Páginas públicas</strong> (tipo complementar),
              desconhecido. Metodologia, fontes, correções e esta página do
              recorte existem, página por município ainda não, e o indicador
              medido ainda não acompanha conteúdo nenhum.
            </>,
          ]}
        />
        <p>
          Quando o numerador for medido, o indicador calculado passa a
          acompanhar cada conteúdo do piloto, com faltantes, duplicados e
          inesperados nomeados. Até lá, desconhecido é a resposta honesta, e
          é ela que fica publicada.
        </p>
      </Secao>

      <Secao id="criterios" titulo="Critérios de cobertura e qualidade, em resumo">
        <p>
          Cobertura mede presença contra um denominador vindo de fonte
          oficial, qualidade é um gate separado e nenhum percentual, sozinho,
          declara um registro publicável. O resumo abaixo não cria regra nova,
          em caso de divergência vale o documento do piloto citado nas
          referências:
        </p>
        <Lista
          itens={[
            <>
              <strong>Cadastro de entes</strong>, denominador são os 11 códigos
              IBGE do recorte, numerador são os municípios presentes no
              cadastro com código, nome e hierarquia para a UF. Versão em
              rascunho não conta como aprovada, vigência desconhecida é
              declarada como tal e nunca estimada, duplicidade de código é
              defeito nomeado.
            </>,
            <>
              <strong>Fontes</strong>, denominador são as fontes do catálogo
              aplicáveis ao piloto, cada uma com ficha, URL oficial e status
              explícito. Fonte inventariada não conta como aprovada, licença e
              atribuição ficam registradas e cobertura parcial da própria
              fonte é nomeada na ficha.
            </>,
            <>
              <strong>Ingestão</strong>, denominador são as coletas esperadas
              das fontes aprovadas na cadência registrada, numerador são as
              coletas íntegras com bruto e hash guardados, relatório de
              qualidade e carga ligada à proveniência. Falha de gate, rede ou
              validação produz alerta e nenhuma carga, nunca publicação
              parcial.
            </>,
            <>
              <strong>Páginas públicas</strong>, denominador são as páginas
              previstas do piloto, numerador são as páginas no ar exibindo só
              dado com fonte rastreável e o indicador junto do conteúdo.
              Página sem dado aprovado não entra no ar com conteúdo inventado,
              ausência é declarada na própria página.
            </>,
          ]}
        />
        <p>
          As regras do cálculo, completo só com correspondência exata, parcial
          sempre nomeado e desconhecido nunca virando número, estão no
          documento do piloto. A classificação de conteúdo e o tratamento de
          alegações estão na página de{" "}
          <Link href="/metodologia" className={classeLink}>
            metodologia
          </Link>
          , as fontes inventariadas na página de{" "}
          <Link href="/fontes" className={classeLink}>
            fontes
          </Link>{" "}
          e o canal de contestação na página de{" "}
          <Link href="/correcoes" className={classeLink}>
            correções
          </Link>
          .
        </p>
      </Secao>

      <Secao id="limitacoes" titulo="O que esta página não é">
        <Lista
          itens={[
            <>
              Não é o piloto no ar completo. Falta medir o numerador, publicar
              o indicador junto do conteúdo medido, criar a página de cada
              município e reconferir o recorte periodicamente, compromissos
              nomeados no documento do piloto.
            </>,
            <>
              Não publica dado de orçamento, saúde, educação ou eleição, nem
              compara ou ordena municípios. Nenhum número além do recorte e
              dos códigos oficiais aparece aqui.
            </>,
            <>
              Não substitui a fonte oficial. Para conferir a composição
              vigente da região imediata, use as URLs do IBGE acima, esta
              página é um retrato datado de 01/01/2027.
            </>,
          ]}
        />
      </Secao>

      <Referencias
        documentos={[
          {
            nome: "Piloto territorial, issue #15",
            status: "corte parcial, issue segue aberta",
            caminho: "docs/03-dados/piloto-territorial.md",
          },
          {
            nome: "Inventário de fontes oficiais, ficha ibge-localidades",
            status: "fonte aprovada no catálogo",
            caminho: "docs/06-fontes/inventario-fontes-oficiais.md",
          },
          {
            nome: "Catálogo de fontes e proveniência, issue #12",
            status: "corte parcial",
            caminho: "docs/03-dados/catalogo-fontes-proveniencia.md",
          },
        ]}
      />
    </PaginaPublica>
  );
}

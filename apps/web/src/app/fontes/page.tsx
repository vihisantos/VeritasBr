import type { Metadata } from "next";
import Link from "next/link";
import {
  Lista,
  PaginaPublica,
  Referencias,
  Secao,
} from "../_components/pagina-publica";

export const metadata: Metadata = {
  title: "Fontes | Veritas Brasil",
  description:
    "Fontes oficiais inventariadas, hierarquia de evidências e registro mínimo de proveniência do Veritas Brasil.",
};

const classeLinkExterno =
  "font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

export default function Fontes() {
  return (
    <PaginaPublica
      atual="/fontes"
      titulo="Fontes"
      resumo="Tudo que for publicado aponta para a fonte oficial de onde veio, com data de coleta e link de origem. Esta página resume a política de fontes e o inventário de fontes oficiais do projeto, sem afirmar dado que esta base ainda não publica."
    >
      <Secao id="hierarquia" titulo="Hierarquia orientadora de evidências">
        <p>
          A hierarquia depende do tipo de afirmação e não substitui avaliação
          de autenticidade, competência ou contexto (política de fontes e
          evidências, VB-DOC-005, proposta para revisão):
        </p>
        <ol className="flex list-decimal flex-col gap-2 pl-6">
          <li>Documentos e bases oficiais originais.</li>
          <li>
            Decisões judiciais, peças processuais públicas e registros
            administrativos.
          </li>
          <li>Relatórios de auditoria, fiscalização e órgãos de controle.</li>
          <li>
            Dados estatísticos e estudos acadêmicos com metodologia
            identificável.
          </li>
          <li>Jornalismo profissional com documentação e fontes identificadas.</li>
          <li>Outras fontes verificáveis, claramente qualificadas.</li>
        </ol>
        <p>
          Uma fonte oficial também pode conter erro, dado incompleto ou
          interpretação institucional. A origem oficial é identificada, não
          tratada como garantia automática de verdade.
        </p>
      </Secao>

      <Secao id="registro" titulo="Registro mínimo de evidência">
        <p>Sempre que aplicável, cada evidência registra:</p>
        <Lista
          itens={[
            "Identificador interno, título e entidade responsável.",
            "URL ou referência arquivística e tipo de documento.",
            "Data de publicação e de acesso ou coleta, e o período ao qual o dado se refere.",
            "Página, tabela, artigo ou trecho relevante, e o método de extração.",
            "Licença e condições de reutilização, integridade ou hash do arquivo preservado e observações sobre limitações.",
          ]}
        />
        <p>
          Dado quantitativo guarda unidade, moeda, período, abrangência,
          denominador, metodologia, revisão da série e transformações. Dado
          pessoal publicado na fonte não entra automaticamente: disponibilidade
          pública não elimina proteção de dados, finalidade, necessidade e
          segurança, e a coleta e exibição se limitam ao necessário ao
          interesse público legítimo (VB-DOC-005).
        </p>
      </Secao>

      <Secao id="inventario" titulo="Fontes oficiais inventariadas para a Etapa 1">
        <p>
          O inventário de fontes oficiais (VB-DOC-009, levantamento inicial
          sujeito a conferência antes de cada ingestão) recomenda para a
          ingestão inicial, nesta ordem:
        </p>
        <ol className="flex list-decimal flex-col gap-2 pl-6">
          <li>
            <strong>IBGE, API de Localidades</strong>, divisão territorial
            oficial e base do cadastro de entes federativos.{" "}
            <a
              href="https://servicodados.ibge.gov.br/api/docs/localidades"
              className={classeLinkExterno}
            >
              Documentação oficial da API de Localidades do IBGE
            </a>
            .
          </li>
          <li>
            <strong>Câmara dos Deputados, Dados Abertos</strong>, deputados,
            partidos, proposições e votações.{" "}
            <a
              href="https://dadosabertos.camara.leg.br/"
              className={classeLinkExterno}
            >
              Portal de dados abertos da Câmara dos Deputados
            </a>
            .
          </li>
          <li>
            <strong>Senado Federal, Dados Abertos Legislativos</strong>,
            senadores, mandatos e filiações.{" "}
            <a
              href="https://legis.senado.leg.br/dadosabertos"
              className={classeLinkExterno}
            >
              Dados abertos legislativos do Senado Federal
            </a>
            .
          </li>
          <li>
            <strong>dados.gov.br, API de catálogo</strong>, só metadados, para
            montar e auditar o catálogo de fontes.{" "}
            <a
              href="https://dados.gov.br/swagger-ui/index.html"
              className={classeLinkExterno}
            >
              Documentação da API do dados.gov.br
            </a>
            .
          </li>
          <li>
            <strong>Portal da Transparência do Governo Federal</strong>, um
            recorte pequeno e fechado como prova de ingestão federal, não a
            carga completa de despesas.{" "}
            <a
              href="https://api.portaldatransparencia.gov.br/swagger-ui/index.html"
              className={classeLinkExterno}
            >
              Documentação da API do Portal da Transparência
            </a>
            .
          </li>
        </ol>
        <p>
          Catalogadas, mas fora da ingestão inicial: TSE, exceto códigos
          oficiais de UF e município se o piloto precisar; TCU, com modelo
          jurídico e de proveniência maduros; e Diário Oficial da União, como
          evidência de publicação quando houver busca e armazenamento de
          documentos. O inventário não autoriza, por si só, a publicação de
          nenhum dado: cada ingestão precisa de proveniência registrada,
          validação, revisão de privacidade e indicador de cobertura.
        </p>
      </Secao>

      <Secao id="licencas" titulo="Licenças e incertezas nomeadas">
        <p>
          A regra prática do inventário é citar sempre a fonte oficial, a data
          de coleta e o link de origem, mesmo quando a licença não exige,
          porque atribuição é parte da rastreabilidade. A base legal comum
          registrada inclui a Lei de Acesso à Informação, a política de dados
          abertos do Executivo federal, a Lei do Governo Digital, a LGPD e a
          lei de direitos autorais.
        </p>
        <p>
          Incerteza registrada e não escondida: IBGE, Câmara, Senado e TCU
          não apresentaram, no levantamento, licença padrão nomeada anexada de
          forma geral aos dados, e a base de reuso é o regime federal de dados
          abertos mais os termos de cada portal. Licença, endereço e formato
          de cada fonte são reconferidos antes de cada ingestão, e mudança
          detectada gera registro de{" "}
          <Link
            href="/correcoes"
            className="font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
          >
            correção
          </Link>{" "}
          e reavaliação da fonte. Como o conteúdo é classificado está na
          página de{" "}
          <Link
            href="/metodologia"
            className="font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
          >
            metodologia
          </Link>
          .
        </p>
      </Secao>

      <Referencias
        documentos={[
          {
            nome: "Política de fontes e evidências (VB-DOC-005)",
            status: "proposta para revisão",
            caminho: "docs/02-editorial/politica-de-fontes.md",
          },
          {
            nome: "Inventário de fontes oficiais e licenças (VB-DOC-009)",
            status: "levantamento inicial sujeito a conferência",
            caminho: "docs/06-fontes/inventario-fontes-oficiais.md",
          },
          {
            nome: "Documento fundador (VB-DOC-001)",
            status: "proposta para revisão",
            caminho: "docs/00-fundacao/documento-fundador.md",
          },
        ]}
      />
    </PaginaPublica>
  );
}

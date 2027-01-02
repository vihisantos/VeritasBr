import type { Metadata } from "next";
import Link from "next/link";
import {
  Lista,
  PaginaPublica,
  Referencias,
  Secao,
} from "../_components/pagina-publica";
import { FormularioContestacao } from "./_components/formulario-contestacao";

export const metadata: Metadata = {
  title: "Correções | Veritas Brasil",
  description:
    "Política de correções, contestação e direito de resposta do Veritas Brasil, conforme os documentos do projeto.",
};

const classeLink =
  "font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

export default function Correcoes() {
  return (
    <PaginaPublica
      atual="/correcoes"
      titulo="Correções, contestação e direito de resposta"
      resumo="A própria plataforma permanece aberta à correção e à contestação fundamentada. Esta página resume a política de correções do projeto (VB-DOC-006, proposta para revisão) e declara o que ainda não existe nesta base."
    >
      <Secao id="principios" titulo="Princípios">
        <Lista
          itens={[
            "Corrigir erros com rapidez proporcional à gravidade.",
            "Não apagar silenciosamente o histórico de alterações relevantes.",
            "Oferecer canal acessível de contestação.",
            "Avaliar pedidos com base em evidências e direitos aplicáveis.",
            "Distinguir correção factual, atualização, esclarecimento, divergência interpretativa e pedido de remoção.",
          ]}
        />
        <p>
          Erros materiais são corrigidos com registro da data, descrição da
          alteração e, quando pertinente, explicação do impacto. Conteúdo
          contestado não é removido automaticamente: é revisado conforme
          evidências, direitos aplicáveis e a política de correções
          (VB-DOC-004).
        </p>
      </Secao>

      <Secao id="fluxo" titulo="Fluxo de contestação documentado">
        <ol className="flex list-decimal flex-col gap-2 pl-6">
          <li>
            Receber pedido com identificação do conteúdo contestado e
            justificativa.
          </li>
          <li>Confirmar recebimento e registrar protocolo.</li>
          <li>
            Avaliar a documentação apresentada e buscar fontes adicionais.
          </li>
          <li>
            Encaminhar a revisão a pessoa que não esteja em conflito de
            interesse.
          </li>
          <li>
            Decidir entre manter, corrigir, contextualizar, atualizar ou
            restringir o conteúdo quando houver fundamento jurídico.
          </li>
          <li>Informar a decisão e sua justificativa ao solicitante.</li>
          <li>
            Registrar a alteração e disponibilizar histórico público quando
            apropriado.
          </li>
        </ol>
      </Secao>

      <Secao id="resposta" titulo="Direito de resposta">
        <p>
          Pessoas e instituições mencionadas em conteúdo de interesse público
          terão canal para apresentar manifestação e documentos. A resposta é
          avaliada e, quando pertinente, vinculada ao conteúdo original com
          contexto e data. A existência de resposta não obriga a plataforma a
          adotar a versão apresentada (VB-DOC-006). Presunção de inocência e
          descrição precisa da etapa processual estão na página de{" "}
          <Link href="/metodologia" className={classeLink}>
            metodologia
          </Link>
          , e a evidência que sustenta cada conteúdo, na página de{" "}
          <Link href="/fontes" className={classeLink}>
            fontes
          </Link>
          .
        </p>
      </Secao>

      <Secao id="niveis" titulo="Níveis de alteração">
        <Lista
          itens={[
            <>
              <strong>Correção material</strong>, erro factual, numérico,
              nominal ou de atribuição.
            </>,
            <>
              <strong>Atualização</strong>, fato novo que altera a situação
              conhecida.
            </>,
            <>
              <strong>Esclarecimento</strong>, contexto adicional sem mudança
              da conclusão central.
            </>,
            <>
              <strong>Retificação jurídica</strong>, alteração da situação
              processual ou decisão.
            </>,
            <>
              <strong>Restrição ou remoção</strong>, medida excepcional,
              fundamentada em obrigação legal, risco relevante ou direito
              aplicável.
            </>,
          ]}
        />
        <p>
          O registro de correção indica data, natureza do erro, alteração
          efetuada e responsável editorial ou unidade revisora. Dados pessoais
          de solicitantes e informações protegidas não são expostos.
        </p>
      </Secao>

      <Secao id="canal" titulo="Preparar uma contestação, canal de envio ainda não provisionado">
        <p>
          Sendo direto: o canal público de envio da contestação ainda não
          está provisionado nesta base, e nenhum endereço de contato é
          inventado aqui. Publicar o canal, com confirmação de recebimento e
          protocolo conforme o fluxo acima, segue trabalho seguinte nomeado,
          antes de conteúdo contestável entrar no ar nesta base. O que esta
          página já faz é ajudar a preparar o pedido de forma estruturada,
          gerando um texto pronto para copiar, sem enviar nem armazenar
          nada.
        </p>
        <FormularioContestacao />
      </Secao>

      <Referencias
        documentos={[
          {
            nome: "Política de correções, contestação e direito de resposta (VB-DOC-006)",
            status: "proposta para revisão",
            caminho: "docs/02-editorial/politica-de-correcoes.md",
          },
          {
            nome: "Política editorial e metodologia de apuração (VB-DOC-004)",
            status: "proposta para revisão",
            caminho: "docs/02-editorial/politica-editorial.md",
          },
          {
            nome: "Princípios institucionais (VB-DOC-002)",
            status: "proposta para revisão",
            caminho: "docs/00-fundacao/principios-institucionais.md",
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

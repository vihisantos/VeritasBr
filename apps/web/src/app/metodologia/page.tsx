import type { Metadata } from "next";
import Link from "next/link";
import {
  Lista,
  PaginaPublica,
  Referencias,
  Secao,
} from "../_components/pagina-publica";

export const metadata: Metadata = {
  title: "Metodologia | Veritas Brasil",
  description:
    "Como o Veritas Brasil classifica conteúdo, apura, trata processos e declara cobertura, conforme os documentos do projeto.",
};

export default function Metodologia() {
  return (
    <PaginaPublica
      atual="/metodologia"
      titulo="Metodologia"
      resumo="Como o conteúdo é classificado e apurado, com os mesmos critérios para todos os partidos, governos e agentes públicos. Esta página resume os documentos do projeto, vários ainda em proposta para revisão, e não cria regra nova."
    >
      <Secao id="categorias" titulo="Fato separado de alegação e opinião">
        <p>
          Todo conteúdo é classificado pela sua natureza, conforme a política
          editorial e metodologia de apuração (VB-DOC-004, proposta para
          revisão):
        </p>
        <Lista
          itens={[
            <>
              <strong>Fato documentado</strong>, informação sustentada por
              registro ou evidência verificável.
            </>,
            <>
              <strong>Alegação</strong>, afirmação atribuída a uma pessoa,
              órgão ou documento, ainda não estabelecida como fato.
            </>,
            <>
              <strong>Análise</strong>, interpretação baseada em evidências e
              método explicitado.
            </>,
            <>
              <strong>Opinião</strong>, avaliação subjetiva identificada como
              tal.
            </>,
            <>
              <strong>Estimativa</strong>, cálculo sujeito a premissas,
              intervalo e margem de incerteza.
            </>,
            <>
              <strong>Informação não verificada</strong>, conteúdo em
              apuração que não pode ser apresentado como conclusão.
            </>,
          ]}
        />
        <p>
          Investigação ou denúncia não equivale a condenação, como registra o
          documento fundador (VB-DOC-001). Alegação sem dados suficientes é
          classificada como não verificável no momento, não como falsa por
          padrão.
        </p>
      </Secao>

      <Secao id="apuracao" titulo="Processo de apuração">
        <p>O processo editorial documentado no VB-DOC-004 segue estes passos:</p>
        <ol className="flex list-decimal flex-col gap-2 pl-6">
          <li>Registrar a pergunta ou afirmação que motivou a apuração.</li>
          <li>Identificar a fonte primária e fontes independentes pertinentes.</li>
          <li>
            Preservar cópias, identificadores ou referências dos documentos
            consultados.
          </li>
          <li>Verificar autoria, data, contexto, integridade e abrangência.</li>
          <li>
            Buscar evidências que confirmem e que contrariem a hipótese
            inicial.
          </li>
          <li>Consultar pessoas ou instituições mencionadas quando apropriado.</li>
          <li>
            Revisar linguagem, precisão jurídica, privacidade e risco de dano.
          </li>
          <li>
            Publicar conclusão proporcional às evidências, com limitações
            explícitas.
          </li>
          <li>Manter canal de contestação e histórico de atualizações.</li>
        </ol>
        <p>
          As fontes usadas e o registro mínimo de evidência estão na página de{" "}
          <Link
            href="/fontes"
            className="font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
          >
            fontes
          </Link>
          . Correção, contestação e direito de resposta estão na página de{" "}
          <Link
            href="/correcoes"
            className="font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
          >
            correções
          </Link>
          .
        </p>
      </Secao>

      <Secao id="processos" titulo="Processos, presunção de inocência e resposta">
        <p>
          A terminologia acompanha a fonte oficial e a etapa processual,
          diferenciando investigação, indiciamento, denúncia oferecida,
          denúncia recebida, ação em curso, condenação recorrível, decisão
          definitiva, absolvição, arquivamento e anulação. Culpa não é
          inferida de investigação, indiciamento ou denúncia, e o registro é
          atualizado quando há recurso, reforma ou anulação (VB-DOC-004).
        </p>
        <p>
          Presunção de inocência, descrição precisa da etapa de investigações
          e processos, canal de contestação e direito de resposta são
          princípios institucionais do projeto (VB-DOC-002, proposta para
          revisão). Comparações entre governos explicitam período, território,
          indicador, fonte, valores nominais ou corrigidos, população,
          mudanças de metodologia e limitações de atribuição causal, sem nota
          geral nem ranking de mérito político (VB-DOC-004).
        </p>
      </Secao>

      <Secao id="cobertura" titulo="Cobertura parcial, dita como parcial">
        <p>
          Lacunas documentais são identificadas, e ausência de registro
          localizado não é prova de que um fato não ocorreu (VB-DOC-001).
          Incerteza, divergência e ausência de dados não são escondidas, e
          correlação não é apresentada como causalidade (VB-DOC-002). Valor
          ausente nunca é estimado nem preenchido.
        </p>
        <p>
          Um exemplo concreto, ainda fora desta base web, que não publica dado
          nenhum por enquanto: a coleta de referência do cadastro de entes
          federativos na fonte oficial do IBGE, registrada em 01/01/2027,
          carregou 5.570 municípios de 5.571 registros do endpoint de
          municípios. A diferença é uma exclusão nomeada, a localidade
          Brasília (código 5300108), que não vira município nem duplica o
          Distrito Federal. As versões dessa carga entraram como rascunho,
          nada foi declarado aprovado nem publicável, e a vigência histórica
          de cada ente segue desconhecida e declarada como tal, nunca
          estimada.
        </p>
      </Secao>

      <Secao id="busca" titulo="Busca de entes, sem ranking">
        <p>
          A busca pública de entes por nome ou código IBGE fica em{" "}
          <Link href="/busca" className="font-medium text-emerald-900 underline decoration-emerald-700 underline-offset-4 hover:bg-emerald-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800">
            Busca
          </Link>{" "}
          e consulta no servidor o cadastro servido pela API pública de
          entes, sem provedor novo e sem campo decorativo. Não há
          ranking nem pontuação, os resultados seguem a ordem do
          cadastro, com os mesmos critérios para todos os entes, e a
          cobertura parcial é declarada ao lado do resultado.
        </p>
        <p>
          Resultado vazio significa nenhum ente correspondente no
          cadastro servido, nunca inexistência na fonte oficial, e
          exclusão nomeada correspondente ao termo, como Brasília, é
          dita como exclusão. A ADR 0005, aprovada em 01/01/2027, segue
          definindo a direção para busca textual ampla, no próprio
          banco relacional quando ele for aprovado para produção, com
          motor dedicado só com gatilho medido e comparação verificada
          aprovada. Busca sobre dados ingeridos além do cadastro de
          entes e o canal de contestação seguem como restante da issue
          #14.
        </p>
      </Secao>

      <Referencias
        documentos={[
          {
            nome: "Documento fundador (VB-DOC-001)",
            status: "proposta para revisão",
            caminho: "docs/00-fundacao/documento-fundador.md",
          },
          {
            nome: "Princípios institucionais (VB-DOC-002)",
            status: "proposta para revisão",
            caminho: "docs/00-fundacao/principios-institucionais.md",
          },
          {
            nome: "Política editorial e metodologia de apuração (VB-DOC-004)",
            status: "proposta para revisão",
            caminho: "docs/02-editorial/politica-editorial.md",
          },
          {
            nome: "Cadastro de entes federativos, issue #11",
            status: "versões da carga em rascunho",
            caminho: "docs/03-dados/cadastro-entes-federativos.md",
          },
          {
            nome: "ADR 0005, provedor de busca",
            status: "aprovada em 01/01/2027",
            caminho: "docs/04-tecnologia/adr/0005-provedor-de-busca.md",
          },
        ]}
      />
    </PaginaPublica>
  );
}

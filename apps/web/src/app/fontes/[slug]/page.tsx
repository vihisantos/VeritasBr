import type { Metadata } from "next";
import Link from "next/link";
import { PaginaPublica, Secao } from "../../_components/pagina-publica";
import {
  buscarFonte,
  ROTULO_STATUS_FONTE,
  ROTULO_TIPO_FONTE,
  type FonteDetalhe,
} from "@/lib/fontes-api";

// A ficha é conferida na API a cada visita, nunca congelada no
// build, senão status e indisponibilidade ficariam velhos na página.
export const dynamic = "force-dynamic";

const classeLink =
  "font-medium text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const resultado = await buscarFonte(slug);
  // Estado de erro ou indisponível não é ficha indexável, enquanto o
  // status HTTP próprio é follow-up nomeado, como na página de ente.
  return {
    title:
      resultado.estado === "ok"
        ? `${resultado.fonte.name} | Fontes | Veritas Brasil`
        : "Ficha de fonte | Veritas Brasil",
    description:
      "Ficha pública de fonte do catálogo servido pela API própria, com status real, cobertura, licença, periodicidade e limitações conhecidas.",
    ...(resultado.estado === "ok"
      ? {}
      : { robots: { index: false, follow: false } }),
  };
}

function Linha({
  rotulo,
  children,
}: {
  rotulo: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1 border-b border-neutral-200 py-3 sm:flex-row sm:gap-6">
      <dt className="font-semibold text-neutral-900 sm:w-48 sm:shrink-0">
        {rotulo}
      </dt>
      <dd className="min-w-0 break-words text-neutral-800">{children}</dd>
    </div>
  );
}

const ROTULO_AUSENCIA: Record<string, string> = {
  not_confirmed_in_inventory: "ainda não confirmado no inventário",
  not_declared_in_catalog: "não declarado no catálogo conferido",
};

function ausencia(motivo: string | null): React.ReactNode {
  if (motivo === null) {
    return "Ausente sem motivo registrado, nenhum valor é presumido.";
  }
  const rotulo = ROTULO_AUSENCIA[motivo];
  return (
    <>
      Ausente, {rotulo ?? "motivo registrado no catálogo"} (
      <code className="break-words">{motivo}</code>). Nenhum valor é
      estimado nem preenchido.
    </>
  );
}

function Cobertura({ fonte }: { fonte: FonteDetalhe }) {
  const { coverage } = fonte;
  if (coverage.status === "partial") {
    return (
      <>
        <p>
          Cobertura parcial, dita como parcial, nunca vendida como
          completa. {coverage.missing_description}. São{" "}
          {coverage.observed_records?.toLocaleString("pt-BR")} de{" "}
          {coverage.expected_records?.toLocaleString("pt-BR")} registros,
          com Brasília como exclusão nomeada.
        </p>
        <p>Abrangência registrada, {coverage.scope_description}.</p>
        {coverage.expected_total_reference !== null && (
          <p>
            Referência do total esperado,{" "}
            <code className="break-all">
              {coverage.expected_total_reference}
            </code>
            .
          </p>
        )}
      </>
    );
  }
  return (
    <>
      <p>
        Cobertura desconhecida, não avaliada. Nenhuma contagem é afirmada
        nem estimada para esta fonte neste corte.
      </p>
      <p>Abrangência registrada, {coverage.scope_description}.</p>
    </>
  );
}

function RotuloEAtribuicao({ fonte }: { fonte: FonteDetalhe }) {
  const aprovada = fonte.status === "approved_initial_ingestion";
  if (aprovada && fonte.public_label.available) {
    return (
      <>
        <p>
          Atribuição pública de catálogo disponível para esta fonte
          aprovada para ingestão inicial. Ela identifica a fonte no
          catálogo e não é rótulo de dado publicado.
        </p>
        <p>
          Rótulo de dado publicado indisponível nesta interface, ele exige
          o registro de proveniência com coleta registrada (
          <code className="break-words">
            {fonte.public_label.published_data_label_reason}
          </code>
          ). Nenhuma coleta, hash ou transformação é fabricado aqui.
        </p>
      </>
    );
  }
  return (
    <>
      <p>
        Fonte {ROTULO_STATUS_FONTE[fonte.status].toLowerCase()}, não
        aprovada para publicação nesta base. Estar no catálogo e ter ficha
        pública não autoriza publicar dado dela, e nenhum dado desta fonte
        é apresentado como publicado a partir desta ficha.
      </p>
      <p>
        Sem atribuição pública de catálogo e sem rótulo de dado publicado
        (
        <code className="break-words">{fonte.public_label.reason}</code>).
        Só fonte aprovada para ingestão inicial sustenta atribuição de
        catálogo, e o rótulo de um dado publicado exige ainda proveniência
        com coleta registrada.
      </p>
    </>
  );
}

function Ficha({ fonte }: { fonte: FonteDetalhe }) {
  return (
    <>
      <Secao id="ficha" titulo="Ficha da fonte">
        <dl>
          <Linha rotulo="Status">
            {ROTULO_STATUS_FONTE[fonte.status]} (
            <code className="break-words">{fonte.status}</code>)
          </Linha>
          <Linha rotulo="Publicador">{fonte.publisher}</Linha>
          <Linha rotulo="Tipo">{ROTULO_TIPO_FONTE[fonte.kind]}</Linha>
          <Linha rotulo="Identificador no catálogo">
            <code className="break-words">{fonte.slug}</code>
          </Linha>
          {fonte.parent_slug !== null && (
            <Linha rotulo="Fonte-mãe">
              <Link
                href={`/fontes/${encodeURIComponent(fonte.parent_slug)}`}
                className={classeLink}
              >
                <code className="break-words">{fonte.parent_slug}</code>
              </Link>
              , conjunto pertencente a esta fonte-mãe no catálogo.
            </Linha>
          )}
          <Linha rotulo="Escopo">{fonte.scope_description}</Linha>
          <Linha rotulo="Endereço oficial">
            {fonte.official_url !== null ? (
              <a
                href={fonte.official_url}
                rel="noreferrer"
                className={`${classeLink} break-all`}
              >
                {fonte.official_url}
              </a>
            ) : (
              ausencia(fonte.url_absence_reason)
            )}
          </Linha>
          <Linha rotulo="Licença">
            {fonte.license_summary ?? ausencia(fonte.license_absence_reason)}
          </Linha>
          <Linha rotulo="Periodicidade">
            {fonte.update_frequency ??
              ausencia(fonte.update_frequency_absence_reason)}
          </Linha>
          <Linha rotulo="Limitações conhecidas">
            {fonte.known_limitations ??
              "Nenhuma limitação registrada nesta ficha, o que não afirma ausência de limitação."}
          </Linha>
          <Linha rotulo="Documento que sustenta a entrada">
            <code className="break-all">{fonte.doc_ref}</code>
          </Linha>
        </dl>
      </Secao>

      <Secao id="cobertura" titulo="Cobertura">
        <Cobertura fonte={fonte} />
      </Secao>

      <Secao id="atribuicao" titulo="Atribuição e rótulo de dado publicado">
        <RotuloEAtribuicao fonte={fonte} />
        <p>
          Voltar ao{" "}
          <Link href="/fontes" className={classeLink}>
            catálogo de fontes
          </Link>{" "}
          para ver o status de todas as entradas servidas pela API própria.
        </p>
      </Secao>
    </>
  );
}

function Aviso({
  titulo,
  children,
}: {
  titulo: string;
  children: React.ReactNode;
}) {
  return (
    <Secao id="aviso" titulo={titulo}>
      {children}
      <p>
        Ver o{" "}
        <Link href="/fontes" className={classeLink}>
          catálogo de fontes
        </Link>{" "}
        servido pela API própria, quando ele estiver disponível.
      </p>
    </Secao>
  );
}

export default async function PaginaFonte({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const resultado = await buscarFonte(slug);

  if (resultado.estado === "ok") {
    const { fonte } = resultado;
    return (
      <PaginaPublica
        atual="/fontes"
        titulo={fonte.name}
        resumo={`Ficha pública servida pela API própria. Status, ${ROTULO_STATUS_FONTE[fonte.status].toLowerCase()}, com cobertura, licença, periodicidade e limitações como estão no catálogo.`}
      >
        <Ficha fonte={fonte} />
      </PaginaPublica>
    );
  }

  if (resultado.estado === "slug_invalido") {
    return (
      <PaginaPublica
        atual="/fontes"
        titulo="Identificador de fonte inválido"
        resumo="O identificador informado está fora do formato aceito para fonte do catálogo."
      >
        <Aviso titulo="Formato aceito">
          <p>
            Identificadores de fonte usam letras minúsculas, dígitos e
            hífens entre trechos, como os exibidos no catálogo. Nenhuma
            fonte é inventada a partir de identificador parecido.
          </p>
        </Aviso>
      </PaginaPublica>
    );
  }

  if (resultado.estado === "nao_encontrada") {
    return (
      <PaginaPublica
        atual="/fontes"
        titulo="Fonte não encontrada"
        resumo="Este identificador não consta no catálogo de fontes servido."
      >
        <Aviso titulo="Fora do catálogo servido">
          <p>
            A API própria respondeu que este identificador está fora do
            catálogo de fontes. Confira o identificador e tente de novo.
            Nenhuma fonte, status ou cobertura é estimado a partir de nome
            parecido.
          </p>
        </Aviso>
      </PaginaPublica>
    );
  }

  return (
    <PaginaPublica
      atual="/fontes"
      titulo="Ficha de fonte indisponível"
      resumo="Não foi possível carregar a ficha desta fonte agora, e nenhum status é exibido sem a resposta conferida da API própria."
    >
      <Aviso titulo="Ficha indisponível neste momento">
        {resultado.estado === "nao_configurada" ? (
          <p>
            O serviço de dados de fontes ainda não está configurado neste
            ambiente. Sem a API configurada, esta página não exibe status,
            cobertura, licença nem endereço de memória.
          </p>
        ) : (
          <p>
            O serviço de dados de fontes não respondeu com uma ficha válida
            e conferida agora. Isso não afirma que a fonte não exista nem
            qual é o status dela, só que a ficha não está disponível para
            publicação neste momento.
          </p>
        )}
        <p>Tente novamente mais tarde para ver a ficha servida.</p>
      </Aviso>
    </PaginaPublica>
  );
}

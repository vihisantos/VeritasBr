import type { Metadata } from "next";
import Link from "next/link";
import {
  buscarEnte,
  rotaDoEnte,
  ROTULO_TIPO,
  type EnteDetalhe,
} from "@/lib/entes-api";
import { Secao } from "../../_components/pagina-publica";
import { AvisoEnte, classeLinkEnte, MolduraEnte } from "../_components/moldura-ente";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ codigo: string }>;
}): Promise<Metadata> {
  const { codigo } = await params;
  // Código refletido no título só no formato válido, sem teto nenhum
  // código informado vira título gigante.
  const limpo = codigo.trim().toLowerCase();
  const titulo =
    limpo === "uniao" || /^\d{2}$/.test(limpo) || /^\d{7}$/.test(limpo)
      ? `Ente ${limpo} | Veritas Brasil`
      : "Ente federativo | Veritas Brasil";
  // Estado de erro ou indisponível não é página de ente indexável,
  // enquanto o status HTTP próprio é follow-up nomeado.
  const resultado = await buscarEnte(codigo);
  return {
    title: titulo,
    description:
      "Página pública de ente federativo com a fonte oficial ao lado do dado e cobertura parcial declarada.",
    ...(resultado.estado === "ok"
      ? {}
      : { robots: { index: false, follow: false } }),
  };
}

function formatarColeta(iso: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "long",
    timeStyle: "short",
    timeZone: "America/Sao_Paulo",
  }).format(new Date(iso));
}

function Linha({ rotulo, children }: { rotulo: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1 border-b border-neutral-200 py-3 sm:flex-row sm:gap-6">
      <dt className="font-semibold text-neutral-900 sm:w-48 sm:shrink-0">
        {rotulo}
      </dt>
      <dd className="min-w-0 break-words text-neutral-800">{children}</dd>
    </div>
  );
}

function vigencia(): string {
  // A vigência só é aceita na forma ausente do contrato, desconhecida
  // e nunca estimada. Vigência inventada recusa a resposta inteira.
  return "Desconhecida. A fonte não informou vigência, e nenhum período é estimado aqui.";
}

function Detalhe({ ente }: { ente: EnteDetalhe }) {
  const rotaPai = ente.parent ? rotaDoEnte(ente.parent) : null;
  const hashes = Object.entries(ente.proveniencia.content_sha256);
  return (
    <>
      <Secao id="dados-do-ente" titulo="Dados do ente">
        <dl>
          <Linha rotulo="Nome oficial">{ente.official_name}</Linha>
          <Linha rotulo="Tipo">{ROTULO_TIPO[ente.type_code]}</Linha>
          {ente.short_name !== null && (
            <Linha rotulo="Sigla">{ente.short_name}</Linha>
          )}
          <Linha rotulo="Código IBGE">
            {ente.ibge_code ??
              "Sem código IBGE. A União é acessada pelo alias declarado uniao, nenhum código foi inventado para ela."}
          </Linha>
          <Linha rotulo="Ente pai">
            {ente.parent === null ? (
              "Nenhum, este é o ente de topo da hierarquia servida."
            ) : rotaPai !== null ? (
              <Link href={rotaPai} className={classeLinkEnte}>
                {ente.parent.official_name}
                {ente.parent.ibge_code !== null
                  ? ` (${ente.parent.ibge_code})`
                  : ""}
              </Link>
            ) : (
              ente.parent.official_name
            )}
          </Linha>
          <Linha rotulo="Entes filhos no cadastro">
            {ente.children_count.toLocaleString("pt-BR")}
          </Linha>
          <Linha rotulo="Vigência">{vigencia()}</Linha>
        </dl>
        {ente.alias_note !== null && <p>{ente.alias_note}</p>}
      </Secao>

      <Secao id="fonte-e-cobertura" titulo="Fonte e cobertura">
        <p>
          Fonte oficial, {ente.proveniencia.source_name}, coletada em{" "}
          {formatarColeta(ente.proveniencia.collected_at)} (horário de
          Brasília).
        </p>
        <ul className="flex list-disc flex-col gap-2 pl-6">
          {ente.proveniencia.source_urls.map((url) => (
            <li key={url}>
              <a
                href={url}
                rel="noreferrer"
                className={`${classeLinkEnte} break-all`}
              >
                {url}
              </a>
            </li>
          ))}
        </ul>
        <p>{ente.cobertura.text}</p>
        {ente.cobertura.excluded.length > 0 && (
          <ul className="flex list-disc flex-col gap-2 pl-6">
            {ente.cobertura.excluded.map((excluido) => (
              <li key={excluido.ibge_code}>
                Exclusão nomeada, {excluido.name} ({excluido.ibge_code}),{" "}
                {excluido.reason}.
              </li>
            ))}
          </ul>
        )}
        <p>Nota de cobertura da coleta, {ente.proveniencia.coverage_note}.</p>
        {hashes.length > 0 && (
          <details>
            <summary className="cursor-pointer font-medium text-emerald-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800">
              Hashes do conteúdo coletado (sha256)
            </summary>
            <ul className="mt-3 flex list-disc flex-col gap-2 pl-6 text-sm">
              {hashes.map(([url, hash]) => (
                <li key={url} className="break-all">
                  {url}, <code>{hash}</code>
                </li>
              ))}
            </ul>
          </details>
        )}
      </Secao>
    </>
  );
}

export default async function PaginaEnte({
  params,
}: {
  params: Promise<{ codigo: string }>;
}) {
  const { codigo } = await params;
  const resultado = await buscarEnte(codigo);

  if (resultado.estado === "ok") {
    const { ente } = resultado;
    return (
      <MolduraEnte
        atual={ente.official_name}
        titulo={ente.official_name}
        resumo={`${ROTULO_TIPO[ente.type_code]} no cadastro de entes federativos, com a fonte oficial e a cobertura declaradas ao lado do dado.`}
      >
        <Detalhe ente={ente} />
      </MolduraEnte>
    );
  }

  if (resultado.estado === "excluido_nomeado") {
    const { excluido, enteDistrital } = resultado;
    const rotaDistrital = rotaDoEnte(enteDistrital);
    return (
      <MolduraEnte
        atual="Exclusão nomeada"
        titulo="Ente não servido, exclusão nomeada"
        resumo="Este código consta como exclusão nomeada da cobertura, não como ente do cadastro servido."
      >
        <AvisoEnte titulo="Por que este código não é um ente aqui">
          <p>
            {excluido.name} ({excluido.ibge_code}) não é ente servido,{" "}
            {excluido.reason}.
          </p>
          <p>
            O ente distrital correspondente é o{" "}
            {rotaDistrital !== null ? (
              <Link href={rotaDistrital} className={classeLinkEnte}>
                {enteDistrital.official_name} ({enteDistrital.ibge_code})
              </Link>
            ) : (
              `${enteDistrital.official_name} (${enteDistrital.ibge_code})`
            )}
            . Cobertura parcial é dita como parcial, e nenhuma página é
            inventada para a exclusão.
          </p>
        </AvisoEnte>
      </MolduraEnte>
    );
  }

  if (resultado.estado === "codigo_invalido") {
    return (
      <MolduraEnte
        atual="Código inválido"
        titulo="Código inválido"
        resumo="O código informado está fora do formato aceito para ente federativo."
      >
        <AvisoEnte titulo="Formatos aceitos">
          <p>
            O código informado está fora do formato IBGE de unidade
            federativa ou de município, e também não é o alias da União.
          </p>
          <p>
            Use o código IBGE de unidade federativa com 2 dígitos, o código
            IBGE de município com 7 dígitos, ou o alias{" "}
            <Link href="/entes/uniao" className={classeLinkEnte}>
              uniao
            </Link>{" "}
            para a União, que não tem código IBGE.
          </p>
        </AvisoEnte>
      </MolduraEnte>
    );
  }

  if (resultado.estado === "nao_encontrado") {
    return (
      <MolduraEnte
        atual="Ente não encontrado"
        titulo="Ente não encontrado"
        resumo="Este código não consta no cadastro de entes servido."
      >
        <AvisoEnte titulo="Fora do cadastro servido">
          <p>
            Este código não consta no cadastro de entes servido com
            proveniência.
          </p>
          <p>
            Confira o código IBGE e tente de novo. Nenhum ente é estimado ou
            preenchido a partir de código parecido.
          </p>
        </AvisoEnte>
      </MolduraEnte>
    );
  }

  return (
    <MolduraEnte
      atual="Dado indisponível"
      titulo="Dado indisponível"
      resumo="Não foi possível carregar o dado deste ente agora, e nada é exibido sem a fonte ao lado."
    >
      <AvisoEnte titulo="Dado indisponível neste momento">
        {resultado.estado === "nao_configurada" ? (
          <p>
            O serviço de dados de entes ainda não está configurado neste
            ambiente. Sem a API configurada, esta página não inventa nome,
            código nem cobertura.
          </p>
        ) : (
          <p>
            O serviço de dados de entes não respondeu com um dado válido e
            com proveniência. Isso não afirma que o ente não exista, só que
            o dado não está disponível para publicação agora.
          </p>
        )}
        <p>
          Tente novamente mais tarde. A metodologia e as fontes do projeto
          seguem nas páginas públicas acima.
        </p>
      </AvisoEnte>
    </MolduraEnte>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import { Secao } from "../_components/pagina-publica";
import { classeLinkEnte, MolduraEnte } from "../entes/_components/moldura-ente";
import {
  buscarEntesPorTermo,
  LIMITE_RESULTADOS_BUSCA,
  ROTULO_TIPO,
  rotaDoEnte,
  termoBuscaValido,
  type ResultadoBuscaEntes,
} from "@/lib/entes-api";

interface PropriedadesBusca {
  searchParams: Promise<{ q?: string | string[] }>;
}

export async function generateMetadata({
  searchParams,
}: PropriedadesBusca): Promise<Metadata> {
  const { q } = await searchParams;
  return {
    title: "Busca de entes federativos | Veritas Brasil",
    description:
      "Busca pública de entes federativos por nome ou código IBGE, com fonte oficial e cobertura parcial declaradas.",
    // Resultado de busca não é página para indexar.
    robots: q === undefined ? undefined : { index: false, follow: false },
  };
}

function formatarColeta(iso: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "long",
    timeStyle: "short",
    timeZone: "America/Sao_Paulo",
  }).format(new Date(iso));
}

function FormularioBusca({
  termo,
  invalido,
}: {
  termo: string;
  invalido: boolean;
}) {
  return (
    <form action="/busca" method="get" className="flex flex-col gap-3">
      <label htmlFor="termo-busca" className="font-semibold text-neutral-900">
        Nome do ente ou código IBGE
      </label>
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          id="termo-busca"
          name="q"
          type="search"
          defaultValue={termo.slice(0, 80)}
          placeholder="Exemplo, Piracicaba, São Paulo ou 3538709"
          autoComplete="off"
          spellCheck={false}
          maxLength={80}
          aria-invalid={invalido}
          aria-describedby={
            invalido ? "dica-busca erro-busca" : "dica-busca"
          }
          className="w-full rounded border border-neutral-400 bg-white px-3 py-2 text-neutral-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
        />
        <button
          type="submit"
          className="shrink-0 rounded bg-emerald-900 px-4 py-2 font-medium text-white hover:bg-emerald-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
        >
          Buscar
        </button>
      </div>
      <p id="dica-busca" className="text-sm text-neutral-700">
        Pelo menos 3 caracteres do nome, com ou sem acento, ou o código
        IBGE exato de 2 ou 7 dígitos. A busca roda no servidor sobre o
        cadastro de entes, sem ranking e sem pontuação.
      </p>
      {invalido && (
        <p id="erro-busca" role="alert" className="text-sm font-medium text-red-800">
          Termo inválido ou curto demais. Informe pelo menos 3 caracteres
          do nome, só com letras, números, espaço, hífen, apóstrofo ou
          ponto, ou um código IBGE de 2 ou 7 dígitos.
        </p>
      )}
    </form>
  );
}

function ProvenienciaBusca({
  resultado,
}: {
  resultado: Extract<ResultadoBuscaEntes, { estado: "ok" }>;
}) {
  const { proveniencia, cobertura } = resultado;
  return (
    <Secao id="fonte-busca" titulo="Fonte e cobertura desta busca">
      <p>
        Fonte oficial, {proveniencia.source_name}, coleta de{" "}
        {formatarColeta(proveniencia.collected_at)} (horário de Brasília).
        URLs da coleta,{" "}
        {proveniencia.source_urls.map((url, indice) => (
          <span key={url}>
            {indice > 0 && " e "}
            <code className="break-all">{url}</code>
          </span>
        ))}
        .
      </p>
      <p>
        {cobertura.text}. A cobertura é parcial e é dita como parcial,
        5.570 de 5.571 localidades do endpoint de municípios servidas
        como município, com Brasília como exclusão nomeada porque não é
        município, o ente distrital é o Distrito Federal. Resultado
        vazio significa nenhum ente correspondente no cadastro servido,
        nunca inexistência na fonte oficial.
      </p>
      <p>
        A lista consultada pode vir do cache do servidor por até uma
        hora. A página de cada ente confere o dado ao vivo, com a
        proveniência completa e os hashes da coleta.
      </p>
    </Secao>
  );
}

function Resultados({
  resultado,
}: {
  resultado: Extract<ResultadoBuscaEntes, { estado: "ok" }>;
}) {
  const { resultados, totalResultados, excluidoCorrespondente } = resultado;
  return (
    <>
      <Secao id="resultados-busca" titulo="Resultados">
        {totalResultados === 0 ? (
          <p>
            Nenhum ente do cadastro servido corresponde ao termo. Isso
            não afirma que o ente não exista na fonte oficial, a
            cobertura do cadastro é parcial e declarada abaixo. Confira
            a grafia ou tente um trecho menor do nome.
          </p>
        ) : (
          <>
            <p>
              {totalResultados}{" "}
              {totalResultados === 1
                ? "ente corresponde"
                : "entes correspondem"}{" "}
              ao termo no cadastro servido, na ordem do cadastro, sem
              ranking nem pontuação.
              {totalResultados > LIMITE_RESULTADOS_BUSCA &&
                ` Mostrando os primeiros ${LIMITE_RESULTADOS_BUSCA}, refine o termo para ver os demais.`}
            </p>
            <ul className="flex flex-col gap-3">
              {resultados.map((ente) => {
                const rota = rotaDoEnte(ente);
                return (
                  <li
                    key={ente.ibge_code ?? "uniao"}
                    className="rounded-lg border border-neutral-300 bg-white p-4"
                  >
                    {rota !== null ? (
                      <Link href={rota} className={classeLinkEnte}>
                        {ente.official_name}
                      </Link>
                    ) : (
                      <span className="font-medium text-neutral-900">
                        {ente.official_name}
                      </span>
                    )}
                    <p className="mt-1 text-sm text-neutral-700">
                      {ROTULO_TIPO[ente.type_code]}
                      {ente.sigla_uf !== null &&
                        ente.type_code === "municipality" &&
                        ` em ${ente.sigla_uf}`}
                      {ente.short_name !== null && `, sigla ${ente.short_name}`}
                      {ente.ibge_code !== null
                        ? `, código IBGE ${ente.ibge_code}`
                        : ", sem código IBGE, acessada pelo alias uniao"}
                    </p>
                  </li>
                );
              })}
            </ul>
          </>
        )}
        {excluidoCorrespondente !== null && (
          <p>
            Exclusão nomeada correspondente ao termo,{" "}
            {excluidoCorrespondente.name} (código{" "}
            {excluidoCorrespondente.ibge_code}).{" "}
            {excluidoCorrespondente.reason}. Veja a página do{" "}
            <Link href="/entes/53" className={classeLinkEnte}>
              Distrito Federal
            </Link>
            .
          </p>
        )}
      </Secao>
      <ProvenienciaBusca resultado={resultado} />
    </>
  );
}

export default async function PaginaBusca({
  searchParams,
}: PropriedadesBusca) {
  const { q } = await searchParams;
  const termoBruto = typeof q === "string" ? q : "";
  const temTermo = q !== undefined;
  const termo = termoBruto.trim();
  const invalido = temTermo && !termoBuscaValido(termoBruto);

  let resultado: ResultadoBuscaEntes | null = null;
  if (temTermo && !invalido) {
    resultado = await buscarEntesPorTermo(termoBruto);
  }

  return (
    <MolduraEnte
      titulo="Busca de entes federativos"
      resumo="Encontre a página pública de um ente pelo nome ou pelo código IBGE, com a fonte oficial e a cobertura parcial ao lado do resultado."
      atual="Busca"
    >
      <Secao id="buscar-ente" titulo="Buscar um ente">
        <FormularioBusca termo={termo} invalido={invalido} />
        {!temTermo && (
          <p>
            A busca consulta no servidor o cadastro de entes servido pela
            API pública de entes, União, estados, Distrito Federal e
            municípios, com os mesmos critérios para todos. Sem a API
            configurada neste ambiente, a busca mostra dado
            indisponível em vez de inventar resultado.
          </p>
        )}
      </Secao>

      {resultado !== null && resultado.estado === "ok" && (
        <Resultados resultado={resultado} />
      )}

      {resultado !== null &&
        (resultado.estado === "nao_configurada" ||
          resultado.estado === "indisponivel") && (
          <Secao id="busca-indisponivel" titulo="Dado indisponível">
            {resultado.estado === "nao_configurada" ? (
              <p>
                O serviço de dados de entes ainda não está configurado
                neste ambiente. Sem a API configurada, esta busca não
                inventa nome, código nem cobertura.
              </p>
            ) : (
              <p>
                O serviço de dados de entes não respondeu com um cadastro
                válido e com proveniência. Isso não afirma que o ente
                não exista, só que o dado não está disponível para
                publicação agora.
              </p>
            )}
            <p>
              Tente novamente mais tarde. A metodologia e as fontes do
              projeto seguem nas páginas públicas acima, e a entrada
              pelo código segue em{" "}
              <Link href="/entes" className={classeLinkEnte}>
                Entes federativos
              </Link>
              .
            </p>
          </Secao>
        )}
    </MolduraEnte>
  );
}

import Link from "next/link";
import { NavegacaoPublica } from "./_components/pagina-publica";

const principios = [
  {
    titulo: "Fonte rastreável",
    texto:
      "Tudo que for publicado aponta para a fonte oficial de onde veio, para qualquer pessoa conferir.",
  },
  {
    titulo: "Mesmos critérios para todos",
    texto:
      "As mesmas regras de coleta e apresentação valem para todos os partidos, governos e agentes públicos.",
  },
  {
    titulo: "Fato separado de alegação",
    texto:
      "Fato confirmado, alegação, análise e opinião aparecem separados e rotulados, com presunção de inocência e direito de resposta.",
  },
  {
    titulo: "Cobertura parcial nunca é completa",
    texto:
      "Quando a cobertura for parcial, isso é dito com clareza. Valor ausente nunca é estimado nem preenchido.",
  },
];

const paginasPublicas = [
  {
    href: "/metodologia",
    titulo: "Metodologia",
    texto:
      "Como o conteúdo é classificado e apurado, e como a busca de entes funciona nesta base.",
  },
  {
    href: "/fontes",
    titulo: "Fontes",
    texto:
      "Fontes oficiais inventariadas, hierarquia de evidências e registro mínimo de proveniência.",
  },
  {
    href: "/correcoes",
    titulo: "Correções",
    texto:
      "Política de correções, contestação e direito de resposta, e o estado do canal de contestação.",
  },
  {
    href: "/entes",
    titulo: "Entes federativos",
    texto:
      "Página de cada ente por código IBGE, servida pela API pública de entes quando ela estiver configurada, com proveniência e cobertura parcial declarada.",
  },
  {
    href: "/busca",
    titulo: "Busca de entes",
    texto:
      "Busca pública de entes federativos por nome ou código IBGE, sem ranking, com fonte oficial e cobertura parcial declaradas.",
  },
  {
    href: "/piloto",
    titulo: "Piloto territorial",
    texto:
      "Recorte do piloto na região imediata de Piracicaba segundo o IBGE, municípios, fonte oficial e indicador de cobertura ainda desconhecido.",
  },
] as const;

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-10 px-6 py-16">
      <header className="flex flex-col gap-4">
        <p className="text-sm font-semibold tracking-wide text-emerald-800 uppercase">
          Veritas Brasil
        </p>
        <NavegacaoPublica atual="/" />
        <h1 className="text-4xl font-bold text-neutral-900">
          Esqueleto em construção
        </h1>
        <p className="text-lg text-neutral-700">
          Esta é a base técnica da Etapa 1, ainda sem funcionalidade de
          negócio. Os dados publicados nesta base são o recorte territorial
          do piloto, com a fonte oficial ao lado e o indicador de cobertura
          ainda desconhecido, e as páginas de entes federativos, que mostram
          dado indisponível enquanto a API de entes não estiver configurada
          neste ambiente, e a busca de entes por nome ou código segue a mesma
          regra. Não há login nem coleta ativa aqui.
        </p>
      </header>

      <section aria-labelledby="principios" className="flex flex-col gap-4">
        <h2 id="principios" className="text-2xl font-semibold text-neutral-900">
          Princípios que governam o projeto
        </h2>
        <ul className="grid gap-4 sm:grid-cols-2">
          {principios.map((principio) => (
            <li
              key={principio.titulo}
              className="rounded-lg border border-neutral-300 bg-white p-5"
            >
              <h3 className="font-semibold text-neutral-900">
                {principio.titulo}
              </h3>
              <p className="mt-2 text-neutral-700">{principio.texto}</p>
            </li>
          ))}
        </ul>
      </section>

      <section
        aria-labelledby="paginas-publicas"
        className="flex flex-col gap-4"
      >
        <h2
          id="paginas-publicas"
          className="text-2xl font-semibold text-neutral-900"
        >
          Páginas públicas
        </h2>
        <ul className="flex flex-col gap-4">
          {paginasPublicas.map((pagina) => (
            <li
              key={pagina.href}
              className="rounded-lg border border-neutral-300 bg-white p-5"
            >
              <h3 className="font-semibold text-neutral-900">
                <Link
                  href={pagina.href}
                  className="text-emerald-900 underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
                >
                  {pagina.titulo}
                </Link>
              </h3>
              <p className="mt-2 text-neutral-700">{pagina.texto}</p>
            </li>
          ))}
        </ul>
      </section>

      <footer className="border-t border-neutral-300 pt-6 text-sm text-neutral-600">
        <p>
          A verdade é pública. Quando houver dado nesta base, ele virá com a
          fonte ao lado.
        </p>
      </footer>
    </main>
  );
}

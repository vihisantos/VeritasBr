import Link from "next/link";
import type { ReactNode } from "react";

/**
 * Moldura das páginas de ente. Não altera o componente compartilhado
 * pagina-publica, cuja navegação marca uma das rotas estáticas como
 * atual; aqui nenhuma delas é a página atual, então a navegação é a
 * mesma lista de rotas sem aria-current indevido.
 */

const rotas = [
  { href: "/", rotulo: "Início" },
  { href: "/metodologia", rotulo: "Metodologia" },
  { href: "/fontes", rotulo: "Fontes" },
  { href: "/correcoes", rotulo: "Correções" },
  { href: "/piloto", rotulo: "Piloto" },
  { href: "/entes", rotulo: "Entes" },
  { href: "/busca", rotulo: "Busca" },
] as const;

export const classeLinkEnte =
  "font-medium text-emerald-900 underline decoration-emerald-700 underline-offset-4 hover:bg-emerald-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

export function MolduraEnte({
  titulo,
  resumo,
  atual,
  children,
}: {
  titulo: string;
  resumo: string;
  atual?: string;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-10 px-6 py-16">
      <header className="flex flex-col gap-4">
        <p className="text-sm font-semibold tracking-wide text-emerald-800 uppercase">
          Veritas Brasil
        </p>
        <nav aria-label="Páginas públicas do Veritas Brasil">
          <ul className="flex flex-wrap gap-x-2 gap-y-1">
            {rotas.map((rota) => (
              <li key={rota.href}>
                <Link
                  href={rota.href}
                  className={`inline-block rounded px-2 py-2 ${classeLinkEnte}`}
                >
                  {rota.rotulo}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
        <nav aria-label="Trilha de navegação">
          <ol className="flex flex-wrap items-center gap-2 text-sm text-neutral-700">
            <li>
              <Link href="/" className={classeLinkEnte}>
                Início
              </Link>
            </li>
            <li aria-hidden="true">/</li>
            <li>
              {atual === undefined ? (
                <span aria-current="page">Entes federativos</span>
              ) : (
                <Link href="/entes" className={classeLinkEnte}>
                  Entes federativos
                </Link>
              )}
            </li>
            {atual !== undefined && (
              <>
                <li aria-hidden="true">/</li>
                <li aria-current="page" className="min-w-0 break-words">
                  {atual}
                </li>
              </>
            )}
          </ol>
        </nav>
        <h1 className="text-4xl font-bold break-words text-neutral-900">
          {titulo}
        </h1>
        <p className="text-lg text-neutral-700">{resumo}</p>
      </header>

      {children}

      <footer className="border-t border-neutral-300 pt-6 text-sm text-neutral-700">
        <p>
          A verdade é pública. Quando houver dado nesta base, ele virá com a
          fonte ao lado, e cobertura parcial será dita como parcial.
        </p>
      </footer>
    </main>
  );
}

export function AvisoEnte({
  titulo,
  children,
}: {
  titulo: string;
  children: ReactNode;
}) {
  return (
    <section
      aria-labelledby="aviso-ente"
      className="rounded-lg border border-neutral-300 bg-white p-5"
    >
      <h2 id="aviso-ente" className="text-2xl font-semibold text-neutral-900">
        {titulo}
      </h2>
      <div className="mt-3 flex flex-col gap-3 text-neutral-800">
        {children}
      </div>
    </section>
  );
}

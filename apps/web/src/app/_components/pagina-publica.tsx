import Link from "next/link";
import type { ReactNode } from "react";

const rotas = [
  { href: "/", rotulo: "Início" },
  { href: "/metodologia", rotulo: "Metodologia" },
  { href: "/fontes", rotulo: "Fontes" },
  { href: "/correcoes", rotulo: "Correções" },
  { href: "/piloto", rotulo: "Piloto" },
  { href: "/entes", rotulo: "Entes" },
  { href: "/busca", rotulo: "Busca" },
] as const;

export type RotaPublica = (typeof rotas)[number]["href"];

const classeLink =
  "inline-block rounded px-2 py-2 font-medium text-emerald-900 underline decoration-emerald-700 underline-offset-4 hover:bg-emerald-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

export function NavegacaoPublica({ atual }: { atual: RotaPublica }) {
  return (
    <nav aria-label="Páginas públicas do Veritas Brasil">
      <ul className="flex flex-wrap gap-x-2 gap-y-1">
        {rotas.map((rota) => (
          <li key={rota.href}>
            <Link
              href={rota.href}
              aria-current={rota.href === atual ? "page" : undefined}
              className={classeLink}
            >
              {rota.rotulo}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export function PaginaPublica({
  atual,
  titulo,
  resumo,
  children,
}: {
  atual: RotaPublica;
  titulo: string;
  resumo: string;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-10 px-6 py-16">
      <header className="flex flex-col gap-4">
        <p className="text-sm font-semibold tracking-wide text-emerald-800 uppercase">
          Veritas Brasil
        </p>
        <NavegacaoPublica atual={atual} />
        <h1 className="text-4xl font-bold text-neutral-900">{titulo}</h1>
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

export function Secao({
  id,
  titulo,
  children,
}: {
  id: string;
  titulo: string;
  children: ReactNode;
}) {
  return (
    <section aria-labelledby={id} className="flex flex-col gap-4">
      <h2 id={id} className="text-2xl font-semibold text-neutral-900">
        {titulo}
      </h2>
      <div className="flex flex-col gap-4 text-neutral-800">{children}</div>
    </section>
  );
}

export function Lista({ itens }: { itens: readonly ReactNode[] }) {
  return (
    <ul className="flex list-disc flex-col gap-2 pl-6">
      {itens.map((item, indice) => (
        <li key={indice}>{item}</li>
      ))}
    </ul>
  );
}

export function Referencias({
  documentos,
}: {
  documentos: readonly { nome: string; status: string; caminho: string }[];
}) {
  return (
    <Secao id="documentos-de-referencia" titulo="Documentos de referência">
      <p>
        Esta página resume documentos do próprio repositório, sem criar regra
        nova. Em caso de divergência, vale o documento citado.
      </p>
      <Lista
        itens={documentos.map((documento) => (
          <>
            {documento.nome}, {documento.status}, em{" "}
            <code className="break-all">{documento.caminho}</code>
          </>
        ))}
      />
    </Secao>
  );
}

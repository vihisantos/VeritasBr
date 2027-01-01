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

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-3xl flex-col gap-10 px-6 py-16">
      <header className="flex flex-col gap-4">
        <p className="text-sm font-semibold tracking-wide text-emerald-800 uppercase">
          Veritas Brasil
        </p>
        <h1 className="text-4xl font-bold text-neutral-900">
          Esqueleto em construção
        </h1>
        <p className="text-lg text-neutral-700">
          Esta é a base técnica da Etapa 1, ainda sem funcionalidade de
          negócio. Nenhum dado é publicado nesta base ainda, não há busca,
          login nem coleta ativa aqui.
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

      <footer className="border-t border-neutral-300 pt-6 text-sm text-neutral-600">
        <p>
          A verdade é pública. Quando houver dado nesta base, ele virá com a
          fonte ao lado.
        </p>
      </footer>
    </main>
  );
}

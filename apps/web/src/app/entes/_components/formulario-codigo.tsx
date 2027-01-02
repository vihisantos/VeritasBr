"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

export function FormularioCodigo() {
  const router = useRouter();
  const [codigo, setCodigo] = useState("");
  const [erro, setErro] = useState<string | null>(null);

  function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const limpo = codigo.trim().toLowerCase();
    if (limpo === "") {
      setErro(
        "Informe um código para abrir o ente, 2 dígitos de unidade federativa, 7 de município ou uniao.",
      );
      return;
    }
    setErro(null);
    router.push(`/entes/${encodeURIComponent(limpo)}`);
  }

  return (
    <form onSubmit={enviar} className="flex flex-col gap-3">
      <label htmlFor="codigo-ente" className="font-semibold text-neutral-900">
        Código IBGE do ente, ou uniao
      </label>
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          id="codigo-ente"
          name="codigo"
          value={codigo}
          onChange={(evento) => {
            setCodigo(evento.target.value);
            if (erro !== null) setErro(null);
          }}
          placeholder="Exemplo, 35, 3538709 ou uniao"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          maxLength={7}
          aria-invalid={erro !== null}
          aria-describedby={
            erro !== null ? "dica-codigo-ente erro-codigo-ente" : "dica-codigo-ente"
          }
          className="w-full rounded border border-neutral-400 bg-white px-3 py-2 text-neutral-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
        />
        <button
          type="submit"
          className="shrink-0 rounded bg-emerald-900 px-4 py-2 font-medium text-white hover:bg-emerald-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800"
        >
          Abrir ente
        </button>
      </div>
      {erro !== null && (
        <p id="erro-codigo-ente" role="alert" className="text-sm font-medium text-red-800">
          {erro}
        </p>
      )}
      <p id="dica-codigo-ente" className="text-sm text-neutral-700">
        Unidade federativa tem 2 dígitos, município tem 7 dígitos e a União
        usa o alias uniao, sem código inventado. Busca por nome ainda não
        existe nesta base.
      </p>
    </form>
  );
}

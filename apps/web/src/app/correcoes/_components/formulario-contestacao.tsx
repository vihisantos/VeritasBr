"use client";

import { useRef, useState } from "react";

type Campos = {
  tipo: string;
  conteudo: string;
  fonteExibida: string;
  erro: string;
  evidencia: string;
  correcaoProposta: string;
};

const camposIniciais: Campos = {
  tipo: "",
  conteudo: "",
  fonteExibida: "",
  erro: "",
  evidencia: "",
  correcaoProposta: "",
};

const rotulos: Record<keyof Campos, string> = {
  tipo: "Tipo de pedido",
  conteudo: "Página ou dado contestado",
  fonteExibida: "Fonte exibida na página",
  erro: "O que está errado",
  evidencia: "Evidência, link oficial",
  correcaoProposta: "Correção proposta ou manifestação",
};

const classeCampo =
  "w-full rounded border border-neutral-400 bg-white px-3 py-2 text-neutral-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";
const classeBotao =
  "rounded bg-emerald-900 px-4 py-2 font-medium text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";
const classeBotaoSecundario =
  "rounded border border-emerald-900 px-4 py-2 font-medium text-emerald-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-800";

function validar(campos: Campos): Partial<Record<keyof Campos, string>> {
  const erros: Partial<Record<keyof Campos, string>> = {};
  (Object.keys(rotulos) as (keyof Campos)[]).forEach((campo) => {
    if (!campos[campo].trim()) {
      erros[campo] = `Preencha: ${rotulos[campo].toLowerCase()}.`;
    }
  });
  const evidencia = campos.evidencia.trim();
  if (evidencia) {
    let urlValida = false;
    try {
      const url = new URL(evidencia);
      urlValida = url.protocol === "https:" || url.protocol === "http:";
    } catch {
      urlValida = false;
    }
    if (!urlValida) {
      erros.evidencia =
        "Informe um link completo, começando com https:// ou http://, para a evidência oficial.";
    }
  }
  return erros;
}

function montarTexto(campos: Campos): string {
  return [
    "Contestação ou pedido de correção, Veritas Brasil",
    "",
    "Este texto foi preparado pela pessoa solicitante. O conteúdo abaixo é uma alegação de quem contesta, ainda não verificada pela plataforma, e não substitui a apuração com base em evidências. Presunção de inocência e direito de resposta valem para pessoas e instituições mencionadas.",
    "",
    `Tipo de pedido: ${campos.tipo.trim()}`,
    "",
    `Página ou dado contestado: ${campos.conteudo.trim()}`,
    "",
    `Fonte exibida na página: ${campos.fonteExibida.trim()}`,
    "",
    `O que está errado, segundo quem contesta: ${campos.erro.trim()}`,
    "",
    `Evidência indicada, link oficial: ${campos.evidencia.trim()}`,
    "",
    `Correção proposta ou manifestação: ${campos.correcaoProposta.trim()}`,
  ].join("\n");
}

export function FormularioContestacao() {
  const [campos, setCampos] = useState<Campos>(camposIniciais);
  const [erros, setErros] = useState<Partial<Record<keyof Campos, string>>>(
    {},
  );
  const [texto, setTexto] = useState("");
  const [status, setStatus] = useState("");
  const areaTextoRef = useRef<HTMLTextAreaElement>(null);

  function alterar(campo: keyof Campos, valor: string) {
    setCampos((anteriores) => ({ ...anteriores, [campo]: valor }));
    setErros((anteriores) => ({ ...anteriores, [campo]: undefined }));
    if (texto) {
      setTexto("");
      setStatus(
        "Os campos mudaram, então o texto anterior foi descartado. Gere o texto de novo quando terminar.",
      );
    }
  }

  function gerar() {
    const novosErros = validar(campos);
    setErros(novosErros);
    const faltantes = (Object.keys(rotulos) as (keyof Campos)[]).filter(
      (campo) => novosErros[campo],
    );
    if (faltantes.length > 0) {
      setTexto("");
      setStatus(
        `Texto não gerado. Corrija os campos indicados: ${faltantes
          .map((campo) => rotulos[campo].toLowerCase())
          .join(", ")}.`,
      );
      document.getElementById(`contestacao-${faltantes[0]}`)?.focus();
      return;
    }
    setTexto(montarTexto(campos));
    setStatus(
      "Texto gerado neste navegador, fiel aos campos preenchidos. Nada foi enviado nem armazenado.",
    );
  }

  async function copiar() {
    if (!texto) return;
    try {
      await navigator.clipboard.writeText(texto);
      setStatus("Texto copiado. Nada foi enviado nem armazenado por esta página.");
    } catch {
      areaTextoRef.current?.focus();
      areaTextoRef.current?.select();
      setStatus(
        "Não foi possível copiar automaticamente. O texto está selecionado, copie manualmente.",
      );
    }
  }

  function campoTexto(
    campo: Exclude<keyof Campos, "tipo">,
    ajuda: string,
    linhas = 3,
  ) {
    const id = `contestacao-${campo}`;
    const erro = erros[campo];
    return (
      <div className="flex flex-col gap-1">
        <label htmlFor={id} className="font-medium text-neutral-900">
          {rotulos[campo]} (obrigatório)
        </label>
        <p id={`${id}-ajuda`} className="text-sm text-neutral-700">
          {ajuda}
        </p>
        <textarea
          id={id}
          name={campo}
          required
          rows={linhas}
          value={campos[campo]}
          onChange={(evento) => alterar(campo, evento.target.value)}
          aria-describedby={`${id}-ajuda${erro ? ` ${id}-erro` : ""}`}
          aria-invalid={erro ? true : undefined}
          className={classeCampo}
        />
        {erro ? (
          <p id={`${id}-erro`} className="text-sm font-medium text-red-800">
            {erro}
          </p>
        ) : null}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="rounded border border-amber-700 bg-amber-50 p-4 text-neutral-900">
        <p>
          <strong>O canal de envio ainda não está provisionado.</strong> Esta
          página só ajuda a preparar a contestação: ela gera um texto pronto
          para copiar, no seu navegador.{" "}
          <strong>Nada é enviado, nada é armazenado</strong> e nenhum dado
          sai do navegador ao preencher ou gerar o texto. Nenhum endereço de
          contato é exibido porque nenhum canal oficial consta nos
          documentos do projeto até aqui, e nenhum prazo de resposta é
          prometido nesta página.
        </p>
        <p className="mt-2">
          A contestação é uma alegação de quem a apresenta até ser verificada
          com base em evidências, fato separado de alegação. Pessoas e
          instituições mencionadas têm direito de resposta, com presunção de
          inocência e descrição precisa da etapa processual. Não inclua dado
          pessoal sensível, como documento de identidade, dado de saúde ou
          dado financeiro seu ou de terceiros, em linha com a LGPD: o pedido
          só precisa identificar o conteúdo, a fonte exibida, o erro alegado
          e a evidência oficial.
        </p>
      </div>

      <form
        noValidate
        onSubmit={(evento) => {
          evento.preventDefault();
          gerar();
        }}
        className="flex flex-col gap-4"
      >
        <div className="flex flex-col gap-1">
          <label htmlFor="contestacao-tipo" className="font-medium text-neutral-900">
            Tipo de pedido (obrigatório)
          </label>
          <p id="contestacao-tipo-ajuda" className="text-sm text-neutral-700">
            As categorias são as da política de correções (VB-DOC-006,
            proposta para revisão).
          </p>
          <select
            id="contestacao-tipo"
            name="tipo"
            required
            value={campos.tipo}
            onChange={(evento) => alterar("tipo", evento.target.value)}
            aria-describedby={`contestacao-tipo-ajuda${erros.tipo ? " contestacao-tipo-erro" : ""}`}
            aria-invalid={erros.tipo ? true : undefined}
            className={classeCampo}
          >
            <option value="">Selecione</option>
            <option value="Correção factual">Correção factual</option>
            <option value="Atualização">Atualização</option>
            <option value="Esclarecimento">Esclarecimento</option>
            <option value="Divergência interpretativa">
              Divergência interpretativa
            </option>
            <option value="Pedido de remoção">Pedido de remoção</option>
            <option value="Direito de resposta">Direito de resposta</option>
          </select>
          {erros.tipo ? (
            <p id="contestacao-tipo-erro" className="text-sm font-medium text-red-800">
              {erros.tipo}
            </p>
          ) : null}
        </div>

        {campoTexto(
          "conteudo",
          "Identifique a página, o endereço dela se tiver, e o dado ou trecho exato contestado.",
        )}
        {campoTexto(
          "fonteExibida",
          "Copie a fonte que a página exibe ao lado do dado, do jeito que ela aparece.",
          2,
        )}
        {campoTexto(
          "erro",
          "Descreva o que está errado e por quê. Isto entra no texto como alegação sua, ainda não verificada.",
        )}
        <div className="flex flex-col gap-1">
          <label htmlFor="contestacao-evidencia" className="font-medium text-neutral-900">
            Evidência, link oficial (obrigatório)
          </label>
          <p id="contestacao-evidencia-ajuda" className="text-sm text-neutral-700">
            Link completo para a fonte oficial que sustenta o pedido, por
            exemplo a página do órgão responsável pelo dado.
          </p>
          <input
            id="contestacao-evidencia"
            name="evidencia"
            type="url"
            required
            value={campos.evidencia}
            onChange={(evento) => alterar("evidencia", evento.target.value)}
            aria-describedby={`contestacao-evidencia-ajuda${erros.evidencia ? " contestacao-evidencia-erro" : ""}`}
            aria-invalid={erros.evidencia ? true : undefined}
            className={classeCampo}
          />
          {erros.evidencia ? (
            <p id="contestacao-evidencia-erro" className="text-sm font-medium text-red-800">
              {erros.evidencia}
            </p>
          ) : null}
        </div>
        {campoTexto(
          "correcaoProposta",
          "Diga qual correção, esclarecimento ou manifestação você propõe, sem dado pessoal sensível.",
        )}

        <div>
          <button type="submit" className={classeBotao}>
            Gerar texto para copiar
          </button>
        </div>
      </form>

      <p role="status" aria-live="polite" className="text-neutral-900">
        {status}
      </p>

      {texto ? (
        <div className="flex flex-col gap-2">
          <label htmlFor="contestacao-texto" className="font-medium text-neutral-900">
            Texto gerado, pronto para copiar
          </label>
          <p className="text-sm text-neutral-700">
            Guarde este texto com você. Ele só chega à plataforma quando um
            canal oficial de envio for provisionado e publicado, o que ainda
            não aconteceu.
          </p>
          <textarea
            id="contestacao-texto"
            ref={areaTextoRef}
            readOnly
            rows={14}
            value={texto}
            className={`${classeCampo} font-mono text-sm`}
          />
          <div>
            <button type="button" onClick={copiar} className={classeBotaoSecundario}>
              Copiar texto
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}

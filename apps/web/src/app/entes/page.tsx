import type { Metadata } from "next";
import Link from "next/link";
import { Secao } from "../_components/pagina-publica";
import { FormularioCodigo } from "./_components/formulario-codigo";
import { classeLinkEnte, MolduraEnte } from "./_components/moldura-ente";

export const metadata: Metadata = {
  title: "Entes federativos | Veritas Brasil",
  description:
    "Acesso à página pública de cada ente federativo pelo código IBGE, com fonte oficial e cobertura declaradas.",
};

export default function PaginaEntes() {
  return (
    <MolduraEnte
      titulo="Entes federativos"
      resumo="Cada ente do cadastro tem uma página pública pelo código IBGE, com nome, tipo, hierarquia, fonte oficial e cobertura ao lado do dado."
    >
      <Secao id="abrir-ente" titulo="Abrir um ente pelo código">
        <FormularioCodigo />
        <p>
          A{" "}
          <Link href="/entes/uniao" className={classeLinkEnte}>
            União
          </Link>{" "}
          não tem código IBGE e é acessada pelo alias declarado uniao.
        </p>
      </Secao>

      <Secao id="buscar-ente" titulo="Buscar pelo nome">
        <p>
          Quem não sabe o código pode{" "}
          <Link href="/busca" className={classeLinkEnte}>
            buscar o ente pelo nome
          </Link>
          , com os mesmos critérios para todos, sem ranking e com a
          cobertura parcial declarada ao lado do resultado.
        </p>
      </Secao>

      <Secao id="cobertura-entes" titulo="Cobertura declarada">
        <p>
          A cobertura do cadastro é parcial e é dita como parcial em cada
          página de ente, com as exclusões nomeadas vindas da própria API.
          Brasília consta como exclusão nomeada porque não é município, o
          ente distrital é o Distrito Federal. Valor ausente nunca é
          estimado, e vigência que a fonte não informou aparece como
          desconhecida.
        </p>
        <p>
          Se o serviço de dados não estiver configurado ou não responder, a
          página do ente mostra dado indisponível em vez de inventar
          conteúdo.
        </p>
      </Secao>
    </MolduraEnte>
  );
}

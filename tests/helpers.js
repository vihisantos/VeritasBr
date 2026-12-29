// Utilidades compartilhadas dos testes dos endpoints.
//
// Tudo aqui é sintético: nenhum teste baixa dado real das fontes oficiais.
// Os handlers exigem mais de 5.000 municípios válidos, então os códigos de
// sete dígitos são gerados programaticamente (1000000, 1000001, ...), sem
// corresponder a municípios reais.

const CACHE_LONGO = "public, s-maxage=86400, stale-while-revalidate=604800";
const CACHE_CURTO = "public, s-maxage=300, stale-while-revalidate=600";

// Gera `quantidade` códigos sintéticos de sete dígitos, únicos e ordenados.
function codigosSinteticos(quantidade) {
  return Array.from({ length: quantidade }, (_, i) => String(1000000 + i));
}

// Linhas no formato da API de Localidades do IBGE (cadastro de referência).
function linhasDeReferencia(codigos) {
  return codigos.map((code) => ({
    id: Number(code),
    nome: `Município Sintético ${code}`,
    microrregiao: {
      mesorregiao: { UF: { sigla: "XX", nome: "Estado Sintético" } }
    }
  }));
}

// Resposta falsa no formato mínimo que os handlers consomem de `fetch`.
function respostaJson(payload, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload
  };
}

function respostaErroHttp(status) {
  return respostaJson({ erro: "indisponível" }, status);
}

// Corpo que não é JSON válido: `json()` rejeita como no fetch real.
function respostaJsonMalformado() {
  return {
    ok: true,
    status: 200,
    json: async () => {
      throw new SyntaxError("Unexpected token in JSON");
    }
  };
}

const fetchOriginal = global.fetch;

// Instala um `fetch` falso que roteia pela URL. `roteador(url)` devolve a
// resposta falsa ou lança para simular falha de rede. Registra as URLs
// chamadas e restaura o fetch original ao fim do teste.
function comFetch(t, roteador) {
  const chamadas = [];
  global.fetch = async (url) => {
    chamadas.push(String(url));
    return roteador(String(url));
  };
  t.after(() => {
    global.fetch = fetchOriginal;
  });
  return chamadas;
}

// `res` falso no formato das funções serverless: setHeader, status e json.
function criarResposta() {
  const res = {
    headers: {},
    statusCode: null,
    body: null,
    setHeader(nome, valor) {
      res.headers[nome] = valor;
    },
    status(codigo) {
      res.statusCode = codigo;
      return res;
    },
    json(corpo) {
      res.body = corpo;
      return res;
    }
  };
  return res;
}

// Executa o handler com req/res falsos. O `console.error` dos handlers nos
// caminhos de erro é silenciado só durante a chamada, para a saída da suíte
// continuar legível; o comportamento testado é o status e o corpo.
async function invocar(handler, req = { method: "GET" }) {
  const res = criarResposta();
  const erroOriginal = console.error;
  console.error = () => {};
  try {
    await handler(req, res);
  } finally {
    console.error = erroOriginal;
  }
  return res;
}

module.exports = {
  CACHE_LONGO,
  CACHE_CURTO,
  codigosSinteticos,
  linhasDeReferencia,
  respostaJson,
  respostaErroHttp,
  respostaJsonMalformado,
  comFetch,
  invocar
};

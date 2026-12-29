// node --test servidor/
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import worker, { gitHash, propose, read } from "./worker.mjs";

const PATH = "parts/chip/texas-instruments/drv8145hqrxzrq1.json";
const real = readFileSync(new URL(`../${PATH}`, import.meta.url), "utf8");
const b64 = (t) => Buffer.from(t).toString("base64");
const part = (change = {}) => ({ files: { [PATH]: b64(JSON.stringify({ ...JSON.parse(real), ...change })) } });

/** Un GitHub de mentira: lo que hay en main, las propuestas y lo que se le pide. */
function github({ main = {}, pulls = [], branches = [] } = {}) {
  const calls = [];
  const fetcher = async (url, { method, body }) => {
    const path = url.replace(/^https:\/\/api\.github\.com\/repos\/[^/]+\/[^/]+/, ""), data = body && JSON.parse(body);
    calls.push([method, path, data]);
    const ok = (d) => new Response(JSON.stringify(d), { status: 200 }), none = new Response("{}", { status: 404 });
    if (method === "POST") return ok(path === "/pulls" ? { html_url: "https://github.com/x/pull/9" } : { sha: "nuevo" });
    if (path === "/git/ref/heads/main") return ok({ object: { sha: "abc" } });
    if (path.startsWith("/git/ref/")) return branches.some((b) => path.endsWith(b)) ? ok({}) : none;
    if (path.startsWith("/git/commits/")) return ok({ tree: { sha: "t" } });
    if (path.startsWith("/contents/")) {
      const text = main[path.slice(10).split("?")[0]];
      return text === undefined ? none : ok({ sha: await gitHash(new TextEncoder().encode(text)), content: b64(text) });
    }
    if (path.startsWith("/pulls?state=all")) return ok(pulls.filter((p) => path.endsWith(p.head.ref)));
    return ok(pulls.filter((p) => p.state === "open"));
  };
  return { calls, fetcher };
}

test("una pieza nueva abre su propuesta con un solo commit", async () => {
  const { calls, fetcher } = github();
  const out = await propose(read(part()), "clave", fetcher);
  assert.deepEqual(out, { status: "received", pull_request: "https://github.com/x/pull/9" });
  assert.equal(calls.filter(([m, p]) => m === "POST" && p === "/git/commits").length, 1);
  const pull = calls.at(-1)[2];
  assert.match(pull.head, /^comunidad\/parts-chip-texas-instruments-drv8145hqrxzrq1--[0-9a-f]{12}$/);
  assert.equal(pull.base, "main");
});

test("lo que ya está no se vuelve a proponer", async () => {
  const text = JSON.stringify(JSON.parse(real));
  const { calls, fetcher } = github({ main: { [PATH]: text } });
  assert.deepEqual(await propose(read(part()), "clave", fetcher), { status: "present" });
  assert.ok(calls.every(([m]) => m === "GET"));
});

test("cambiar una pieza exige una versión mayor", async () => {
  const { fetcher } = github({ main: { [PATH]: real } });
  await assert.rejects(propose(read(part({ aliases: ["X"] })), "clave", fetcher), { status: 409 });
  assert.equal((await propose(read(part({ aliases: ["X"], version: "1.0.10" })), "clave", fetcher)).status, "received");
});

test("repetir la subida devuelve la misma propuesta, y dos equipos a la vez no la duplican", async () => {
  const first = github();
  await propose(read(part()), "clave", first.fetcher);
  const ref = first.calls.at(-1)[2].head, pull = { state: "open", merged_at: null, html_url: "https://github.com/x/pull/9", head: { ref } };
  assert.equal((await propose(read(part()), "clave", github({ pulls: [pull] }).fetcher)).pull_request, pull.html_url);
  await assert.rejects(propose(read(part({ aliases: ["otro"] })), "clave", github({ pulls: [pull] }).fetcher), { status: 503 });
  const closed = { ...pull, state: "closed" };
  assert.equal((await propose(read(part()), "clave", github({ pulls: [closed] }).fetcher)).status, "declined");
});

const HOME = "Components/DRV8145HQRXZRQ1", SIM = `${HOME}/Sim/simulacion.json`;
const placed = (change = {}, path = SIM) => ({ files: { [path]: b64(JSON.stringify({ ...JSON.parse(real), ...change })) } });

test("la simulación también se acepta en la carpeta de su pieza", async () => {
  const { calls, fetcher } = github();
  assert.equal((await propose(read(placed()), "clave", fetcher)).status, "received");
  assert.match(calls.at(-1)[2].head, /^comunidad\/Components-DRV8145HQRXZRQ1--[0-9a-f]{12}$/);
  const there = github({ main: { [SIM]: real } }).fetcher;
  await assert.rejects(propose(read(placed({ aliases: ["X"] })), "clave", there), { status: 409 });
  assert.equal((await propose(read(placed({ aliases: ["X"], version: "1.0.10" })), "clave", there)).status, "received");
  const other = JSON.stringify({ ...JSON.parse(real), id: "chip/otra-marca/drv8145hqrxzrq1", version: "0.0.1" });
  await assert.rejects(propose(read(placed()), "clave", github({ main: { [SIM]: other } }).fetcher), /esa carpeta es de/);
  for (const path of ["Components/LM317/Sim/simulacion.json", `${HOME}/simulacion.json`, `${HOME}/Sim/datos.json`, `${HOME}/../x/Sim/simulacion.json`])
    assert.throws(() => read(placed({}, path)), { status: 400 }, path);
});

test("una pieza entera en su carpeta nueva es una sola subida", () => {
  const card = b64(JSON.stringify({ name: "Servo X", license: LICENSE() }));
  const out = read({ files: { "Components/X/ficha.json": card, "Components/X/3D/modelo.glb": b64("glTF...."), "Components/X/3D/NOTAS.md": b64("Notas") } });
  assert.equal(out.piece, "Components/X");
  assert.throws(() => read({ files: { "Components/X/ficha.json": card, "Components/X/modelo.glb": b64("glTF....") } }), { status: 400 });
});

test("no se puede escribir fuera de su sitio ni colar lo que no es", () => {
  const bad = [
    { files: {} }, {}, null,
    { files: { ".github/workflows/index.yml": b64("x") } },
    { files: { "parts/chip/../../x.json": b64("{}") } },
    { files: { "tools/validate.py": b64("x") } },
    { files: { "componentes/placas/x/fuente/modelo.mjs": b64("x") } },
    { files: { [PATH]: "%%%" } }, { files: { [PATH]: b64("no") } },
    { files: { ...part().files, "parts/chip/ti/otra.json": b64("{}") } },
    part({ id: "chip/ti/otra" }), part({ origin: "propio" }), part({ status: "revisado" }), part({ license: "MIT" }),
    part({ validation: { passed: false } }), part({ package: "C:\\Users\\alguien\\x" }), part({ package: "a@b.com" }),
    { files: { "componentes/placas/x/modelo.glb": b64("glTF") } },
    { files: { "componentes/placas/x/ficha.json": b64(JSON.stringify({ name: "X", license: LICENSE() })), "componentes/placas/x/modelo.glb": b64("MZ..") } },
  ];
  for (const body of bad) assert.throws(() => read(body), { status: 400 }, JSON.stringify(body)?.slice(0, 90));
});
function LICENSE() { return "CC-BY-NC-SA-4.0"; }

test("una carpeta con su 3D y una ficha de tensiones van cada una a su repositorio", () => {
  const folder = read({ files: { "componentes/placas/x/ficha.json": b64(JSON.stringify({ name: "Placa X", license: LICENSE() })), "componentes/placas/x/modelo.glb": b64("glTF....") } });
  assert.equal(folder.repo, "Niko-Vanetti/kicad-ai-components");
  assert.equal(folder.title, "[3D] Placa X");
  const card = read({ files: { "kicad_ai/fichas/datos/lm358.json": b64(JSON.stringify({ schema: 1, id: "lm358", name: "LM358", rails: [] })) } });
  assert.equal(card.repo, "Niko-Vanetti/kicad-ai-extension");
});

test("el servicio contesta sin enseñar nada de dentro", async () => {
  const env = { GITHUB_TOKEN: "secreto", LIMITE: { limit: async () => ({ success: true }) } };
  const post = (body, e = env) => worker.fetch(new Request("https://s/v1/piezas", { method: "POST", body }), e);
  assert.equal((await post("{}")).status, 400);
  assert.equal((await post("x".repeat(2_000_001))).status, 413);
  assert.equal((await post("{}", { ...env, LIMITE: { limit: async () => ({ success: false }) } })).status, 429);
  assert.equal((await post("{}", { LIMITE: env.LIMITE })).status, 503);
  assert.deepEqual(await (await worker.fetch(new Request("https://s/"), env)).json(), { service: "kicad-ai-subidas", ready: true });
  assert.equal((await worker.fetch(new Request("https://s/otra"), env)).status, 404);
});

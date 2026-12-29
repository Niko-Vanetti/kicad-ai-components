/**
 * Recibe piezas de cualquier equipo con KiCad AI y las propone en GitHub, sin que quien las hizo tenga cuenta.
 *
 * La clave de GitHub vive solo aquí. El servicio no decide si una pieza es buena: revisa que lo que llega tenga la
 * forma de una pieza, abre el pull request y la CI de cada repositorio hace el resto. No guarda nada ni apunta de
 * quién viene.
 */

const BASE = "Niko-Vanetti/kicad-ai-components", EXTENSION = "Niko-Vanetti/kicad-ai-extension";
const LICENSE = "CC-BY-NC-SA-4.0", MAX_BYTES = 2_000_000, MAX_FILES = 6, MAX_OPEN = 60;
const VERSION = /^\d+\.\d+\.\d+$/, S = "[a-z0-9]+(?:-[a-z0-9]+)*", PIECE = "[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*";

// Los únicos sitios donde puede caer un archivo. `piece` es lo que agrupa los de una misma subida.
// parts/ y componentes/<clase>/<pieza>/ son las rutas de antes: se aceptan y la CI de la base las pone en Components/.
const PLACES = [
  { repo: BASE, path: new RegExp(`^(Components/${PIECE})/(ficha\\.json|Sim/simulacion\\.json|3D/(?:modelo\\.glb|vista\\.jpg|NOTAS\\.md|forma\\.forge))$`), check: folderFile },
  { repo: BASE, path: new RegExp(`^(parts/[a-z]+/${S}/${S})\\.json$`), check: simulation },
  { repo: BASE, path: new RegExp(`^(componentes/[a-z]+/${S})/(ficha\\.json|modelo\\.glb|vista\\.jpg|NOTAS\\.md|forma\\.forge)$`), check: folderFile },
  { repo: EXTENSION, path: new RegExp(`^(kicad_ai/fichas/datos/${S})\\.json$`), check: limits },
];
const PRIVATE = [
  [/[A-Za-z]:\\\\?[Uu]sers|\/home\/\w|\/Users\/\w/, "una ruta de un equipo"],
  [/[\w.+-]+@[\w-]+\.[a-z]{2,}/, "un correo"],
  [/sk-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AIza[\w-]{30,}/, "algo que parece una clave"],
];

class Refused extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
const need = (ok, message) => { if (!ok) throw new Refused(400, message); };

function json(text, path) {
  let data;
  try { data = JSON.parse(text); } catch { throw new Refused(400, `${path} no es JSON válido`); }
  need(data && typeof data === "object" && !Array.isArray(data), `${path} tiene que ser un objeto JSON`);
  return data;
}

/** Para comparar nombres sin fijarse en mayúsculas, guiones ni acentos. */
const plain = (t) => String(t ?? "\0").normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g, "") || "\0";
const ID = new RegExp(`^[a-z]+/${S}/${S}$`);

function simulation(file) {
  const d = json(file.text, file.path);
  const folder = /^Components\/([^/]+)\//.exec(file.path)?.[1];
  need(folder ? plain(folder).startsWith(plain(d.mpn)) && ID.test(d.id) : `parts/${d.id}.json` === file.path, "el id no es el de su archivo");
  need(d.schema === 1 && d.license === LICENSE, `la licencia tiene que ser ${LICENSE}`);
  need(d.origin === "fabricante", "las piezas propias no se comparten");
  need(d.status === "auto", "revisado y medido los pone una persona");
  need(d.validation?.passed === true, "el modelo no pasó sus comprobaciones");
  need(VERSION.test(d.version), "version es X.Y.Z");
  need(String(d.datasheet?.url).startsWith("https://"), "falta el enlace del datasheet");
  file.record = d;
  return { title: `[${d.family}] ${d.manufacturer} ${d.mpn}`, version: d.version };
}

function folderFile(file, path) {
  const name = path.split("/").pop();
  if (name === "simulacion.json") return simulation(file);
  if (name === "ficha.json") {
    const d = json(file.text, file.path);
    need(d.license === LICENSE, `la licencia tiene que ser ${LICENSE}`);
    need(typeof d.name === "string" && d.name, "a la ficha le falta el nombre");
    return { title: `[3D] ${d.name}` };
  }
  const head = String.fromCharCode(...file.bytes.subarray(0, 4));
  if (name === "modelo.glb") need(head === "glTF" && file.bytes.length <= 900 * 1024, "modelo.glb no es un GLB de menos de 900 kB");
  if (name === "vista.jpg") need(head.startsWith("\xff\xd8\xff") && file.bytes.length <= 400 * 1024, "vista.jpg no es un JPG de menos de 400 kB");
  return {};
}

function limits(file) {
  const d = json(file.text, file.path);
  need(d.schema === 1 && file.path.endsWith(`/${d.id}.json`), "el id no es el de su archivo");
  need(file.bytes.length <= 20_000 && Array.isArray(d.rails), "no es una ficha de tensiones");
  return { title: `Ficha: ${d.name}` };
}

/** Lo que llega, ya comprobado: {repo, piece, title, version, files}. */
export function read(body) {
  const entries = Object.entries(body?.files ?? {});
  need(entries.length && entries.length <= MAX_FILES, `una subida lleva de 1 a ${MAX_FILES} archivos`);
  const out = { files: [] };
  for (const [path, data] of entries) {
    const place = PLACES.find((p) => p.path.test(path));
    need(place, `${path.slice(0, 120)} no es un sitio válido`);
    const [, piece, name] = place.path.exec(path);
    need((out.piece ?? piece) === piece, "cada subida lleva una sola pieza");
    let bytes;
    try { bytes = Uint8Array.from(atob(data), (c) => c.charCodeAt(0)); } catch { throw new Refused(400, `${path} no viene en base64`); }
    const file = { path, bytes, base64: data };
    if (!/\.(glb|jpg)$/.test(path)) {
      file.text = new TextDecoder().decode(bytes);
      for (const [rx, what] of PRIVATE) need(!rx.test(file.text), `${path} contiene ${what}`);
    }
    const about = place.check(file, name);
    Object.assign(out, { repo: place.repo, piece }, about.title && { title: about.title }, about.version && { version: about.version });
    out.files.push(file);
  }
  need(out.title, "falta la ficha.json");
  out.title = out.title.replace(/[\r\n@#`<>]/g, " ").slice(0, 120);
  out.files.sort((a, b) => (a.path < b.path ? -1 : 1));
  return out;
}

const hex = (buffer) => [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, "0")).join("");
/** La huella con la que git nombra un archivo. */
export async function gitHash(bytes) {
  const head = new TextEncoder().encode(`blob ${bytes.length}\0`), all = new Uint8Array(head.length + bytes.length);
  all.set(head); all.set(bytes, head.length);
  return hex(await crypto.subtle.digest("SHA-1", all));
}
const newer = (a, b) => { const x = a.split(".").map(Number), y = b.split(".").map(Number); for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i]; return false; };

/** Abre el pull request, o dice que ya está. Repetir la misma subida no crea otro. */
export async function propose(upload, token, fetcher = fetch) {
  const api = async (method, path, body, missing = false) => {
    const r = await fetcher(`https://api.github.com/repos/${upload.repo}${path}`, {
      method, body: body && JSON.stringify(body),
      headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", "User-Agent": "kicad-ai-subidas", "X-GitHub-Api-Version": "2022-11-28" },
    });
    if (r.status === 404 && missing) return null;
    if (!r.ok) throw new Refused(503, `GitHub respondió ${r.status}`);
    return r.json();
  };
  const main = (await api("GET", "/git/ref/heads/main")).object.sha;
  for (const f of upload.files) f.sha = await gitHash(f.bytes);
  const there = await Promise.all(upload.files.map((f) => api("GET", `/contents/${f.path}?ref=${main}`, undefined, true)));
  if (there.every((t, i) => t?.sha === upload.files[i].sha)) return { status: "present" };
  const now = there[upload.files.findIndex((f) => f.record)];
  if (now) {
    const old = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(now.content.replace(/\s/g, "")), (c) => c.charCodeAt(0))));
    const { id } = upload.files.find((f) => f.record).record;
    if (old.id !== id) throw new Refused(409, `esa carpeta es de ${old.id}`);
    if (!newer(upload.version, old.version)) throw new Refused(409, `la base ya tiene la versión ${old.version}`);
  }

  const name = upload.piece.replace(/^kicad_ai\/fichas\/datos/, "ficha").replaceAll("/", "-");
  const branch = `comunidad/${name}--${(await gitHash(new TextEncoder().encode(upload.files.map((f) => f.path + f.sha).join()))).slice(0, 12)}`;
  const seen = await api("GET", `/pulls?state=all&head=${upload.repo.split("/")[0]}:${branch}`);
  if (seen.length) return { status: seen[0].merged_at ? "present" : seen[0].state === "closed" ? "declined" : "received", pull_request: seen[0].html_url };
  const open = (await api("GET", "/pulls?state=open&per_page=100")).filter((p) => p.head.ref.startsWith("comunidad/"));
  if (open.some((p) => p.head.ref.startsWith(`comunidad/${name}--`))) throw new Refused(503, "ya hay una propuesta de esta pieza en revisión");
  if (open.length >= MAX_OPEN) throw new Refused(503, "hay muchas propuestas en revisión");

  const blobs = await Promise.all(upload.files.map((f) => api("POST", "/git/blobs", { content: f.base64, encoding: "base64" })));
  const base = (await api("GET", `/git/commits/${main}`)).tree.sha;
  const tree = await api("POST", "/git/trees", { base_tree: base, tree: upload.files.map((f, i) => ({ path: f.path, mode: "100644", type: "blob", sha: blobs[i].sha })) });
  const who = { name: "Comunidad de KiCad AI", email: "comunidad@users.noreply.github.com" };
  const commit = await api("POST", "/git/commits", { message: upload.title, tree: tree.sha, parents: [main], author: who });
  // Si la rama quedó de un intento a medias, se aprovecha.
  if (!(await api("GET", `/git/ref/heads/${branch}`, undefined, true))) await api("POST", "/git/refs", { ref: `refs/heads/${branch}`, sha: commit.sha });
  const pull = await api("POST", "/pulls", { title: upload.title, head: branch, base: "main", body: `Enviado desde KiCad AI, sin cuenta de GitHub.\n\n${upload.files.map((f) => `- \`${f.path}\``).join("\n")}` });
  return { status: "received", pull_request: pull.html_url };
}

const answer = (status, data) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...(status === 429 || status === 503 ? { "Retry-After": "900" } : {}) } });

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (request.method === "GET" && pathname === "/") return answer(200, { service: "kicad-ai-subidas", ready: Boolean(env.GITHUB_TOKEN) });
    if (request.method !== "POST" || pathname !== "/v1/piezas") return answer(404, { error: "No existe" });
    try {
      if (!env.GITHUB_TOKEN) throw new Refused(503, "el servicio todavía no tiene su clave");
      const { success } = await env.LIMITE.limit({ key: request.headers.get("CF-Connecting-IP") ?? "nadie" });
      if (!success) throw new Refused(429, "demasiadas subidas seguidas");
      if (Number(request.headers.get("Content-Length") ?? 0) > MAX_BYTES) throw new Refused(413, "la subida pesa demasiado");
      const text = await request.text();
      if (text.length > MAX_BYTES) throw new Refused(413, "la subida pesa demasiado");
      return answer(200, await propose(read(json(text, "la subida")), env.GITHUB_TOKEN));
    } catch (error) {
      if (error instanceof Refused) return answer(error.status, { error: error.message });
      console.error(error);
      return answer(503, { error: "el servicio falló; se puede volver a intentar" });
    }
  },
};

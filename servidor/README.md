# Servicio de subidas

Permite que cualquier equipo con KiCad AI comparta las piezas que crea **sin cuenta de GitHub**. Es un Worker de Cloudflare:
recibe la pieza, comprueba que tenga la forma correcta y abre el pull request con una clave que solo está aquí.

```
KiCad AI  →  servicio de subidas  →  pull request  →  CI  →  main  →  todos los equipos
```

| Qué llega | Qué pasa |
|---|---|
| La simulación de una pieza nueva | La CI la vuelve a simular; si cuadra, entra sola |
| Una versión nueva de una pieza que ya estaba | La mira una persona |
| Una carpeta con 3D | La mira una persona |
| Una ficha de tensiones | Va a `kicad-ai-extension`, donde se compara con el PDF y la aprueba una persona |

Solo puede escribir en `Components/`, en las rutas de antes (`parts/` y `componentes/`, que la CI pasa a su sitio) y en las fichas, siempre en una rama `comunidad/…`. Rechaza rutas de equipos,
correos y claves, acepta diez subidas por minuto desde un mismo sitio y no guarda quién sube.

## Ponerlo en marcha

1. En GitHub, **Settings > Developer settings > Fine-grained tokens**: una clave con acceso solo a `kicad-ai-components` y
   `kicad-ai-extension`, con permiso de lectura y escritura en *Contents* y *Pull requests*.
2. En esta carpeta:
   ```
   npx wrangler login
   npx wrangler deploy
   npx wrangler secret put GITHUB_TOKEN
   ```
   La última orden pide la clave; se pega ahí y en ningún otro sitio.
3. Escribe la dirección que da `deploy` en `subidas`, en `servicio.json`. Los equipos la leen de ahí: cambiarla no exige otra
   versión del programa. Vacía, desactiva las subidas sin cuenta.

La clave caduca según lo que elijas al crearla. Cuando caduque, las subidas se quedan esperando en cada equipo y salen al
renovarla con `wrangler secret put`.

Pruebas: `node --test servidor/worker.test.mjs`

# Usar Cloudflare como servidor DNS de datopais.cl

**Objetivo:** que el sitio se vea en **datopais.cl**, con la dirección en la barra del navegador, en vez de nmellas.github.io/dato-pais.
**Costo:** gratis (plan Free de Cloudflare).
**Tiempo:** 15 minutos de trabajo, más la espera mientras se propagan los DNS (entre minutos y unas horas).

GitHub Pages sigue alojando el sitio. Cloudflare solo traduce el nombre datopais.cl a la dirección de GitHub.

---

## Paso 1. Agregar el dominio en Cloudflare

1. Entra a dash.cloudflare.com (ya tienes cuenta, la misma de suecon.cl).
2. Ve a **Domains → Overview** y aprieta **+ Add domain**.
3. Escribe `datopais.cl` y elige **Quick scan for DNS records**. Continúa.
4. Elige el plan **Free** (está más abajo en la lista) y continúa.
5. Cloudflare muestra los registros DNS que encontró. Si hay alguno, bórralo: los correctos los agregas en el paso 3.
6. Al final, Cloudflare muestra **dos servidores de nombres** con forma de nombre de persona, por ejemplo:
   ```
   ada.ns.cloudflare.com
   bob.ns.cloudflare.com
   ```
   Cópialos. Son únicos para tu cuenta: usa los que te muestre a ti, no los del ejemplo.

## Paso 2. Poner esos servidores en NIC Chile

1. Entra a nic.cl → **Mis dominios** → `datopais.cl` → **Modificar** (o "Configuración técnica").
2. En **Tipo de servicio**, cambia de "Redireccionamiento Web" a **Servidores DNS**.
3. Pon los dos servidores de Cloudflare, uno por línea. Si piden IP, déjala en blanco: no hace falta para nombres de otro dominio.
4. Guarda.
5. Vuelve a Cloudflare y aprieta **Check nameservers now**. Cuando el dominio aparezca como **Active**, igual que suecon.cl, el paso está listo. Puede tardar entre minutos y unas horas, y Cloudflare te avisa por correo.

## Paso 3. Registros DNS que apuntan a GitHub Pages

En Cloudflare entra a `datopais.cl` → **DNS → Records** → **Add record**, y crea estos registros:

| Tipo | Nombre | Contenido | Proxy |
|---|---|---|---|
| A | `@` | `185.199.108.153` | **DNS only** (nube gris) |
| A | `@` | `185.199.109.153` | DNS only |
| A | `@` | `185.199.110.153` | DNS only |
| A | `@` | `185.199.111.153` | DNS only |
| AAAA | `@` | `2606:50c0:8000::153` | DNS only |
| AAAA | `@` | `2606:50c0:8001::153` | DNS only |
| AAAA | `@` | `2606:50c0:8002::153` | DNS only |
| AAAA | `@` | `2606:50c0:8003::153` | DNS only |
| CNAME | `www` | `nmellas.github.io` | DNS only |

**Importante:** deja la nube en **gris (DNS only)**. Con la nube naranja (proxy), GitHub no puede emitir el certificado HTTPS. Cuando el sitio ya funcione con https://datopais.cl, puedes activarla. Si la activas, en **SSL/TLS** elige el modo **Full**.

Las IP son las oficiales de GitHub Pages (docs.github.com → Pages → "Managing a custom domain").

## Paso 4. Avisarle a Claude

Cuando el dominio esté **Active** en Cloudflare, avísame y yo hago la parte técnica:

- configuro `datopais.cl` como dominio propio en GitHub Pages;
- cambio la compilación para que el sitio viva en la raíz (`BASE_PATH=/`, `SITE_URL=https://datopais.cl`);
- activo HTTPS obligatorio cuando GitHub emita el certificado, lo que tarda hasta 1 hora;
- reviso que `www.datopais.cl` y `nmellas.github.io/dato-pais` redirijan a `datopais.cl`.

## Si algo falla

- **"DNS check unsuccessful" en GitHub:** los DNS aún no se propagan. Espera y reintenta. Puedes revisarlos en dnschecker.org buscando `datopais.cl`, tipo A.
- **Error de certificado o "Not secure":** revisa que la nube esté gris y espera hasta 1 hora.
- **Error "too many redirects":** el proxy está naranja con SSL en modo "Flexible". Cámbialo a "Full" o deja la nube gris.

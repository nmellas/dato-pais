# Tutorial: activar el servidor MCP remoto (mcp.datopais.cl)

**Qué es:** una dirección web, `https://mcp.datopais.cl/mcp`, que cualquier persona pega en su asistente de IA (Claude, ChatGPT u otros) para consultar los datos de Dato País sin instalar nada.
**Costo:** gratis (plan Free de Cloudflare Workers, 100.000 consultas al día).
**Tiempo:** unos 10 minutos.

El código ya está listo en `mcp-worker/`. Solo faltan dos datos de tu cuenta de Cloudflare, guardados como secrets de GitHub. Yo no puedo crear el token por ti.

---

## Paso 1. Copiar el Account ID

1. Entra a **dash.cloudflare.com** y abre el dominio `datopais.cl`.
2. En la columna derecha de la página **Overview** aparece **Account ID**. Cópialo: es un texto de 32 letras y números.

## Paso 2. Crear el token de API

1. Arriba a la derecha, en tu ícono de perfil, entra a **My Profile → API Tokens → Create Token**.
2. Junto a la plantilla **Edit Cloudflare Workers**, aprieta **Use template**.
3. En **Account Resources** elige tu cuenta. En **Zone Resources** elige **Specific zone → datopais.cl**.
4. Aprieta **Continue to summary** y luego **Create Token**.
5. Copia el token. Cloudflare lo muestra **una sola vez**. No lo pegues en el chat ni en ningún archivo.

## Paso 3. Guardar ambos como secrets en GitHub

1. Entra a **github.com/nmellas/dato-pais → Settings → Secrets and variables → Actions → New repository secret**.
2. Crea dos secrets:
   - Nombre `CLOUDFLARE_API_TOKEN`, con el token del paso 2 como valor.
   - Nombre `CLOUDFLARE_ACCOUNT_ID`, con el Account ID del paso 1 como valor.

## Paso 4. Publicar

1. En el repositorio entra a **Actions → Publicar servidor MCP → Run workflow**.
2. En 1 o 2 minutos debería quedar en verde. Cloudflare crea solo el registro DNS de `mcp.datopais.cl`.
3. Avísame y yo:
   - pruebo la conexión;
   - agrego las instrucciones de conexión en /api.

Desde entonces, cada cambio en `mcp-worker/` se publica solo.

---

## Cómo se conecta un usuario (lo que irá en /api)

- **Claude (web o escritorio):** Configuración → Conectores → **Agregar conector personalizado**. Nombre: Dato País. URL: `https://mcp.datopais.cl/mcp`.
- **Claude Code:** `claude mcp add --transport http datopais https://mcp.datopais.cl/mcp`
- **Otras aplicaciones compatibles con MCP:** usar la URL anterior con transporte HTTP.

## Seguridad

- El servidor solo **lee** los archivos públicos de datopais.cl. No tiene base de datos, no guarda nada de los usuarios y no pide claves.
- El token de Cloudflare queda solo en los secrets de GitHub. Si alguna vez se filtra, bórralo en Cloudflare (My Profile → API Tokens) y crea otro.

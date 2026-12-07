# Tutorial: archivar la base de datos en Zenodo (DOI)

Zenodo es el repositorio abierto del CERN. Guarda una copia fechada de los datos de Dato País y le da un **DOI**,
el identificador que se usa para citar datos en papers. Cada mes se publica una versión nueva sola. Hay un DOI general
que apunta siempre a la última versión, y uno por versión para quien necesite citar los datos exactos que usó.

Solo se suben los datos (CSV de cada serie, catálogo y licencias), nunca el código del sitio. Toma unos 5 minutos.

## Paso 1. Crear tu cuenta en Zenodo
1. Entra a **zenodo.org** y aprieta **Sign up** (o **Log in**).
2. Lo más simple es entrar con tu cuenta de **GitHub** o de **ORCID**. Si tienes ORCID, conviene usarlo: queda ligado a tu perfil académico.

## Paso 2. Crear el token
1. Arriba a la derecha, en tu nombre, entra a **Applications**.
2. En **Personal access tokens** aprieta **New token**.
3. Nombre: `datopais-github`.
4. Marca los permisos **deposit:write** y **deposit:actions** (nada más).
5. Aprieta **Create** y copia el token. Zenodo lo muestra una sola vez. **No me lo pegues en el chat.**

## Paso 3. Guardarlo en GitHub
1. Entra a **github.com/nmellas/dato-pais → Settings → Secrets and variables → Actions → New repository secret**.
2. Nombre: `ZENODO_TOKEN`. Valor: el token que copiaste. Guarda.

## Paso 4. Primera publicación
1. En **github.com/nmellas/dato-pais → Actions → «Archivar datos en Zenodo»** aprieta **Run workflow**.
2. Al terminar (1 o 2 minutos), el registro aparece en tu perfil de Zenodo con su DOI.
3. Avísame «listo»: yo agrego el DOI y la cita al sitio (Acerca de, /api y cada ficha).

Después se publica sola el día 2 de cada mes.

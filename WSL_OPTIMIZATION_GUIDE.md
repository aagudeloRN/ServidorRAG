# Guía de Optimización de Windows y WSL para RAG

Para garantizar que el sistema RAG funcione sin interrupciones en su equipo (16GB RAM), es crucial optimizar tanto Windows como la configuración de WSL.

## 1. Implicaciones de los Límites de Memoria

Hemos configurado los siguientes límites en Docker:

- **Worker (4GB):** Suficiente para procesar PDFs estándar. Si intenta procesar un archivo gigante (>500 páginas con muchas imágenes) podría fallar. *Solución: Dividir el PDF.*
- **Neo4j (4GB):** El grafo se mantendrá en memoria hasta cierto tamaño. Si el grafo crece mucho, las consultas serán más lentas (lectura de disco), pero no colgará el PC.
- **Postgres (2GB):** Suficiente para miles de documentos.

**Beneficio Principal:** Evitamos que el consumo total supere los 12-13GB, dejando ~3-4GB para Windows. Esto previene que el sistema operativo se congele ("swapping").

## 2. Optimización de Windows (Host)

Mientras ejecuta el sistema RAG, intente liberar la mayor cantidad de RAM posible:

1. **Cerrar Navegadores:** Cada pestaña de Chrome/Edge consume 100-500MB. Cierre todo lo que no esté usando.
2. **Apps en Segundo Plano:** Cierre Teams, Slack, Spotify, Adobe Creative Cloud si no son necesarios.
3. **Docker Desktop:** Si usa Docker Desktop, vaya a *Settings > Resources > WSL 2* y asegúrese de que la integración esté activa. Si usa Hyper-V backend (menos común hoy), ajuste el slider de memoria a 12GB.

## 3. Configuración Crítica de WSL (.wslconfig)

Por defecto, WSL puede intentar tomar el 50% o más de su RAM, o a veces no liberarla. Para "fijar" el comportamiento y asegurar que Windows no se quede sin aire:

1. Abra el Explorador de Archivos en Windows.
2. Escriba `%UserProfile%` en la barra de dirección y presione Enter.
3. Busque un archivo llamado `.wslconfig`. Si no existe, créelo (click derecho > Nuevo > Documento de texto > renombrar a `.wslconfig` borrando el .txt).
4. Ábralo con el Bloc de Notas y pegue lo siguiente:

```ini
[wsl2]
# Limita WSL a 12GB. Deja 4GB para Windows.
memory=12GB
# Limita el swap (archivo de paginación) para evitar que crezca infinitamente en disco
swap=4GB
# Libera memoria no usada de vuelta a Windows agresivamente
autoMemoryReclaim=gradual
```

5. Guarde el archivo.
6. Abra una terminal (PowerShell) y ejecute: `wsl --shutdown`.
7. Vuelva a abrir su terminal de Ubuntu y arranque los servicios (`docker compose up -d`).

---

**Nota:** Con esta configuración + los límites de Docker que acabamos de aplicar, su sistema debería ser estable incluso bajo carga de ingestión.

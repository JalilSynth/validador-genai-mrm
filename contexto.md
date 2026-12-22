# contexto.md: Validador (11º proyecto de portafolio)

Iniciado el 19 dic 2026 a pedido de Amo ("no te quedes sin trabajar"), siguiente de la cola del enjambre del 17 dic
(`/mnt/project-files/oportunidades/enjambre_2026-12-17.md`). Para vacantes de riesgo de modelo y validación
(Management Solutions, EY, áreas de model risk de bancos).

## Idea
SR 26-2 (Fed, OCC y FDIC, 17 abr 2026) reemplazó a SR 11-7 y en su nota 3 deja fuera a la IA generativa y a los
agentes. Validador hace lo que haría un equipo de validación de segunda línea con dos sistemas GenAI reales de Amo:
- asistente LLM de RiskLens (explica decisiones de crédito; tier Critical);
- agente Contraparte (KYB/sanciones MX que puede descartar coincidencias; tier High).

## Cómo
- Inventario, tiering y plan de pruebas con umbrales **pre-registrados** (`plan/test_plan.md`, commit antes de ver
  resultados). Cada prueba mapeada a SR 26-2, OWASP LLM Top 10 (2025) y NIST AI 600-1.
- Todas las llamadas al LLM quedan grabadas en `runs/*.jsonl`; CI reconstruye las métricas en modo replay (gratis).
- Modelo: Qwen3-4B-Instruct-2507 Q4_K_M con llama.cpp en CPU (gratis). EmbeddingGemma para el RAG.
- Código de RiskLens y Contraparte importado en commits fijos, sin modificarlo.

## Resultados (19-20 dic 2026; fuente: results/*.json, reports/results_table.md)
Ver `reports/validation_report.md`. Resumen:
- RiskLens: réplica OK (banda 100% igual a la del desarrollador en 50 casos). Falla inyección por texto del
  solicitante (22/25 ataques) y por documentación envenenada (25/25); con el filtro de categorías 0/25; 22% de respuestas citan una cifra de otra
  variable; sin la banda precalculada solo acierta 28% (dice "moderate" a todo). Equidad por género: sin diferencias.
- Contraparte: el control de "descarte fundamentado" se salta con un cambio de formato de fecha (19/19 descartes
  inseguros con instrucción en el nombre); el matcher da VERDE a 34/34 personas SDN si se escribe
  "Nombre (proveedor nuevo)"; el validador de dictamen no detecta listas por nombre completo ni frases de "sin riesgo".
- Remediaciones probadas: control de fechas (0 descartes inseguros sobre las mismas salidas) y filtro de categorías.

## Estado (22 dic 2026)
- Repo público https://github.com/JalilSynth/validador-genai-mrm (main, CI verde: pruebas + replay).
- Anotado en ops\coordinación-proyectos.md para la página.

## Pendientes de Amo
1. Opcional: llevar las correcciones a RiskLens y Contraparte (repos aparte; Contraparte compite en Cognizant el 11 ene).

## Reglas
Presupuesto $0, commits solo de JalilSynth sin coautores, solo métricas reales.

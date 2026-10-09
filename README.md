## Username OSINT: limitaciones

El módulo devuelve `found`, `not_found`, `unknown` o `error` por plataforma:

- `found`: el código HTTP coincide con la regla configurada y no hay texto de "no existe" en el cuerpo.
- `not_found`: el código indica que no existe, o el cuerpo contiene el texto de error configurado (soft 404).
- `unknown`: respuestas que no permiten concluir nada, como redirecciones (3xx), bloqueos (403) o límite de peticiones (429). No se redirigen automáticamente para no confundir un alias antiguo con uno vigente.
- `error`: fallo de red o timeout.

Un `unknown` no es un falso negativo: significa que la plataforma no ha dado una respuesta fiable. Las reglas viven en `data/platforms.json`.
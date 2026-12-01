# Ficha de tareas · Prueba breve de usabilidad (S22) — La Banca

> **Estado del registro:** completo para P01 y P02 (T1 a T3). Algunas observaciones provienen de las notas del equipo de la entrega anterior y solo se incorporó lo que coincide con La Banca.

> **Referencia automatizada:** ver `pruebas_tareas_automatizadas.md` y `06_pruebas_tareas_automatizadas.csv` (no sustituyen los registros de participantes).

**Prototipo:** La Banca (`prototipo_corregido/index.html`) · **Participantes:** P01 y P02 · **Fecha:** 30 de noviembre de 2026 · **Idioma inicial:** es-PE

## 1. Preparación
| Rol | Integrante del equipo |
| --- | --- |
| Moderador (lee el guion, no ayuda) | Jesús Mamani |
| Observador (anota fallos, bloqueos y tiempo) | Diego Checya |
| Analista (consolida y prioriza) | Eduardo Castillejo |
| Participante | P01 / P02 (persona externa) |

- [x] Consentimiento verbal obtenido (P01) · [x] (P02)
- **Guion neutral:** "Realice la tarea como lo haría normalmente; describa en voz alta lo que observa." No explicar dónde hacer clic. Detener la tarea si hay bloqueo.

## 2. Tareas y criterios de éxito
| Tarea | Consigna al participante | Criterio de éxito |
| --- | --- | --- |
| T1 | Publique un aviso de prueba para la comunidad. | Llega a la confirmación y ve su aviso sin ayuda |
| T2 | Averigüe cuánto dura una publicación, cuánto tiempo le queda a una en particular y cuándo vence. | Localiza la vigencia (24 horas), el tiempo restante y el vencimiento sin ensayo/error excesivo |
| T3 | Cambie el idioma de la pantalla y diga si entiende los textos, la fecha y la hora. | Textos y formatos coherentes con el idioma |

## 3. Registro por participante
### Ejecución automatizada (referencia; no es un participante humano)
| Versión | Tarea | Cumple (S/N) | Acciones | Errores observados | Evidencia |
| --- | --- | --- | --- | --- | --- |
| Original | T1 | S | 7 | 3 errores al enviar vacío; el foco queda en el botón; "Ver publicación" abre el listado | `06_pruebas_tareas_automatizadas.csv` |
| Original | T2 | N | 1 | Sin fecha ni hora de vencimiento (H-04) | ídem |
| Original | T3 | N | 0 | No existe control de idioma (H-01) | ídem |
| Corregido | T1 | S | 7 | Foco al primer campo con error; "Ver publicación" abre el detalle | ídem |
| Corregido | T2 | S | 1 | Ninguno | ídem |
| Corregido | T3 | S | 1 | Ninguno | ídem |

### Participantes humanos
| Participante | Tarea | Éxito (S/N) | Tiempo (s) | Errores observados | Comentario (sin datos personales) | Evidencia |
| --- | --- | --- | --- | --- | --- | --- |
| P01 (estudiante, usuaria frecuente, celular) | T1 | S | No cronometrado | Ninguno reportado; tiempo de carga de 0.5 s; la publicación se registró casi al instante | La interfaz es intuitiva y fácil de usar (resumido por el equipo) | Notas del equipo; H-06 |
| P01 | T2 | S | No cronometrado | Ninguno reportado; tiempo de carga de 0.5 s | Respuesta: la publicación dura 24 h desde que se publica | Notas del equipo; H-04 |
| P01 | T3 | S | 14 | 0 (usó el selector de idioma de la cabecera en móvil; textos y fecha de vencimiento cambiaron al instante) | "Todo cambia a inglés" (fragmento) | `despues_ahora_en-US.png` |
| P02 (estudiante, laptop) | T1 | S | 31 | 0 (Tab, Espacio y Enter sin bloqueos; foco visible y etiquetas asociadas); publicación casi instantánea | "Con Tab se ve bien dónde está el cursor y al guardar confirma claro" (fragmento). Es similar a usar otra red social (resumido por el equipo) | `pruebas_tareas_automatizadas.md` |
| P02 | T2 | S | No cronometrado | Ninguno reportado; tiempo de carga de 0.5 s | Respuesta: la publicación dura 24 h desde que se publica | Notas del equipo; H-04 |
| P02 | T3 | S | 12 | 0 (alternó idiomas; la confirmación previa también se tradujo) | "Cambia todo coherente, incluso el mensaje de confirmación que había salido antes se traduce solo." | `despues_confirmacion_es-PE.png`, `despues_confirmacion_en-US.png` |

**No se incorporó por no coincidir con La Banca:** lo que se refería a pantallas, campos y datos que La Banca no tiene (contadores fijos, códigos de ticket, un campo de asunto, enlaces de menú duplicados, fecha y monto en PEN).

## 4. Resumen del analista
| Tarea | P01 | P02 | Problema observado | Hallazgo relacionado (H-xx) | Sev. 0–4 |
| --- | --- | --- | --- | --- | --- |
| T1 | S | S (31 s) | Ninguno reportado; la publicación se registra casi al instante | H-06 (corregido) | 0 |
| T2 | S | S | Ninguno reportado: ambos entendieron que la publicación dura 24 h desde que se publica | H-04 (corregido) | 0 |
| T3 | S (14 s) | S (12 s) | Ninguno; el cambio entre es-PE y en-US actualiza textos y vencimiento | H-01 (corregido) | 0 |

**Tarea que falló (a repetir en el trabajo independiente):** ninguna; ambos participantes completaron T1, T2 y T3.
**Limitaciones:** solo 2 participantes; no representativo; prototipo con datos ficticios; no se cronometraron T1 (P01) ni T2; solo se registró un tiempo de carga de 0.5 s.

## 5. Conclusión

* **Qué funcionó:** ambos publicaron sin ayuda y la publicación se registró casi al instante; entendieron que el aviso dura 24 horas; el cambio de idioma es-PE / en-US actualizó textos y vencimiento; los comentarios describieron la interfaz como intuitiva, fácil de usar y similar a una red social.
* **Problema principal:** ninguno; no se observaron dudas ni errores en las tres tareas.
* **Tarea que falló y se repetirá:** ninguna.

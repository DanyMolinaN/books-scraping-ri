# Conclusiones del experimento

Resumen de [M5](M5-resultados.md), [M8](M8-resultados.md) y [su análisis](M8-analisis.md). Cifras
sobre 50 fichas y 6 consultas, salvo que se indique otra cosa.

## ¿Qué se ganó y qué se perdió al extraer selectivamente?

Con BM25 en el catálogo completo, B superó a A: P@5 de 0,633 a 0,767 y NDCG@10 de 0,588 a 0,687. Se
ganó al quitar el texto de la plantilla, que en q3 anulaba la palabra *purpose*. Se perdió texto que
a veces ayudaba por casualidad: en q2, A acertaba tres libros por una palabra de la lista de otros
libros. La mejora depende mucho de q3 y no ocurre en todas las consultas.

## ¿En qué condiciones conviene un LLM frente a reglas?

En este sitio, de estructura uniforme, convienen las reglas: 100 % frente a 79,4 % de exactitud y
una mediana de 0,008 s frente a 140 s por ficha. El LLM aportó lo que las reglas no hacen, inferir
temas y público. Podría convenir para páginas sin una estructura estable, pero este experimento no
lo demuestra: con HTML alterado, su resultado mezcla campos que bajan y campos que suben.

## ¿Cómo afectó la representación al ranking?

En la muestra, C50 con el modelo denso tuvo el NDCG@10 más alto (0,857), cerca de B50 (0,830) y A50
(0,806). Con BM25 los tres quedan entre 0,50 y 0,52. Cambiar de BM25 al modelo denso tuvo más efecto
que cambiar de representación. Con 6 consultas no se afirma que C sea mejor.

## ¿Qué errores descubrieron la revisión cruzada y las ejecuciones reales?

Las pruebas iniciales no los detectaron. Varias revisiones se hicieron con ayuda de IA y están en el
[registro](../review_log.md).

- M2: cuatro casos fallaban en la revisión y se corrigieron en el Issue #10.
- M4: `category` salía como una ruta, con evidencia literal y verificada. Se vio al comparar con M3.
- M4: una ficha sin respuesta válida no dejaba fila y un *timeout* detenía toda la corrida.
- M4: la temática principal salió nula en las 49 fichas de la primera corrida real del
  enriquecimiento.
- M5: se aceptaba un gold sin llenar y la robustez dependía de una carpeta que Git ignora.
- M6: caracteres invisibles impedían limpiar descripciones reales, y Git cambiaba los finales de
  línea de los corpus.

## Limitaciones

Solo un sitio, una muestra casi sin campos ausentes, 10 fichas para la robustez y 6 consultas. El
modelo denso truncó 17 de 50 documentos en A50. El *pooling* de A y B no está confirmado con el
profesor, los juicios del *pool* no fueron independientes y la latencia del LLM se midió en una corrida
aparte de la que produjo los valores.

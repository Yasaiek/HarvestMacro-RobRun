<p align="center"><img src="../img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">Una pequeña macro de Windows para Rob Run. Espera a que crezcan las plantas de tus Grow Tables, las cosecha y guarda las bolsas en la caja fuerte. Solo mira la pantalla y pulsa teclas – no toca el juego.</p>
<p align="center"><a href="../../README.md" title="English"><img src="../flags/en.svg" width="24" alt="English"></a> <a href="README.pl.md" title="Polski"><img src="../flags/pl.svg" width="24" alt="Polski"></a> <a href="README.de.md" title="Deutsch"><img src="../flags/de.svg" width="24" alt="Deutsch"></a> <a href="README.es.md" title="Español"><img src="../flags/es.svg" width="24" alt="Español"></a> <a href="README.fr.md" title="Français"><img src="../flags/fr.svg" width="24" alt="Français"></a> <a href="README.pt.md" title="Português"><img src="../flags/pt.svg" width="24" alt="Português"></a> <a href="README.ru.md" title="Русский"><img src="../flags/ru.svg" width="24" alt="Русский"></a> <a href="README.uk.md" title="Українська"><img src="../flags/uk.svg" width="24" alt="Українська"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest"><b>⬇ Descargar para Windows</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/?lang=es"><b>🌐 Web</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Informar de un error</a> &nbsp;·&nbsp;
  <a href="#support">☕ Apoyar</a>
</p>

> [!WARNING]
> **Solo con fines educativos.** Este proyecto muestra, con Rob Run como ejemplo, cómo funcionan la lectura de pantalla y el control automático de teclado y ratón. Usar macros así en juegos online **va contra las normas de la mayoría de los juegos** y **puede acabar en un baneo**, a veces para siempre. El autor no anima a usarla en el juego y **no se hace responsable** de baneos, progreso perdido ni otras consecuencias. Si la ejecutas, es tu decisión y tu riesgo.

<p align="center"><img src="../img/panel-es.png" alt="Ventana de Harvest Macro" width="820"></p>

**Prueba el programa entero en tu navegador, sin instalarlo: [yasaiek.github.io/HarvestMacro-RobRun](https://yasaiek.github.io/HarvestMacro-RobRun/?lang=es#try)**

## Qué hace

- **Espera la cosecha**: Vigila el aviso «Harvest» y actúa solo cuando la planta está lista.
- **Recorre tu ruta**: Mesa → mesa → caja fuerte → vuelta. Todas las mesas y cajas que quieras.
- **Vacía la bolsa**: Abre la caja fuerte, pasa las bolsas con Ctrl+clic y vuelve a la primera mesa.
- **Ruta lista o propia**: Elige una de las 6 rutas incluidas, o recorre la tuya una vez con F4 y la macro la repite.
- **Modo automático (beta)**: sin elegir ni grabar rutas. Comprueba qué mesas tienes, lee las plantas y las mejoras, cosecha y llena la caja fuerte.
- **Lo muestra todo en 3D**: Tu habitación, el personaje, la ruta, un reloj sobre cada mesa y el valor de la caja fuerte.
- **Mesas como las tuyas**: Haz clic en una mesa y cámbiala al momento: ventilador, bomba, lámpara UV y cada uno de los 6 huecos por separado: verde, morado, dorado o vacío.
- **Caja fuerte como en el juego**: Haz clic en la caja fuerte de la habitación 3D y se abre una ventana con sus huecos y bolsas: cuántas hay de cada tipo y cuánto valen. Sirve para T1, T2 y T3, con 54, 108 o 162 huecos.
- **Discord**: Pega la dirección de un webhook y el programa escribirá en tu canal, en su idioma. Tú eliges cada cuánto y qué: el valor de la caja fuerte, lo llena que está, vueltas, ganancias. También avisa si la macro se para sola.
- **12 temas, clima y efectos** o todo apagado con un clic (*Ajustes → Rendimiento*).
- **Una ventana pequeña**: Solo la habitación en 3D, qué pasa ahora y qué tecla pulsar. Se queda encima del juego.
- **Se corrige sola**: Comprueba la brújula y los avisos tras cada tramo para que la ruta no se desvíe.
- **Nada que instalar**: Un solo archivo .exe. Sin instalador y sin Python.
- **8 idiomas**: Español, inglés, polaco, alemán, francés, portugués, ruso y ucraniano.
- **Se actualiza sola**: Al iniciar descarga la versión nueva de GitHub, comprueba su SHA-256 y guarda la anterior como copia.

## Cómo empezar

1. **Descarga el .exe.** Descarga HarvestMacro.exe y ponlo en su propia carpeta: tus ajustes y rutas se guardan al lado.
2. **Haz doble clic.** Sin instalar nada. Si Windows muestra una ventana azul, pulsa «Más información» → «Ejecutar de todas formas». El primer inicio tarda unos segundos.
3. **Elige una ruta.** Elige una ruta lista para tu número de mesas. ¿Tu habitación es distinta? Pulsa F4 y graba la tuya.
4. **Pulsa F8.** Colócate en la primera mesa de forma que se vea el aviso «Harvest» y pulsa F8. Otra vez F8 para parar.

¿El juego se ejecuta como administrador? Clic derecho en el programa → *Ejecutar como administrador*.

**¿Con qué está hecho?** La ventana, los ajustes, las rutas y las actualizaciones están en Rust (`src/`); la macro en sí, en Python (`core/macro.py`, `core/auto.py`), y el Python que necesita ya va dentro del `.exe`. GitHub genera cada versión a partir de este código.

### Modo automático (beta)

En la ventana principal cambia de *Rutas* a *Automático*. No hay que grabar nada:

1. Ponte en la mesa 1 y apunta a la mesa hasta que aparezca «Harvest».
2. Pulsa **F5** para dar una vuelta de prueba o directamente **F8**.
3. En la primera vuelta la macro comprueba cada sitio de mesa y anota el color de las plantas, el ventilador, la bomba y la lámpara en la pestaña *Mesas*. Después espera en la mesa 1 y sale cuando hay algo listo.

**Qué aporta**  
No grabas nada ni eliges ruta. La macro comprueba qué mesas tienes, se salta las vacías y anota sola el color de las plantas, el ventilador, la bomba y la lámpara UV. Recuerda cuándo estará lista cada mesa, así que solo sale cuando hay algo que cosechar y va solo hasta donde hace falta.

**Cómo funciona**  
La primera vuelta es para conocer la sala: la macro se acerca a cada sitio de mesa, mira si aparece el aviso «Harvest» y luego abre la ventana de la mesa. Camina por recorridos grabados por una persona, los mismos de las rutas incluidas, y la brújula y los avisos corrigen cada paso. Después espera en la mesa 1. Conoce la sala con 6 mesas en dos filas; si las tuyas están de otra forma, graba tu propia ruta. En la ventana principal puedes desactivar que mire las mesas; entonces la macro cosecha enseguida.

**¿Puede detectarlo el juego?**  
Sí, puede. La macro no lee la memoria del juego, no cambia sus archivos ni inyecta nada: hace capturas de pantalla y pulsa teclas a través de Windows. Aun así, un juego puede reconocer pulsaciones simuladas o muchas horas del mismo bucle, y otros jugadores pueden denunciarte. El riesgo de baneo es el mismo que con las rutas y nadie puede prometer que no exista.

Es una versión experimental. Puede perderse o engancharse con algo, así que al principio no la pierdas de vista.

### Tu propia ruta

Mira primero si te sirve una ruta lista en la pestaña *Rutas*. Si tus mesas están de otra forma, graba la tuya:

1. Colócate en la primera mesa y pulsa **F4**.
2. Ve a cada mesa siguiente y a la caja fuerte, y pulsa **F4** en cada una.
3. Vuelve a la primera mesa y pulsa **F3**.
4. Pulsa **F5** para probar la ruta y luego **F8** para ponerla en marcha.

**Qué no haces**

- **No coseches** (E): la macro cosecha sola.
- **No abras la caja fuerte ni el inventario** ni muevas las bolsas: la macro lo hace en cada caja.
- **No esperes** a las plantas: recorre la ruta una vez y ya está.

¿Por qué? Al grabar, cada movimiento del ratón se guarda como un giro de cámara. Mover el cursor en el inventario desviaría la ruta.

### Teclas

| Tecla | Qué hace |
|---|---|
| **F8** | **Inicio / parar.** Inicia la macro: espera en la mesa 1 a que la planta esté lista, cosecha, recorre tu ruta, guarda las bolsas en la caja fuerte y vuelve a empezar. Púlsala otra vez para parar lo que esté en marcha: el trabajo, la prueba o una grabación (una grabación parada así no se guarda). |
| **F5** | **Probar la ruta.** Recorre toda la ruta varias veces sin esperar a las plantas (ajuste «Vueltas de prueba»). Cosecha solo lo que está listo, anota en el registro lo que ve en cada parada y termina con un resumen. |
| **F4** | **Grabar una ruta / guardar un punto.** La primera pulsación, en la mesa 1 con el aviso «Harvest» visible, empieza a grabar: tú caminas y la macro guarda el movimiento. Luego púlsala en cada mesa siguiente y en la caja fuerte; la macro distingue por el aviso cuál es cuál. |
| **F3** | **Terminar la grabación.** Cuando vuelvas a la mesa 1, púlsala para terminar y guardar la ruta. Después F5 la prueba y F8 empieza el trabajo. |
| **F7** | **Calibrar el ratón.** Mide la sensibilidad de tu ratón en la brújula con unos pequeños movimientos de cámara, para que los giros sean exactos. Quédate quieto mientras tanto. En el primer inicio se hace sola. |
| **F6** | **Diagnóstico.** Anota en el registro lo que ve la macro ahora mismo (aviso, inventario, brújula, bolsas) y guarda debug_ramka.bmp y debug_kompas.bmp junto al programa. Útil cuando algo no funciona. |
| **F9** | **Salir.** Cierra el programa y suelta todas las teclas que mantenía pulsadas. |
| **E** | **Interactuar (cosechar, abrir la caja).** La macro la mantiene pulsada en la mesa hasta que se llena la barra (o la pulsa una vez, si mantener está desactivado) y la pulsa para abrir la caja fuerte. |
| **Z** | **Se pulsa cada pocos minutos.** Se pulsa cada pocos minutos, siempre en un momento tranquilo: esperando en una mesa, nunca al cosechar o caminar. La frecuencia se elige en los ajustes (0 = nunca). |
| **Esc** | **Cerrar el inventario.** Cuando las bolsas están en la caja fuerte, la macro pulsa Esc para cerrar el inventario y vuelve. |
| **Ctrl** | **Ctrl + clic.** La macro mantiene Ctrl y hace clic en las bolsas para pasarlas de golpe a la caja fuerte. Al grabar una ruta también se guarda agacharse con Ctrl. |
| **W A S D**, **Shift**, **Space**, **C** | **Movimiento: se guarda con la ruta.** Mientras grabas una ruta (F4), la macro guarda estas teclas y el ratón, y luego los reproduce 1:1. Camina exactamente como caminaste tú. |

**Cambiar las teclas:** en el programa, *Ajustes → Teclas*: las de la macro F3–F9 y las del juego E y Z. **Cambiar el idioma:** *Ajustes → Programa*. La primera vez usa el idioma de Windows.

### Contador anónimo

La web muestra cuánta gente está cosechando, en cuántas mesas, y cuánta CPU y memoria usa el programa de media. Para eso, el programa envía cada 10 minutos (y al iniciar o parar): si la macro está en marcha, el número de mesas de la ruta, el número de cosechas, su uso medio de CPU y memoria, y su versión. Usa un número al azar que se crea de nuevo en cada inicio. Sin nombres, sin cuentas y sin nada del juego; las direcciones IP no se guardan. Para que nadie falsee las cifras, el servidor conserva hasta 3 días un hash de la dirección y la fecha. Se apaga en *Ajustes → Programa → Contador anónimo*. El código del servidor está en [`worker/`](../../worker/worker.js).

## Preguntas

**¿Está permitido?**  
En la mayoría de los juegos online, no. Automatizar el juego incumple sus normas y puede acabar en un baneo. Este proyecto muestra cómo funcionan estas herramientas.

**¿Se inyecta en el juego o lee su memoria?**  
No. Hace una captura de parte de la ventana del juego y mira los píxeles. Las teclas y el ratón van por la vía normal de Windows.

**No ve el aviso o la brújula.**  
El juego debe estar visible (en ventana o sin bordes). Sirve cualquier resolución, de 1280×720 a 4K; 16:9 es lo más seguro y las demás se adaptan. Las superposiciones (Discord, contador de FPS) no deben tapar el centro de la pantalla ni la brújula. Pulsa F6 para ver lo que ve la macro; los detalles van a makro_harvest_log.txt.

**Windows avisa sobre el archivo .exe.**  
El archivo no está firmado, porque un certificado cuesta unos cientos de dólares al año, así que la primera vez Windows muestra una ventana azul: pulsa «Más información» → «Ejecutar de todas formas». El código es abierto y cada versión trae sumas SHA-256. ¿Prefieres ver exactamente qué ejecutas? El .exe se genera automáticamente a partir del código de GitHub, y allí puedes leerlo entero.

**¿De qué está hecha la ventana?**  
Es una página dentro del propio archivo de la macro, mostrada por Microsoft Edge (o Chrome) sin barra de direcciones. Solo funciona en tu PC, y nada más puede controlar la macro a través de ella.

<h2 id="support">☕ Apoya al autor</h2>

Es gratis y lo hace una sola persona en su tiempo libre. Si te pareció interesante, un café ayuda. ¡Gracias! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Aviso legal

Solo con fines educativos. Usarla en un juego online incumple sus normas y puede hacer que baneen tu cuenta. El autor no anima a usarla y no responde de baneos, progreso perdido ni otras consecuencias. Sin relación con Rob Run ni con sus desarrolladores. Licencia MIT.

<p align="center"><img src="../img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">Uma pequena macro de Windows para Rob Run. Ela espera as plantas das suas Grow Tables crescerem, colhe e guarda os saquinhos no cofre. Só olha a tela e aperta teclas – não mexe no jogo.</p>
<p align="center"><a href="../../README.md" title="English"><img src="../flags/en.svg" width="24" alt="English"></a> <a href="README.pl.md" title="Polski"><img src="../flags/pl.svg" width="24" alt="Polski"></a> <a href="README.de.md" title="Deutsch"><img src="../flags/de.svg" width="24" alt="Deutsch"></a> <a href="README.es.md" title="Español"><img src="../flags/es.svg" width="24" alt="Español"></a> <a href="README.fr.md" title="Français"><img src="../flags/fr.svg" width="24" alt="Français"></a> <a href="README.pt.md" title="Português"><img src="../flags/pt.svg" width="24" alt="Português"></a> <a href="README.ru.md" title="Русский"><img src="../flags/ru.svg" width="24" alt="Русский"></a> <a href="README.uk.md" title="Українська"><img src="../flags/uk.svg" width="24" alt="Українська"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest"><b>⬇ Baixar para Windows</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/?lang=pt"><b>🌐 Site</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Relatar um erro</a> &nbsp;·&nbsp;
  <a href="#support">☕ Apoiar</a>
</p>

> [!WARNING]
> **Apenas para fins educativos.** Este projeto mostra, com Rob Run como exemplo, como funcionam a leitura de tela e o controle automático de teclado e mouse. Usar macros assim em jogos online **é contra as regras da maioria dos jogos** e **pode dar ban**, às vezes permanente. O autor não incentiva o uso no jogo e **não se responsabiliza** por bans, progresso perdido nem outras consequências. Se você rodar, a decisão e o risco são seus.

<p align="center"><img src="../img/panel-pt.png" alt="Janela do Harvest Macro" width="820"></p>

**Experimente o programa inteiro no navegador, sem instalar: [yasaiek.github.io/HarvestMacro-RobRun](https://yasaiek.github.io/HarvestMacro-RobRun/?lang=pt#try)**

## O que ela faz

- **Espera a colheita**: Observa o aviso “Harvest” e só age quando a planta está pronta.
- **Anda pela sua rota**: Mesa → mesa → cofre → volta. Quantas mesas e cofres você quiser.
- **Esvazia a bolsa**: Abre o cofre, passa os sacos com Ctrl+clique e volta para a primeira mesa.
- **Rota pronta ou sua**: Escolha uma das 6 rotas incluídas, ou ande a sua uma vez com F4 e a macro repete.
- **Modo automático (beta)**: sem escolher nem gravar rota. Confere quais mesas você tem, lê as plantas e as melhorias, colhe e enche o cofre.
- **Mostra tudo em 3D**: Seu quarto, o personagem, a rota, um relógio sobre cada mesa e o valor do cofre.
- **Mesas como as suas**: Clique em uma mesa e mude na hora: ventilador, bomba, lâmpada UV e cada um dos 6 lugares separadamente – verde, roxo, dourado ou vazio.
- **Cofre como no jogo**: Clique no cofre do quarto 3D e abre uma janela com os espaços e os saquinhos: quantos há de cada tipo e quanto valem. Funciona com T1, T2 e T3, com 54, 108 ou 162 espaços.
- **Discord**: Cole o endereço de um webhook e o programa escreve no seu canal, no idioma dele. Você escolhe a frequência e o conteúdo: valor do cofre, quanto está cheio, voltas, ganhos. Também avisa quando a macro para sozinha.
- **12 temas, clima e efeitos** ou tudo desligado com um clique (*Ajustes → Desempenho*).
- **Uma janela pequena**: Só o quarto em 3D, o que está acontecendo e qual tecla apertar. Fica por cima do jogo.
- **Se corrige sozinha**: Confere a bússola e os avisos depois de cada trecho, para a rota não desviar.
- **Nada para instalar**: Um único arquivo .exe. Sem instalador e sem Python.
- **8 idiomas**: Português, inglês, polonês, alemão, espanhol, francês, russo e ucraniano.
- **Se atualiza sozinha**: Ao iniciar, baixa a versão nova do GitHub, confere o SHA-256 e guarda a antiga como cópia.

## Como começar

1. **Baixe o .exe.** Baixe o HarvestMacro.exe e coloque em uma pasta própria: seus ajustes e rotas ficam salvos ao lado.
2. **Dê dois cliques.** Sem instalação. Se o Windows mostrar uma janela azul, clique em “Mais informações” → “Executar assim mesmo”. O primeiro início leva alguns segundos.
3. **Escolha uma rota.** Pegue uma rota pronta para o seu número de mesas. Seu quarto é diferente? Aperte F4 e grave a sua.
4. **Aperte F8.** Fique na primeira mesa de modo que o aviso “Harvest” apareça e aperte F8. F8 de novo para parar.

O jogo roda como administrador? Clique com o botão direito no programa → *Executar como administrador*.

**Em que foi escrito?** A janela, as configurações, as rotas e as atualizações são em Rust (`src/`); a macro em si é em Python (`core/macro.py`, `core/auto.py`), e o Python necessário já vem dentro do `.exe`. O GitHub gera cada versão a partir deste código.

### Modo automático (beta)

Na janela principal, mude de *Rotas* para *Automático*. Não precisa gravar nada:

1. Fique na mesa 1 e mire na mesa até aparecer “Harvest”.
2. Aperte **F5** para uma volta de teste ou direto **F8**.
3. Na primeira volta a macro confere cada lugar de mesa e anota a cor das plantas, o ventilador, a bomba e a lâmpada na aba *Mesas*. Depois espera na mesa 1 e sai quando algo fica pronto.

**O que você ganha**  
Você não grava nada nem escolhe rota. A macro confere quais mesas você tem, pula as vazias e anota sozinha a cor das plantas, o ventilador, a bomba e a lâmpada UV. Ela lembra quando cada mesa vai ficar pronta, então só sai quando há algo para colher e vai só até onde precisa.

**Como funciona**  
A primeira volta é para conhecer a sala: a macro vai até cada lugar de mesa, vê se aparece o aviso “Harvest” e depois abre a janela da mesa. Ela anda por caminhos gravados por uma pessoa, os mesmos das rotas prontas, e a bússola e os avisos corrigem cada passo. Depois espera na mesa 1. Ela conhece a sala com 6 mesas em duas fileiras; se as suas estão de outro jeito, grave sua própria rota. Você pode desligar essa conferência das mesas na janela principal; aí a macro já começa colhendo.

**O jogo pode detectar?**  
Pode. A macro não lê a memória do jogo, não muda os arquivos dele nem injeta nada: ela tira capturas de tela e aperta teclas pelo Windows. Mesmo assim, um jogo pode reconhecer teclas simuladas ou muitas horas do mesmo ciclo, e outros jogadores podem denunciar você. O risco de ban é o mesmo das rotas, e ninguém pode prometer que ele não existe.

É uma versão experimental. Pode se perder ou esbarrar em algo, então fique de olho no começo.

### Sua própria rota

Veja primeiro as rotas prontas na aba *Rotas*. Se as suas mesas ficam em outro lugar, grave a sua:

1. Fique na primeira mesa e aperte **F4**.
2. Vá até cada mesa seguinte e até o cofre, e aperte **F4** em cada um.
3. Volte à primeira mesa e aperte **F3**.
4. Aperte **F5** para testar a rota e depois **F8** para rodar.

**O que você não faz**

- **Não colha** (E) – a macro colhe sozinha.
- **Não abra o cofre nem o inventário** e não mova os sacos – a macro faz isso em cada cofre.
- **Não espere** as plantas – é só andar a rota uma vez.

Por quê? Durante a gravação, cada movimento do mouse é salvo como giro da câmera. Mexer o cursor no inventário faria a rota desviar.

### Teclas

| Tecla | O que faz |
|---|---|
| **F8** | **Início / parar.** Inicia a macro: espera na mesa 1 até a planta ficar pronta, colhe, anda a sua rota, guarda os sacos no cofre e recomeça. Aperte de novo para parar o que estiver rodando – o trabalho, o teste ou uma gravação (parada assim, ela não é salva). |
| **F5** | **Testar a rota.** Anda a rota inteira algumas vezes sem esperar as plantas (ajuste “Voltas no teste”). Colhe só o que está pronto, anota no registro o que vê em cada parada e termina com um resumo. |
| **F4** | **Gravar uma rota / salvar um ponto.** O primeiro toque, na mesa 1 com o aviso “Harvest” visível, começa a gravar – você anda, a macro salva o movimento. Depois aperte em cada mesa seguinte e no cofre; pelo aviso, a macro sabe qual é qual. |
| **F3** | **Terminar a gravação.** De volta à mesa 1, aperte para terminar e salvar a rota. Depois F5 testa e F8 começa o trabalho. |
| **F7** | **Calibrar o mouse.** Mede a sensibilidade do seu mouse na bússola com alguns movimentos pequenos da câmera, para os giros ficarem exatos. Fique parado enquanto isso. No primeiro início ela faz isso sozinha. |
| **F6** | **Diagnóstico.** Anota no registro o que a macro vê agora – aviso, inventário, bússola, sacos – e salva debug_ramka.bmp e debug_kompas.bmp ao lado do programa. Útil quando algo não funciona. |
| **F9** | **Sair.** Fecha o programa e solta todas as teclas que estava segurando. |
| **E** | **Interagir (colher, abrir o cofre).** A macro segura esta tecla na mesa até a barra encher (ou aperta uma vez, se segurar estiver desligado) e aperta para abrir o cofre. |
| **Z** | **Apertada a cada poucos minutos.** Apertada a cada poucos minutos, sempre em um momento calmo – esperando na mesa, nunca colhendo ou andando. A frequência fica nos ajustes (0 = nunca). |
| **Esc** | **Fechar o inventário.** Com os sacos no cofre, a macro aperta Esc para fechar o inventário e volta. |
| **Ctrl** | **Ctrl + clique.** A macro segura Ctrl e clica nos sacos para passá-los de uma vez ao cofre. Ao gravar uma rota, agachar com Ctrl também é salvo. |
| **W A S D**, **Shift**, **Space**, **C** | **Movimento – salvo com a rota.** Enquanto você grava uma rota (F4), a macro salva estas teclas e o mouse e depois repete tudo 1:1. Ela anda exatamente como você andou. |

**Mudar as teclas:** no programa, em *Ajustes → Teclas* – as da macro F3–F9 e as do jogo E e Z. **Mudar o idioma:** *Ajustes → Programa*. Na primeira vez, ele usa o idioma do Windows.

### Contador anônimo

O site mostra quantas pessoas estão colhendo agora, em quantas mesas, e quanta CPU e memória o programa usa em média. Para isso, o programa envia a cada 10 minutos (e ao iniciar ou parar): se a macro está rodando, o número de mesas da rota, o número de colheitas, seu uso médio de CPU e memória, e sua versão. Ele usa um número aleatório, criado de novo a cada início. Sem nomes, sem contas e sem nada do jogo; os endereços IP não são guardados. Para ninguém falsificar os números, o servidor guarda por até 3 dias um hash do endereço e da data. Desligue em *Ajustes → Programa → Contador anônimo*. O código do servidor está em [`worker/`](../../worker/worker.js).

## Perguntas

**É permitido?**  
Na maioria dos jogos online, não. Automatizar o jogo quebra as regras e pode levar a banimento. Este projeto existe para mostrar como essas ferramentas funcionam.

**Ela se injeta no jogo ou lê a memória dele?**  
Não. Ela captura uma parte da janela do jogo e olha os pixels. Teclas e mouse seguem o caminho normal do Windows.

**Ela não vê o aviso ou a bússola.**  
O jogo precisa estar visível (em janela ou sem bordas). Qualquer resolução serve, de 1280×720 a 4K; 16:9 é a mais segura, as outras são adaptadas. Sobreposições (Discord, contador de FPS) não podem cobrir o meio da tela nem a bússola. Aperte F6 para ver o que a macro vê; os detalhes vão para makro_harvest_log.txt.

**O Windows alerta sobre o arquivo .exe.**  
O arquivo não é assinado, porque um certificado custa algumas centenas de dólares por ano, então na primeira vez o Windows mostra uma janela azul: clique em “Mais informações” → “Executar assim mesmo”. O código é aberto e cada versão vem com somas SHA-256. Prefere ver exatamente o que roda? O .exe é gerado automaticamente a partir do código no GitHub, e você pode ler tudo lá.

**De que é feita a janela?**  
É uma página dentro do próprio arquivo da macro, mostrada pelo Microsoft Edge (ou Chrome) sem a barra de endereço. Ela só funciona no seu PC, e nada mais consegue controlar a macro por ela.

<h2 id="support">☕ Apoie o autor</h2>

É grátis e feito por uma pessoa nas horas vagas. Se achou interessante, um café ajuda. Obrigado! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Aviso legal

Apenas para fins educativos. Usar isto em um jogo online quebra as regras dele e pode fazer sua conta ser banida. O autor não incentiva o uso e não se responsabiliza por banimentos, progresso perdido ou outras consequências. Sem ligação com Rob Run nem com seus desenvolvedores. Licença MIT.

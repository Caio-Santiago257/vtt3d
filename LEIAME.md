# VTT 3D em primeira pessoa — protótipo

O mestre monta a cena no PC, vista de cima. Os jogadores entram pelo celular e veem o mapa em 3D pelos olhos do personagem.

## Como rodar

1. Instale o Node.js (versão LTS) em https://nodejs.org, se ainda não tiver.
2. Windows: dê dois cliques em `iniciar.bat`. Mac ou Linux: rode `./iniciar.sh`.
3. A tela do mestre abre em `http://localhost:3000/mestre`.
4. Os jogadores leem o QR code da tela do mestre com o celular, no mesmo Wi-Fi do PC.

Na primeira vez, o Windows pergunta se o Node pode aceitar conexões. Permita em **redes privadas**, senão os celulares não conseguem entrar.

Na primeira vez, o `iniciar.bat` (ou o `iniciar.sh`) roda `npm install` sozinho para baixar as dependências; precisa de internet só nessa hora. Se aparecer "npm não é reconhecido", o Node.js não está instalado: instale a versão LTS e abra um prompt novo.

## Tela do mestre

- **Colocar:** clique em um monstro ou objeto da lista e depois no mapa.
- **Mover:** arraste. Também funciona com os jogadores.
- **Girar / tamanho / remover:** selecione e use o painel, ou `Q`, `E` e `Delete`.
- **Portas:** clique em uma porta para abrir ou fechar.
- **Pausar movimento:** trava todos os jogadores onde estão.
- **Ponto de entrada:** onde os jogadores aparecem ao entrar.
- **Navegar:** botão direito arrasta o mapa, a roda do mouse dá zoom.

A cena é salva sozinha na pasta `data/` e volta quando você reinicia o servidor.

## Paredes e portas

Na seção **Paredes e portas**:

- **Desenhar parede / Desenhar porta:** arraste de um canto de quadrado a outro. Segure Shift para encaixar em meio quadrado. Diagonais funcionam.
- **Apagar:** clique ou arraste sobre uma parede para remover um quadrado dela por vez. Portas saem inteiras.

Enquanto a ferramenta está ativa, as paredes aparecem como linhas amarelas e as portas como linhas verdes. O 3D é refeito logo depois de cada alteração, para o mestre e para os jogadores.

## Mapas salvos

- **Salvar mapa atual:** guarda paredes, portas, terreno, bioma, monstros e objetos com um nome.
- **Lista de mapas:** clique no nome para abrir; o ✕ apaga o mapa salvo.
- **Novo mapa vazio:** cria um mapa em branco do tamanho que você escolher, para desenhar do zero.

Cada mapa salvo é um arquivo `.json` na pasta `mapas-salvos/`. Para levar um mapa para outro PC, copie o arquivo para a mesma pasta de lá.

## Mapas prontos: Covil do Dragão Negro

Na aba **Cena**, em **Mapas prontos**, o botão **Covil do Dragão Negro** troca o mapa da mesa. Antes, salve o mapa atual se quiser guardá-lo. O mapa vem de `mapas/prontos/covil-dragao-negro.json` e já traz o dragão no covil e quatro esqueletos nas ruínas. Os jogadores entram perto da estátua tombada, no sudoeste.

É um mapa grande: **64 × 64 quadrados (96 × 96 m)**, com relevo de verdade. O cenário foi recriado a partir das referências em `fontes/recebidos/covil-referencias/`:

- **Covil do dragão (noroeste):** caverna aberta cercada por paredões de rocha, com o chão coberto de ossos. Tem esqueletos humanos e sete esqueletos de criaturas grandes (quadrúpedes, chifrudos, serpentes). No fundo fica o tesouro: monte de ouro, baús, taças, gemas e aventureiros mortos em volta. No alto há um bosque de cogumelos que brilham, com um cogumelo gigante no meio.
- **Crista de rocha:** separa o covil do resto, em diagonal, e é coberta de matacões. A entrada é a **boca da caverna**, logo à frente do vau do rio. Quem voa alto passa por cima.
- **Rio:** fundo e sinuoso, de sudoeste para nordeste. Tem um **vau raso** na frente da boca da caverna. Nas partes fundas, os personagens nadam com a cabeça para fora.
- **Laboratório em ruínas (sudeste):** paredes com ameias quebradas, desmoronamentos, nichos de ossuário com crânios, canos de bronze e colunas caídas. Inundado pela água do pântano, e mais fundo quanto mais se entra:

  | Sala | Profundidade |
  |---|---|
  | D (entrada pela brecha norte) | 0,4 m |
  | Anexo | 0,7 m |
  | B | 0,9 a 1,7 m |
  | Corredor | 1,8 a 2,1 m |
  | C | 2,2 m |
  | A, a mais funda | 2,4 m |

  - Dentro: tanques de vidro (inteiros, com líquido verde que brilha, quebrados e tombados), mesas, estantes com livros, gaiolas com restos e frascos.
  - No meio da sala A, um **altar em degraus** seco, com crânios e velas.
  - O portão sul desabou e está bloqueado.
- **Pântano em volta:** musgo, lama, poças, juncos, ninfeias e árvores. A **cabeça colossal tombada** fica no sudoeste.
- **Borda:** do lado do covil, paredões altos. Do lado do pântano, uma fileira de árvores grandes e pedras. Há uma parede invisível bem na borda, e nem voando se passa. Ao longe, um fundo panorâmico de mata na névoa.
- **Regras:**
  - água e lama são terreno difícil;
  - o ataque de 1,5 m e o ataque de oportunidade funcionam igual;
  - as luzes vêm dos cogumelos, dos tanques, do altar, do tesouro e de uma fogueira na entrada.

**Gerar de novo** (depois de mudar a planta ou as texturas):

```
python3 fontes/mapas/covil_texturas.py      # texturas (1024 px; o fundo tem 4096 x 1024)
python3 fontes/mapas/covil_gerar.py         # relevo, água, mistura, colisão, vegetação, posições
python3 fontes/blender/covil_cenario.py     # ruínas, ossos, tesouro, cogumelos, estátua (GLB)
```

Os arquivos ficam em `public/assets/maps/covil/`. O motor de mapas com relevo está em `public/js/cenario.js` e serve para outros mapas prontos no mesmo formato: uma pasta com `dados.json`, `mistura_a.png`, `mistura_b.png`, as texturas em `tex/` e o GLB.

Peso do mapa:

| Arquivo | Tamanho |
|---|---|
| GLB | 12 MB |
| Texturas | 8 MB |
| Relevo e colisão | 0,2 MB |

Cada celular baixa tudo uma vez e guarda. O cenário tem cerca de 160 mil triângulos fixos, mais 95 mil do chão e as cópias leves de ossos, cogumelos e entulho.

## Mapas prontos: Encruzilhada da Floresta

Na aba **Cena**, em **Mapas prontos**, o botão **Encruzilhada da Floresta** carrega um mapa de batalha numa estrada antiga no meio da mata de pinheiros. Ele vem sem monstros: você coloca os inimigos que quiser. Os jogadores entram pela estrada do oeste.

É do mesmo tamanho do covil: **64 × 64 quadrados (96 × 96 m)**, com relevo de verdade. Foi recriado a partir das referências em `fontes/recebidos/estrada-referencias/`, que guarda a `Forest_Crossroads.jpg` e as vistas mandadas:

- **Estradas:** duas estradas de lajes de pedra se cruzam numa encruzilhada com uma placa de madeira.
  - A estrada leste–oeste é larga. A do norte para o sul é mais estreita.
  - As lajes são cinza-azuladas. Em alguns pontos faltam lajes ou há lama nas rodeiras.
  - As beiras são de terra batida, com blocos de pedra soltos (restos do meio-fio) e montinhos de blocos.
  - A estrada fica um pouco abaixo da mata, e o barranco de grama sobe dos lados.
- **Mata:**
  - pinheiros de três tamanhos, alguns quase pretos;
  - árvores de outono alaranjadas e arbustos amarelos e verdes;
  - três árvores mortas e brancas, pedras grandes, troncos caídos e tocos;
  - samambaias, touceiras com florzinhas e capim, mais densos na beira das estradas.
- **Poças:** poças escuras na mata. São terreno difícil.
- **Clareiras:** na encruzilhada e em volta dela, para a batalha caber.
- **Sombras:** a sombra das copas fica marcada no chão, na mesma direção do sol do jogo. Assim o mapa lê bem de cima, como na referência.
- **Em volta do mapa:**
  - a mata continua por 72 m para cada lado, com o relevo subindo devagar;
  - mais longe, o fundo panorâmico mostra a mata abrindo numa planície de capim, com bosques e fileiras de árvores, uma serra azulada e o céu de fim de tarde com nuvens;
  - a borda do mapa tem uma parede invisível, e nem voando se passa.
- **Clima:** tarde de sol, névoa leve e azulada ao longe e pólen no ar.
- **Vista do mestre:** as copas ficam um pouco transparentes, para você ver os personagens embaixo.
- **Regras:**
  - troncos, pedras grandes, troncos caídos, tocos e a placa bloqueiam a passagem;
  - poças são terreno difícil.

**Feito no Blender:** todas as árvores, plantas, pedras, blocos, troncos e a placa foram modelados por script no Blender (`fontes/blender/estrada_cenario.py`).

- **Pinheiros:** tronco com casca e andares de ramos em cartões dobrados em V, que pendem mais na base.
- **Árvores de folhas:** cachos de raminhos.
- **Pedras:** esferas deformadas por ruído e partidas em facetas.
- **Fundo panorâmico:** foi renderizado no Cycles (`fontes/blender/estrada_fundo.py`). A cena tem os mesmos pinheiros do kit, a planície, a serra e o céu físico. Depois a imagem é reprojetada para o cilindro do jogo.
- **No jogo:** o kit é um GLB leve (0,5 MB), e o jogo espalha cópias de cada peça nas posições geradas, cerca de 10 mil cópias. As cópias são separadas em blocos, para a câmera desenhar só o que está na frente dela.
- **Vento:** as plantas e as copas balançam com o vento.

**Gerar de novo** (depois de mudar a planta, as texturas ou os modelos):

```
python3 fontes/mapas/estrada_texturas.py    # texturas do chão e das folhas (cartões com transparência)
python3 fontes/mapas/estrada_gerar.py       # relevo, estradas, poças, mistura, sombras, posições, mapa pronto
python3 fontes/blender/estrada_cenario.py   # kit no Blender (GLB) e estrada_kit.blend
python3 fontes/blender/estrada_fundo.py     # fundo panorâmico no Cycles (uns 3 minutos)
```

Os arquivos ficam em `public/assets/maps/estrada/`. O motor de mapas (`public/js/cenario.js`) ficou genérico:

- cada mapa diz no `dados.json` quais texturas fazem cada papel do chão (e em que escala);
- se tem poças ou rio;
- se usa um kit instanciado ou um GLB inteiro;
- como é o fundo.

## Tela de carregamento

Sempre que um mapa é aberto ou trocado (no mestre e nos jogadores), aparece uma tela de carregamento no lugar da cena.

- **Visual:** céu estrelado com um astrolábio girando e o nome do mapa.
- **Barra de progresso de verdade:** a porcentagem é calculada a partir de todos os arquivos que o jogo baixa (texturas, modelos, NPCs). Os modelos grandes contam pelo tamanho, enquanto ainda estão baixando.
- **Etapa em andamento**, uma de cada vez:
  - buscando o mapa;
  - baixando o cenário;
  - chamando os moradores;
  - acendendo as luzes e preparando a cena;
  - pronto.
- **Detalhes:** quantos arquivos já chegaram, quantos megabytes e há quanto tempo está carregando.
- **Dicas:** dicas do jogo e das regras que trocam a cada 6 s.
- **Transição:** no fim, a tela se dissolve e a cena aparece saindo do escuro. Antes disso, os materiais da cena nova são pré-compilados, para o primeiro quadro não travar.
- **Recargas rápidas:** se o carregamento termina em menos de 0,3 s (o mestre mexeu numa parede, por exemplo), a tela nem aparece.
- **Erros:** se o mapa não carregar, a tela mostra o erro e um botão **Tentar de novo**.

Código: `public/js/carregando.js` e o bloco `.cg-*` em `public/css/estilo.css`.

## Mapas prontos: Observatório de Letarion

Na aba **Cena**, em **Mapas prontos**, o botão **Observatório de Letarion** carrega um observatório no alto de um pico sobre o mar, perto das Ilhas Moonshae. Ele vem sem monstros. Os jogadores chegam de barco: entram no píer, ao pé da montanha.

O mapa tem **48 × 48 quadrados (72 × 72 m)**. O platô fica a **30 m de altura** sobre o mar. Tudo foi feito do zero a partir das 7 referências que você mandou.

- **Subida:** uma escadaria de pedra dá a volta na montanha, do píer até o arco de entrada.
  - Tem meio-fio e postes de madeira com corda do lado do penhasco.
  - Há arbustos no pé do barranco.
- **Queda d'água e roda d'água:**
  - a água sai da fonte de três taças do pátio e corre por um canal de pedra;
  - ela cai de uma bica de pedra pela encosta, em camadas que deslizam em velocidades diferentes, com fios soltos dos lados;
  - lá embaixo enche uma bacia de pedra ao lado da escadaria, com espuma girando e névoa subindo;
  - a água passa por baixo de uma ponte de tábuas com corrimão;
  - depois segue por uma calha de madeira sobre cavaletes e cai **por cima** da roda d'água de baldes, que gira apoiada em dois pilares de pedra;
  - por fim desce até o mar.
- **Píer:** deque de tábuas sobre estacas, barco a remo que balança na água, barris, caixotes, sacos e um rolo de corda.
- **Prédios:**
  - paredes de pedra com soco, cornija e cunhais;
  - janelas de vitral em losangos, que de dia são vidro escuro e à noite acendem;
  - portas de madeira abertas, com ferragens;
  - andar de cima em enxaimel, com mísulas e floreiras nas janelas;
  - telhados de telha com cumeeira e chaminés que soltam fumaça;
  - torre com bandeira ao vento;
  - cúpula de cobre com pátina verde, nervuras e a fresta aberta. Por dentro, o forro é pintado como um mapa do céu.
- **Cômodos:**
  - **pátio:** fonte, estátua do sábio com astrolábio e cajado, duas árvores, canteiros de flores, arbustos, bancos, relógio de sol, barris e caixotes. O arco de entrada tem estandartes, e a recepção tem uma placa pendurada;
  - **recepção:** balcão curvo com o gato branco, livro de registro e sineta. Tem também:
    - estantes, poltronas e baú;
    - relógio de pêndulo (o pêndulo balança);
    - lustre de velas, quadro das fases da lua e pintura do observatório;
    - mapa das Ilhas Moonshae e estandartes;
  - **biblioteca:** 11 estantes **cheias de livros em 3D**, cada um com lombada própria. Há livros tombados, pilhas deitadas e enfeites nas prateleiras. Tem também:
    - o grande livro aberto no atril;
    - lareira com tapeçaria acima e poltronas;
    - globo que gira, mesa de leitura com tinteiro e velas;
    - cesto de pergaminhos, escada de mão e lustre;
  - **salão do telescópio (v35: bem maior, pensado para batalha):**
    - tem 24 unidades de diâmetro, cerca de 12 quadrados de parede a parede (antes eram 8). A cúpula avança sobre o penhasco ao norte e liga-se à recepção por uma passagem coberta;
    - plataforma elevada com escada, cantoneiras de latão e corrimão, para subir até o telescópio (terreno alto no combate);
    - telescópio com engrenagem e buscadora;
    - **cinco colunas de pedra** que sustentam o anel da cúpula e servem de cobertura;
    - anel de latão no piso com as doze casas do zodíaco;
    - planetas pendurados e esfera armilar, que giram;
    - mesas de mapas, de instrumentos e do globo, que gira;
    - estantes curvas com livros, tapete redondo de estrelas e baú.
  - **Coisas novas para interagir e procurar no salão:**
    - **mecanismo da cúpula:** roda de manivela, engrenagens que giram, corrente até o teto e uma alavanca de trava. Serve para abrir ou fechar a fresta;
    - **cristal focal:** flutua girando sobre um pedestal de pedra com garras de latão e brilha;
    - **lousa:** a órbita de um cometa, cálculos e uma constelação a giz, com uma escadinha encostada;
    - **escrivaninha do astrônomo:** diário de capa vermelha, carta pela metade, tinteiro com pena, lupa e velas, além de gavetas e nichos;
    - **cofre de ferro** com segredo de latão, ao lado da escrivaninha;
    - **armário de instrumentos:** 12 gavetas (algumas entreabertas), com sextante, ampulheta e luneta em cima;
    - **escaninhos de pergaminhos:** 36 nichos com rolos;
    - **bancada de polir lentes:** rebolo, morsa, lentes de vidro em suportes, caixa de lentes e um tubo de luneta desmontado;
    - **coruja do observatório:** num poleiro, com os olhos acesos à noite;
    - carta estelar num cavalete, duas lunetas nas janelas, caixotes de instrumentos, barril e pilhas de livros e pergaminhos no chão;
  - **laboratório:**
    - bancada e prateleiras com frascos de vidro (redondos, altos e em pera) cujo líquido brilha à noite;
    - alambique e caldeirão com caldo verde girando e vapor;
    - ervas secando penduradas, cristais, barril, sacos e caixotes;
  - **varanda:** luneta, mesinha com bule e xícaras, cadeira, banco e vasos de flores.
- **Vida:** gaivotas voam em volta do pico de dia (à noite somem).
  - Fumaça sobe das chaminés, e névoa sobe da cascata e do mar.
  - Os estandartes e a bandeira ondulam, e as folhas balançam.
- **Céu:** muda com o horário que o mestre escolhe.
  - **Manhã:** céu azul com nuvens.
  - **Tarde:** pôr do sol atrás das ilhas, com o reflexo dourado no mar.
  - **Noite:** céu muito estrelado, com a Via Láctea e a Lua a nordeste, perto de onde o telescópio aponta. As vilas das ilhas aparecem acesas ao longe, e a Lua deixa um caminho prateado no mar.
- **Em volta:** mar aberto até o horizonte, com as Ilhas Moonshae a oeste e a costa de Faerûn bem longe a leste.
- **Luz dinâmica:** o mapa já vem com **37 fontes de luz**, que o mestre pode apagar, acender ou mover:
  - lanternas na escadaria, fogueira no píer;
  - braseiros, postes e tochas no pátio;
  - candelabros, velas e orbes nos cômodos;
  - fogo na lareira, cristais, orbes, candelabros e velas no salão do telescópio, e fogo-fátuo no laboratório.

  À noite, sob o céu aberto, há um luar fraco.
- **Telhados:** somem na vista de cima do mestre e na visão tática do jogador (régua e áreas de magia), para dar para ver os personagens lá dentro.
- **Regras:**
  - paredes, mureta, corrimãos, móveis grandes e a bacia bloqueiam a passagem;
  - as portas ficam abertas;
  - as fontes de luz não bloqueiam a passagem (em nenhum mapa).

**NPCs (gente que vive no observatório):** o mapa abre com 4 NPCs (na v35 ficaram só estes; os modelos dos outros cinco continuam na pasta, caso queira de volta). Eles não são inimigos nem peças do mestre: andam pelas rotas deles e param um tempo fazendo alguma coisa, sempre em ciclo.

| NPC | Quem é | O que faz |
|---|---|---|
| Bartolomeu | bibliotecário | lê nas estantes e no grande livro do atril, procura livros |
| Pip | aprendiz gnomo | leva uma pilha de livros da biblioteca para o salão do telescópio e vai até o pátio |
| Corvin | recepcionista | atende atrás do balcão e vai até a porta olhar o pátio |
| Garrick | guarda | vigia o alto da escadaria, com lança |

- **Sincronização:** a posição de cada NPC sai do relógio do servidor. Por isso todas as telas veem todo mundo no mesmo lugar, sem mensagem nenhuma pela rede.
- **Colisão:** os jogadores esbarram nos NPCs em vez de atravessá-los.
- **Nomes:** na tela do mestre, cada NPC aparece com o nome e a função em cima da cabeça.
- **Modelos:** os 9 foram feitos do zero por script no Blender (`fontes/blender/npcs_letarion.py`), cada um com cerca de 2.500 triângulos.
  - Todos usam o mesmo esqueleto dos heróis e o estilo anime com contorno.
  - Cada um tem as próprias roupas, cabelo, barba, chapéu e objetos: livro, caderno, pilha de livros, concha, cajado e lança.
  - O cajado e a lança ficam em pé durante as animações.
- **Animações:** idle e andar, mais as poses paradas de cada um (ler, anotar, olhar, olhar o céu, conversar, mexer o caldeirão, trabalhar, carregar).
- **Rotas:** ficam em `fontes/mapas/letarion_npcs.py`. Esse script confere cada rota contra paredes, muretas e móveis e recusa gravar se algum NPC atravessar alguma coisa. Ele gera `public/assets/maps/letarion/npcs.json`.
- **Outros mapas:** qualquer mapa pronto pode ter NPCs. Basta pôr `"npcs": "npcs.json"` no `dados.json` dele.

Para gerar de novo: `python3 fontes/blender/npcs_letarion.py` (modelos) e `python3 fontes/mapas/letarion_npcs.py` (rotas).

**Feito no Blender:** na v35, o salão novo foi montado rodando o script no **Blender 5.3 do PC do Caio**. A troca de arquivos foi pela pasta `Documentos\VTT_Letarion`, onde ficam o `letarion.blend`, a planta e o script. Para rodar lá, defina `LETARION_PLANO` e `LETARION_SAIDA` (variáveis de ambiente). Toda a arquitetura, a escadaria, a cascata, a roda d'água, o píer, o barco, as árvores, mais de 2 mil livros e mais de 100 móveis e enfeites foram modelados por script no Blender (`fontes/blender/letarion_cenario.py`). O script lê a planta gerada em `fontes/mapas/letarion_plano.json`.

- O GLB tem 7,0 MB e cerca de 93 mil triângulos, em poucos objetos:
  - o estático;
  - os telhados;
  - as peças que giram;
  - o barco e os pêndulos;
  - a água que corre.

  Cada material é desenhado de uma vez só.
- As texturas foram pintadas por código em `fontes/mapas/letarion_texturas.py`. São cerca de 50, quase todas de 1024 px, e emendam sem costura.
  - As das paredes e do chão (pedra, reboco, madeiras, tábuas, lajes, telha, cobre) têm relevo (normal map) e sombra das juntas.
  - Há ainda: latão, ferro, couro, tecidos, estandarte e tapeçaria, o atlas de 48 lombadas de livros, globo, mapa, pergaminho, quadros, cartas estelares, tapetes, vitral de dia e de noite, casca de árvore, folhagens e água.
- Os três céus foram pintados por código em `fontes/mapas/letarion_ceu.py`: panoramas de 4096 × 2048 numa esfera em volta do mapa.

**Gerar de novo** (depois de mudar a planta, as texturas ou os modelos):

```
python3 fontes/mapas/letarion_texturas.py   # texturas
python3 fontes/mapas/letarion_gerar.py      # relevo, escadaria, colisão, luzes, mistura, planta e mapa pronto
python3 fontes/blender/letarion_cenario.py  # modelos no Blender (GLB), vida.json e letarion.blend
python3 fontes/mapas/letarion_ceu.py        # céus de manhã, tarde e noite
```

Para abrir no seu Blender, abra o `fontes/blender/letarion_cenario.py` no editor de texto do Blender e rode. Ele monta tudo na coleção `COL_Letarion` e exporta o GLB de novo.

O motor de mapas (`public/js/cenario.js`) ganhou recursos que outros mapas prontos também podem usar. Cada um é ligado por uma propriedade no material ou no objeto do GLB:

- céu em esfera que troca com o horário, com mar aberto até o horizonte;
- `TELHADO_*`: some na vista de cima;
- `gira_eixo`: peça que gira;
- `balanca`: barco que balança;
- `pendulo`: pêndulo;
- `cascata`: água que corre;
- `brilho`, com `tex_noite`: janelas de luz própria, que trocam de textura à noite;
- `recorte`, com `vento`: folhagem recortada que balança;
- `onda`: tecido que ondula;
- `spec`: brilho de metal;
- `vida.json`: gaivotas, fumaça e névoa.

## Mapas prontos: Poço da Lua

Na aba **Cena**, em **Mapas prontos**, o botão **Poço da Lua** carrega um santuário escondido numa floresta densa e um pouco corrompida. O mapa tem 40 × 40 quadrados, com o poço no centro. Ele vem sem monstros e **abre à noite**: o horário da mesa muda para noite ao carregar. O mestre pode trocar o horário depois.

- **Chegada:** os jogadores começam na trilha do sul, que leva até o arco de entrada do santuário. Há mais duas trilhas, uma a leste e uma mais estreita a noroeste.
- **O poço:** uma borda de pedra sobre um tablado de dois degraus, com água azul brilhante girando em espiral. Um raio de luar sobe do poço até o céu. Faíscas mágicas sobem girando, e 14 símbolos arcanos flutuam em volta. No chão da praça há um grande círculo de runas que gira devagar, e outro anel gira ao contrário no tablado.
- **O santuário:**
  - uma praça de lajes;
  - oito menires com espirais entalhadas que brilham;
  - cordas sagradas com papéis entre os menires;
  - quatro arcos de madeira laqueada, um em cada ponto cardeal, com a lua crescente na placa e dois lampiões pendurados;
  - quatro altares de oração com almofadas, velas, oferendas e um cristal flutuando em cima;
  - lanternas de pedra;
  - colunas antigas quebradas na beirada.
- **A Árvore-Mãe:** a nordeste do poço, bem maior que as outras. Tem raízes enormes, copa roxa, cipós pendurados com frutos de luz e esporos roxos caindo. A corrupção já chegou nela. As raízes são **terreno difícil**.
- **A floresta:** perto do santuário as copas são azul-prateadas, abençoadas pelo luar. Mais longe, ficam escuras, roxas e secas, e aparecem espinheiros (terreno difícil). Há também samambaias, cogumelos que brilham (azuis e roxos), pedras com musgo e troncos caídos. Vaga-lumes acendem à noite, e uma névoa baixa passa entre as árvores.
- **Luzes (26, todas controláveis pelo mestre):**
  - o brilho do Poço da Lua;
  - 8 lampiões de papel;
  - 6 lanternas de pedra;
  - 6 brilhos arcanos (nos altares e nas raízes da Árvore-Mãe);
  - 5 fogos-fátuos na mata.
- **Fontes de luz novas na paleta do mestre:** *Poço da Lua*, *Lampião de papel*, *Lanterna de pedra* e *Brilho arcano*. Servem em qualquer mapa.
- **Visão de cima (mestre):** as copas e o raio de luar somem, e o chão, os troncos e o santuário aparecem.
- **Peso:** cerca de 70 mil triângulos, um GLB de 4,9 MB, 25 texturas e partículas com uma chamada de desenho por sistema.

**Feito no Blender do Caio:** o modelo foi gerado pelo script `fontes/blender/pocodalua_cenario.py`, rodando no Blender 5.3 do PC do Caio. A pasta de troca foi `Documentos\VTT_PocoDaLua`, onde também ficam o `poco.blend`, a planta e o script. O script lê a planta `fontes/mapas/pocodalua_plano.json`. O mesmo script também roda aqui, com o bpy do contêiner.

Para gerar de novo:

```
python3 fontes/mapas/pocodalua_texturas.py   # texturas e céus (noite, tarde, dia)
python3 fontes/mapas/pocodalua_gerar.py      # relevo, trilhas, árvores, colisão, luzes, partículas, planta e mapa pronto
python3 fontes/blender/pocodalua_cenario.py  # modelo (ou rode no Blender com POCO_PLANO e POCO_SAIDA)
```

## Retratos da ordem de iniciativa

- **Arte desenhada:** a Kaira, nas três versões do modelo, o Ghult'ok, o Guy, o Kobold, o Dragão do Véu Corrompido e os quatro tipos de esqueleto usam a arte desenhada no lugar da foto do modelo 3D.
- **Arquivos:** os originais estão em `fontes/recebidos/retratos/`. Os recortes do rosto, em 256 px, estão em `public/assets/retratos/`.
- **Moldura:** o retrato é quadrado, com uma moldura dourada fina e dois losangos dourados nos cantos, uma versão simples da moldura da arte. Os cartões da ordem ficaram menores.
- **Novos retratos:** acrescente uma linha em `ART`, em `public/js/combate-ui.js`.

## Áreas de magia (medidor tático)

As formas seguem o Livro do Jogador 2024:

| Forma | O que é | Como se posiciona |
|---|---|---|
| **Esfera** | raio a partir de um ponto | arrastar o centro (encaixa nas interseções da grade), dentro do alcance |
| **Cilindro** | círculo de raio dado (a altura não aparece no mapa) | igual à esfera |
| **Cubo** | lado; a origem fica numa face | pessoal: sai de você e se aponta com o dedo; com alcance: arrastar (ocupa quadrados inteiros) |
| **Cone** | sai de você; a largura em cada ponto é igual à distância até a origem | apontar com o dedo |
| **Linha** | comprimento × largura (normalmente 1,5 m) | apontar com o dedo |
| **Emanação** (nova em 2024) | em volta de quem conjura e vai junto; quem a cria fica de fora | fica em você |

**Para o jogador:**
- **Em combate:** ao escolher **Magia** (a ação, ou a magia de ação bônus), aparece "Área da magia". Dá para escolher:
  - **Alvo único**, que mantém a escolha de alvo de antes;
  - uma das **magias prontas**: Bola de Fogo, Mãos Flamejantes, Relâmpago, Cone de Frio, Onda Trovejante, Guardiões Espirituais, Despedaçar, Coluna de Chamas, Nuvem de Adagas, Teia, Névoa Obscurecente e Sopro Ácido do dragão negro;
  - **Escolher forma e tamanho**: forma, tamanho, alcance (0 = sai de você) e, na linha, a largura.
- **Fora de combate:** o botão **◎ ÁREA DE MAGIA**, no canto da tela, abre a mesma escolha.
- **Visão tática:** depois da escolha, a câmera sobe num arco até ficar de cima, com a frente do personagem para cima na tela. A neblina some para ler o mapa.
  - Arrastar o dedo posiciona ou aponta a área.
  - Um círculo tracejado mostra o alcance, e a área não passa dele.
  - Quem está dentro ganha um anel vermelho (inimigo) ou verde (aliado), com a lista no canto.
  - **＋ / －** ou pinça com dois dedos aproximam e afastam; no PC, também a roda do mouse.
  - **CONFIRMAR** (Enter) envia a área e volta à visão de antes; **CANCELAR** (Esc) desiste.
  - Em combate, confirmar também gasta a ação.
- **Monstros:** o mestre, na visão do monstro, usa a mesma ferramenta. O Sopro Ácido do dragão está entre as magias prontas.

**Para o mestre:**
- **Aviso e câmera:** a área aparece no mapa com um brilho e um aviso de quem lançou. Se estiver fora da tela, a câmera desliza até ela.
- **Cartão:** no canto superior direito aparece um cartão com a magia, a forma e o tamanho, quem está dentro (vermelho = inimigos, verde = aliados) e uma barra do tempo restante.
- **Tempo:** a área some sozinha **15 segundos** depois da confirmação. Para mudar o tempo, inicie o servidor com `AOE_MS=30000`, por exemplo.
- **📌 FIXAR:** mantém a área até ser apagada, bom para Teia ou Névoa. Tocar de novo solta a área, e o tempo recomeça.
- **✕:** apaga a área na hora.
- **Jogadores:** também veem a área no chão, com uma borda de luz.

**Quem está dentro:** a criatura conta como atingida se a área cobre parte do espaço dela. O jogo testa pontos dentro de cada quadrado que ela ocupa, então o dragão 3 × 3 é pego pela ponta.

**Paredes e objetos cortam a área (linha de efeito):** o jogo traça raios a partir da origem da área. Para as áreas postas, a origem é o ponto escolhido; para o cone, a linha, o cubo pessoal e a emanação, é o centro de quem conjura.
- **Onde o raio para:** numa parede, numa porta fechada ou num objeto alto e sólido. A área continua pelos lados livres.
- **Objetos que bloqueiam:** barris, caixotes, caixas, estantes, tonéis, pilares, entulho e, nos cenários, árvores e pedras.
- **Objetos que não bloqueiam:** mesas, baús, camas e cadeiras são baixos, então a área passa por cima.
- **Nos cenários prontos:** só bloqueiam as paredes mais altas que uma pessoa.
- **Como aparece:** a parte bloqueada fica num cinza bem apagado, para mostrar o que a parede impediu. Quem está atrás da cobertura não entra na lista de atingidos.

**Feitiços da Kaira:** ao escolher Magia, quem joga de Kaira vê primeiro as magias de feiticeira, do truque ao 3º círculo, separadas por círculo.
- **Fonte:** dados do 5eTools, Livro do Jogador 2024 (`spells-xphb.json`, baixado do espelho oficial do 5eTools no GitHub).
- **Nomes:** os nomes em português foram traduzidos aqui. O nome original aparece ao parar o mouse em cima.
- **Magias com área** abrem a ferramenta tática:
  - truques: Respingo Ácido, Trovão;
  - 1º círculo: Mãos Flamejantes, Spray de Cores, Onda Trovejante, Sono, Graxa, Névoa Obscurecente;
  - 2º círculo: Despedaçar, Nuvem de Adagas, Teia, Escuridão, Lufada de Vento, Sopro do Dragão;
  - 3º círculo: Bola de Fogo, Relâmpago, Medo, Padrão Hipnótico, Lentidão, Nuvem Fétida, Tempestade de Granizo.
- **Magias de alvo** levam à escolha do alvo, como antes: Raio de Fogo, Explosão Feiticeira, Raio de Gelo, Lasca Mental, Orbe Cromático, Mísseis Mágicos, Faca de Gelo, Raio Ardente, Espinho Mental, Imobilizar Pessoa e Toque Vampírico.
- **Ação bônus:** o menu de ação bônus mostra só o Sopro do Dragão.
- **Registro:** o nome da magia aparece no registro do combate, por exemplo "Lyra ▸ Magia: Bola de Fogo".
- **Outros personagens:** basta acrescentar o grimório em `GRIMORIOS`, em `public/js/area.js`.

Código: `public/js/area.js` (formas, desenho, quem é atingido e a ferramenta tática), mensagens `aoe`, `aoe_del` e `aoe_fixar` em `server.js`.

## Terreno e biomas

Na seção **Terreno** da aba **Construir**:

- **Bioma:** cada botão monta uma paisagem pronta no mapa inteiro e muda o clima que os jogadores veem (neblina, luz, cor do céu). Cada clique gera um desenho diferente, no tamanho do mapa atual. Os mapas têm uma forma, com caminhos, água e um lugar aberto para a luta:
  - **Estrada na mata:** uma estrada de lajes de pedra cruza a mata de ponta a ponta. Às vezes uma segunda estrada cruza com ela, formando uma encruzilhada.
    - Beiras de terra com blocos de pedra soltos, clareira em volta do cruzamento, clareirinhas na mata e poças.
    - Usa o kit feito no Blender, o mesmo da Encruzilhada da Floresta: pinheiros (alguns quase pretos), árvores de outono, arbustos, samambaias, flores, capim e pedras.
    - Objetos de cena, todos modelados no Blender do mestre: a placa na encruzilhada, uma carroça quebrada na beira da estrada com caixotes caídos, o marco de pedra, um trecho de cerca e uma fogueira apagada na maior clareira.
    - A mata continua em volta do mapa e, ao longe, aparece o fundo panorâmico da planície.
  - **Floresta:** trilha de terra e um riacho cortando a mata, com uma clareira no meio. As bordas são mais fechadas.
  - **Pântano:** canais de água parada, margens de lama, ilhas de brejo e mata alagada.
  - **Deserto:** dunas, mesas de rocha, um leito seco de rio e um oásis com água e mato em volta.
  - **Neve:** campo nevado com lago congelado, bosques de pinheiro, rochas e uma trilha pisada.
  - **Caverna:** paredões irregulares na borda, chão de terra e rocha, um rio subterrâneo e um bolsão de lava.
  - **Masmorra:** piso de pedra, para você desenhar as paredes.
- **Chão com texturas:** cada tipo de chão tem uma textura de verdade (grama, chão da mata, terra, lama, brejo, areia, rocha, neve e lajes). A borda entre dois chãos é misturada e tremida, para não parecer quadriculada. As copas das árvores deixam sombra no chão, na direção do sol.
- **Fundo de cada bioma:** o mapa não fica mais flutuando no escuro. O chão do bioma continua até o horizonte e, ao longe, aparece um fundo panorâmico renderizado no Blender (Cycles, `fontes/blender/fundos_biomas.py`):
  - **Floresta:** colinas verdes, mata de pinheiros e árvores redondas, e uma serra azulada.
  - **Pântano:** charco com espelhos d'água, árvores mortas e névoa esverdeada.
  - **Deserto:** dunas, mesas de rocha avermelhada e uma serra árida.
  - **Neve:** campo nevado, pinheiros e montanhas brancas.
  - **Caverna:** paredões e teto de rocha, estalagmites e cristais azuis que brilham.
  - **Masmorra:** salão de pedra com colunas e tochas.
  - **Estrada na mata e Covil:** usam os fundos dos mapas prontos.
  - A névoa do fundo tem a cor da névoa do bioma, para emendar com o chão. Para gerar de novo: `python3 fontes/blender/fundos_biomas.py` (uns 3 minutos por bioma).
- **Só o clima:** troca neblina e luz sem repintar o chão.
- **Pincel:** escolha um chão e arraste no mapa. Os chãos são: grama, mata, terra, lama, brejo, água, areia, rocha, neve, lava, piso de pedra e **estrada de pedra**. Tamanhos 1, 2, 3 e 5 quadrados.
- **Retângulo:** arraste para preencher uma área de uma vez.

Um rio é só pintar água arrastando o mouse: as margens se misturam sozinhas e a água é animada. Árvores, juncos, pedras e arbustos aparecem conforme o chão pintado e somem se você pintar outra coisa por cima. Árvores, pedras, cactos, a carroça, a fogueira e o marco bloqueiam a passagem. Água, lama e brejo deixam o jogador mais lento.

**Objetos da estrada feitos no Blender do mestre:** carroça, cerca, fogueira, marco e caixotes.

- O script é o `fontes/blender/estrada_props.py`.
- Ele rodou no Blender aberto no PC do mestre, pela ponte do Blender. Os objetos ficaram lá, na coleção `COL_Estrada_Props`.
- O GLB exportado de lá foi trazido para `public/assets/maps/estrada/props.glb`.
- O mesmo script também roda aqui: `python3 fontes/blender/estrada_props.py`.

As texturas do chão ficam em `public/assets/terreno/tex/`. Para gerar de novo: `python3 fontes/mapas/terreno_texturas.py`.

## Combate (D&D 2024)

### Mestre: aba Combate

1. **Montar:** clique em **Selecionar no mapa** e clique nos jogadores e monstros que entram na luta, ou use **+ Todos os jogadores** e **+ Todos os monstros**. Quem está no combate ganha um anel no mapa.
2. **Iniciativa:** digite o valor de cada um. **Rolar d20 para monstros sem valor** preenche os monstros que faltam. Empates se resolvem com ▲ e ▼.
3. **Deslocamento:** cada participante começa com 9 m. Mude o número para quem tem bônus ou penalidade de velocidade.
4. **Oculto:** esconde uma criatura da ordem que os jogadores veem (ela continua agindo na vez dela).
5. **Iniciar combate:** a ordem é organizada pela iniciativa e começa a rodada 1.

Durante o combate:

- **Próximo turno** (ou a tecla **N**) e **Anterior**.
- O quadro do turno atual mostra quanto já foi andado. **+1,5 m / −1,5 m** dão ou tiram deslocamento só neste turno, e **Devolver mov.** zera o que foi gasto.
- Clique em **Ação**, **Bônus** ou **Reação** quando estiverem "usadas" para devolvê-las (caso de toque errado do jogador).
- O anel azul no mapa mostra o alcance de quem está agindo. Para monstros, o anel fica onde o monstro começou o turno, e você o move arrastando.
- Dá para incluir alguém no meio da luta: ligue a seleção, clique nele, ajuste a iniciativa e use **Reordenar pela iniciativa**.
- O **Registro** lista o que cada jogador declarou.

Os valores de iniciativa só aparecem para o mestre.

### Jogador: celular

- Quando o combate começa, a câmera passa para **terceira pessoa**, atrás do personagem. O botão no canto superior direito alterna entre 1ª e 3ª pessoa.
- A **ordem dos turnos** fica no canto superior esquerdo, com retratos e sem números. O botão **ORDEM** esconde e mostra a lista.
- Na sua vez aparece o aviso **SEU TURNO!**, com som e vibração, e o menu de comandos:
  - **Ação:** Atacar, Magia, Disparada, Desengajar, Esquivar, Ajudar, Esconder, Influenciar, Preparar, Procurar, Estudar, Utilizar.
  - **Ação bônus:** ataque com arma Leve, magia, poção, Disparada, Desengajar ou Esconder por habilidade de classe, outras habilidades.
  - **Reação:** uma por rodada, também fora do seu turno.
  - **Fim do turno:** toque duas vezes para passar a vez.
- Ações que pedem alvo mostram os retratos dos participantes para escolher.
- O círculo azul no chão mostra até onde você ainda pode ir, e o medidor embaixo mostra os metros que restam. **Disparada** soma mais um deslocamento.
- **Terreno difícil** (água, lama, brejo e mata) gasta o dobro.
- Fora da sua vez, seu personagem não anda e as portas não abrem.

O app só registra e mostra o que cada um declarou. Dados, acertos e dano continuam na mesa.

### Alcance do ataque básico

- **Atacar** (ação), **Ataque leve** (ação bônus) e **Oportunidade** (reação) só alcançam criaturas a até **1,5 m**, ou seja, um quadrado de distância.
- A distância é contada como no tabuleiro: de borda a borda, com a diagonal valendo um quadrado. Um personagem colado no dragão está a 1,5 m dele, mesmo que o centro do dragão esteja longe.
- Na lista de alvos, cada um mostra a distância. Quem está longe aparece apagado, com **FORA DE ALCANCE · 4,5 m**, e não pode ser escolhido.
- O servidor confere a distância de novo e recusa o ataque se ninguém estiver ao alcance.
- **Magia** e as demais ações não têm esse limite.

### Ataque de oportunidade

- Quando quem está agindo **sai do alcance** de uma criatura inimiga, essa criatura ganha a chance de reagir. Vale tanto para quem já começou o turno colado quanto para quem chegou perto e depois se afastou.
- Aparece o aviso **ATAQUE DE OPORTUNIDADE!**, com o retrato de quem saiu, e dois botões:
  - **ATACAR** gasta a reação da rodada.
  - **DEIXAR PASSAR** fecha o aviso.
- O aviso some sozinho em 15 segundos.
- Quem recebe o aviso:
  - se a reação é de um jogador, ele recebe no celular;
  - se é de um monstro, o mestre recebe na tela dele. Se o mestre estiver na visão desse monstro, recebe na visão.
- Não há oportunidade quando:
  - quem saiu usou **Desengajar** neste turno;
  - a reação de quem ficaria com a chance já foi gasta na rodada;
  - os dois são do mesmo lado (jogador com jogador, monstro com monstro).
- O mestre arrastar uma criatura que não é a da vez não provoca oportunidade.

### Mestre: visão do monstro

- Clique num monstro no mapa. Aparecem o botão **👁 VER VISÃO**, em cima do monstro, e **Ver visão do token**, no painel. A tecla de atalho é **V**.
- Uma íris fecha a tela a partir do monstro e você entra na visão dele, em terceira pessoa. O botão no canto alterna para primeira pessoa.
- **W A S D** e o mouse andam e olham, como para os jogadores.
- No turno do monstro aparece o mesmo menu de comandos dos jogadores: ação, ação bônus, reação e fim do turno. O deslocamento é contado igual ao dos jogadores. O dragão tem 12 m.
- **◀ VOLTAR AO MESTRE**, no topo, ou a tecla **Esc**, faz a transição de volta para o mapa do mestre.
- A tela do mestre continua conectada por baixo e para de desenhar enquanto a visão está aberta, para sobrar placa de vídeo.

### Voo

- **Quem voa:** criaturas com deslocamento de voo.
  - O **dragão negro adulto** já vem com **24 m**, o voo dele em D&D.
  - Jogadores só voam quando o mestre libera.
- **Liberar para um jogador:** na lista de jogadores da aba Cena, preencha o campo **✈ \_\_ m**. Com 0, ele não voa. No combate, cada participante também tem o campo **✈** ao lado do deslocamento.
- **Controles:**
  - **Celular:** quando o jogador tem voo, aparecem no lado direito os botões **▲** (subir) e **▼** (descer), para segurar, com a altura atual entre eles.
  - **Teclado** (inclusive o mestre na visão do monstro): **Espaço** sobe e **Shift** ou **C** desce. W A S D anda no ar.
- **Custo no combate:**
  - no ar, cada metro custa um metro, seja para o lado, para subir ou para descer;
  - terreno difícil não conta no ar;
  - o limite no ar é o deslocamento de voo, e no chão é o deslocamento normal;
  - o que já foi gasto vale para os dois, como na regra de trocar de deslocamento: quem anda 3 m no chão e levanta voo com 9 m ainda tem 6 m;
  - o medidor de movimento mostra **VOANDO**.
- **Altura máxima:** 30 m.
- **Paredes:** acima de 3 m de altura, as paredes e os objetos do chão não seguram mais. Num mapa de masmorra isso deixa voar por cima das paredes, porque o mapa ainda não tem teto.
- **Alcance:** a altura conta. Um dragão a 6 m do chão está fora do alcance de 1,5 m de quem está embaixo dele. O ataque de oportunidade também vale no ar.
- **Quem está no ar aparece com:**
  - uma sombra no chão;
  - um fio até o corpo;
  - a altura em metros, por exemplo **▲ 4,5 m**. Na tela do mestre aparece só a altura.
- Se o mestre tirar o voo de quem está no ar, ele volta ao chão.
- **Animações:** o dragão tem `fly_idle` (pairando, batendo as asas) e `fly` (voando para a frente, com as patas recolhidas). Personagens sem asas pairam parados, com uma leve flutuação.

### Criaturas grandes

- O **Dragão negro adulto** é Enorme: ocupa **3 × 3 quadrados** (4,5 × 4,5 m).
- O modelo dele tem 4,55 m de largura, 6,1 m de altura até a ponta das asas e 8,4 m de comprimento, com a cauda.
- Ao colocar ou soltar o dragão no mapa do mestre, ele se encaixa no meio de um quadrado, ocupando 3 × 3 quadrados inteiros. O anel vermelho em volta dele também é quadrado.
- O tamanho de cada monstro fica no campo `tamanho` do `public/assets/manifest.json`, o deslocamento em `deslocamento` e o voo em `voo`. O servidor lê os três ao iniciar. Do lado do jogo, o tamanho e o voo também ficam em `MONSTERS` (`size` e `fly`), em `public/js/common.js`.

## Galeria de assets

Abra `http://localhost:3000/galeria` no PC. A galeria mostra cada modelo com o mesmo material, contorno e luz do jogo:

- **Turnaround:** frente, 3/4, lateral, 3/4 costas e costas, lado a lado, como nas folhas conceituais.
- **Animação:** escolha qualquer clipe do modelo e pause num quadro.
- **Luz:** dia, masmorra ou estúdio.
- **Malha:** mostra a malha aramada.
- **Régua:** altura em metros e grade de quadrados de 1,5 m.

Também mostra triângulos, vértices, materiais, ossos e altura real de cada modelo.

## Personagens novos

**Kaira** (elfa etérea) é a primeira personagem no padrão novo e já aparece na escolha de personagem. A versão jogável vem do modelo 3D recebido (`fontes/recebidos/kaira_modelo_recebido.glb`, original preservado), preparado em duas etapas por script (Blender 5.3 como módulo Python):

1. `fontes/blender/kaira_glb_1_reduzir.py`: reduz a malha de 3,2 milhões para 60 mil triângulos e salva `kaira_glb_reduzido.blend`. Leva cerca de 1 minuto.
2. `fontes/blender/kaira_glb_2_rig.py`: põe a personagem em 1,80 m com os pés no chão e cria o esqueleto. Os pesos saem da cor da textura, que separa pele, cabelo e tecido. Depois aplica as 6 animações e exporta `public/assets/characters/kaira/char_kaira_modelo.glb`. Leva cerca de 15 segundos.

- **Esqueleto:** 81 ossos com nomes no padrão Mixamo. Tem correntes para cabelo, saia e mangas, mais `socket_hand_r`, `socket_hand_l`, `socket_back` e `socket_head`.
- **Animações:** `idle`, `walk`, `run`, `cast`, `hit` e `death`. São as mesmas funções da versão por script, com passo mais curto e saia e cabelo mais contidos.
- **Material:** rampa suave, sem contorno. O contorno marcava o tecido fino com manchas pretas.
- **Arquivo:** 4,6 MB, com texturas de cor e de normal em 2048 px.
- **Limite conhecido:** o modelo recebido é uma peça só, com tecido em várias camadas soltas. Por isso, na corrida e na conjuração a barra da saia e a manga ainda abrem algumas frestas.

A Kaira anterior, modelada inteira por script (`fontes/blender/kaira.py`), continua na galeria como "Kaira (feita por script)", em `char_kaira_script.glb`.

**Ghult'ok (orc bárbaro):** vem do modelo recebido do Meshy (`fontes/recebidos/ghultok_recebido.glb`, original preservado), preparado em duas etapas:

1. `fontes/blender/ghultok_1_reduzir.py`: reduz de 5,3 milhões para 260 mil triângulos (`TRIS=260000`). Com 60 mil, as mechas de pelo viravam serrilhado; com 260 mil o pelo e o rosto ficam fiéis ao modelo. Reduzir tudo de uma vez estoura a memória, então a malha é cortada em 6 fatias horizontais e cada uma é reduzida separada. Os vértices das emendas ficam fora da redução e se fundem de novo na junção, sem rachaduras.
2. `fontes/blender/ghultok_2_rig.py`: cria o esqueleto, distribui os pesos, gera as animações e exporta `public/assets/characters/ghultok/char_ghultok.glb` (17 MB). O sombreamento é suave (sem facetas).

- **Altura:** 2,1 m (tamanho Médio, ocupa 1 quadrado). Os olhos ficam mais altos, a 2,05.
- **Esqueleto:** os mesmos nomes de ossos da Kaira e do Guy, mais:
  - tanga da frente, pano de trás e franjas de pelo dos dois lados, com 3 ossos cada;
  - cabelo comprido nas costas, com 3 ossos;
  - o coque no alto da cabeça.
- **Peças grudadas:** no modelo recebido, o cabelo, a tanga, as franjas e as mãos vêm grudados no corpo, com arestas em comum. O script separa cada parte pela posição e pela cor; o vermelho da tanga é reconhecido pela cor. Depois corta as arestas entre partes que se mexem diferente (606 arestas) e refaz os pesos. Assim o pano não estica junto com a perna.
- **Joelho:** a articulação ficou acima do pelo da bota, para o pelo acompanhar a canela inteiro.
- **Braços colados no manto:** no modelo, os braços nascem colados no manto de pelo e na lateral do corpo, e as franjas das braçadeiras se misturam com as do quadril. Braço levantado acima do peito rasga a malha (vira uma "lâmina" esticada). Por isso as animações tiram a força do quadril, do tronco e da cabeça, e os braços se mexem pouco (no máximo uns 25 a 40 graus).
- **Cabelo comprido:** cai com a gravidade. Quando a cabeça vai para trás (no rugido), os ossos do cabelo compensam; sem isso, a ponta varria o quadril e esticava a malha.
- **Animações:** gravadas quadro a quadro, a 30 por segundo:
  - `walk`: passada pesada e calma de 1 s: contato, descida, passagem e subida duas vezes por ciclo; o quadril vai para o lado da perna de apoio; braços balançam pouco; a tanga, as franjas e o cabelo seguem com atraso;
  - `run`: corrida pesada, com o tronco inclinado e os punhos baixos;
  - `idle`: respiração funda e troca de peso;
  - `attack`: investida de ombro com cabeçada: recua o peso, gira o tronco e explode para a frente com o corpo todo;
  - `cast`: a Fúria; ele se encolhe, estufa o peito, joga a cabeça para trás e ruge tremendo;
  - `hit` e `death`.

**Guy (halfling clérigo):** vem do modelo recebido do Meshy (`fontes/recebidos/guy_recebido.glb`, original preservado), preparado em duas etapas:

1. `fontes/blender/guy_1_reduzir.py`: reduz de 1,66 milhão para 60 mil triângulos.
2. `fontes/blender/guy_2_rig.py`: cria o esqueleto, distribui os pesos, gera as animações e exporta `public/assets/characters/guy/char_guy.glb` (4,5 MB).

- **Altura:** 1 m (halfling, tamanho Pequeno, ocupa 1 quadrado). Para mudar, rode com `ALTURA=0.95 python3 guy_2_rig.py`, por exemplo.
- **Esqueleto:** os mesmos nomes de ossos da Kaira, mais quatro painéis do manto (três ossos cada), dois para o capuz caído nas costas e dois para o topete.
- **Pesos:** cada parte do corpo é separada por posição e pela cor da textura. Quatro detalhes importam:
  - **Cor da pele:** foi medida na textura, por volta de (0,99 0,86 0,78), para separar a pele do manto branco e do dourado.
  - **Mãos soltas do manto:** no modelo recebido, as mãos estão grudadas no manto, com arestas em comum. O script solta as faces da mão (120 arestas cortadas); sem isso, o tecido esticava junto com o braço.
  - **Suavização por parte:** os pesos são suavizados só entre vértices da mesma parte.
  - **Pernas e manto:** as pernas mexem o manto pela frente, por trás e pelos lados.
- **Animações:** são amostradas quadro a quadro, a 30 por segundo, e cada parte vem um pouco atrás da anterior:
  - **ordem do atraso:** quadril → tronco → ombros → braço → cotovelo → mão; o manto e o capuz vêm atrás das pernas, e o topete por último;
  - `walk`: trote curto e rápido de halfling, com 16 quadros por ciclo:
    - o pé rola do calcanhar à ponta e o joelho cede no impacto;
    - o corpo quica duas vezes por ciclo;
    - o quadril gira e o tronco gira ao contrário;
    - a cabeça mantém o olhar à frente;
  - `run`: corrida de 12 quadros;
  - `idle`: 3,6 s; respira, muda o peso de perna e olha em volta;
  - `cast`: prece com as mãos no peito, depois ergue a mão;
  - `attack`: golpe de maça;
  - `hit` e `death`.
- **Câmera:** os olhos ficam mais baixos, a 1,15 em vez de 1,8. A câmera de 3ª pessoa fica mais perto e mais baixa, na mesma proporção.
- **Não foi feito no Unity:** este ambiente não tem Unity. Tudo foi feito por script, com Blender.

**Kobold (monstro):** vem do modelo recebido (`fontes/recebidos/kobold_recebido.glb`, original preservado), preparado em duas etapas:

1. `fontes/blender/kobold_1_reduzir.py`: reduz de 1,3 milhão para 80 mil triângulos.
2. `fontes/blender/kobold_2_rig.py`: costura as emendas soltas da malha, cria o esqueleto, distribui os pesos, gera as animações e exporta `public/assets/characters/kobold/char_kobold.glb` (6,2 MB).

- **Ficha no jogo:** aparece na lista de monstros (Inimigos). Tamanho Pequeno (1 quadrado), 1,2 m de altura, deslocamento 9 m. O retrato da ordem de iniciativa é `public/assets/retratos/kobold.webp`.
- **Esqueleto:** coluna, pescoço em duas partes, cabeça e mandíbula, cauda com 5 ossos, pernas digitígradas (coxa, canela, pé e dedos) e tanga na frente e atrás. Tem os mesmos sockets dos outros personagens.
- **Pesos:** as partes são separadas por posição e pela cor da textura (a tanga amarela, as adagas do cinto e o vermelho das escamas). As adagas do cinto seguem só o quadril.
- **Pés no chão:** em cada quadro, o script calcula a posição dos pés e ajusta a altura do corpo para o pé de apoio tocar o chão.
- **Animações:**
  - `idle`: 4 s; agachado, olha em volta aos trancos, como um réptil, rosna, mexe as garras e a cauda;
  - `walk` e `run`: passos curtos e rápidos, corpo inclinado para a frente, cauda balançando;
  - `attack`: bote com as garras e mordida;
  - `cast`: grito de guerra com a boca bem aberta;
  - `hit` e `death`.
- **Limites:** em poses extremas, aparecem pequenos esticões no cinto e na junção do quadril.

**Troll Corrompido (monstro do Poço da Lua):** vem do modelo recebido do Meshy (`fontes/recebidos/troll_recebido.glb`, SwampTrollMonster3D, original preservado), preparado em duas etapas:

1. `fontes/blender/troll_1_reduzir.py`: reduz de 4,4 milhões para 100 mil triângulos.
   - O modelo é grande demais para reduzir de uma vez neste ambiente (passa de 7 GB de memória). Por isso o script corta a malha em 8 fatias, na altura, e reduz cada fatia num processo separado.
   - A borda entre as fatias fica protegida, para elas encaixarem sem frestas.
   - No fim, junta tudo e faz uma última redução leve.
2. `fontes/blender/troll_2_rig.py`: cria o esqueleto, distribui os pesos, gera as animações e exporta `public/assets/characters/troll/char_troll.glb` (7,8 MB, 97 mil triângulos).

- **Ficha no jogo:** aparece na lista de monstros (Inimigos) como **Troll Corrompido**. Tamanho Grande (2 quadrados), 2,8 m até a corcunda, deslocamento 9 m. O retrato da ordem de iniciativa é `public/assets/retratos/troll.webp`, renderizado do próprio modelo.
- **Esqueleto:** coluna curvada (a corcunda), pescoço curto, cabeça e mandíbula, braços compridos com garras e pernas com coxa, canela, pé e dedos. Tem os mesmos nomes de ossos e sockets dos outros personagens.
- **Pelagem com ossos próprios**, somados por cima dos pesos do corpo. Perto da raiz, o pelo segue o corpo; nas pontas, segue o osso da pelagem.
  - Manto das costas: 3 ossos, da corcunda até a cintura.
  - Fios dos ombros: 2 ossos de cada lado, caindo por cima dos braços.
  - Fios do peito: 2 ossos, embaixo do queixo.
- **Animações:**
  - `idle`: 4 s, com duas respirações fundas.
    - O peito e a corcunda sobem, e os ombros abrem.
    - A pelagem levanta na inspiração e assenta com atraso na expiração.
    - A cabeça fareja e olha devagar para os lados, ele bufa pela boca e os dedos se mexem.
  - `walk`: 1,3 s por ciclo, numa passada pesada e larga.
    - O corpo balança de um lado para o outro, os braços vão soltos e a cabeça fica baixa.
    - A pelagem sacode a cada passo, atrasada em relação ao corpo.
  - Os pés ficam no chão em todos os quadros.
- **Ainda não tem** ataque, dano nem morte. Nesses momentos ele continua na animação atual.

**Kaira alada (Revelação Celestial):** vem do segundo modelo recebido do Meshy (`fontes/recebidos/kaira_asas_recebido.glb`, original preservado), preparado em duas etapas:

1. `fontes/blender/kaira_asas_1_reduzir.py`: reduz de 5,4 milhões para 60 mil triângulos.
2. `fontes/blender/kaira_asas_2_rig.py`: cria um esqueleto com ossos próprios para as asas (base, ponta e penas de baixo), a auréola, o cabelo e a saia. Depois aplica as animações e exporta `public/assets/characters/kaira/char_kaira_asas.glb` (4,6 MB).

- **Animações:**
  - `revelar`: encolhida, as asas brotam minúsculas e fechadas, crescem, se desdobram e dão uma batida forte, e a auréola aparece;
  - `fly_idle`: pairando, batendo as asas;
  - `fly`: voando para a frente;
  - `recolher`: as asas fecham e encolhem até sumir.
- **Não foi feito no Unity:** este ambiente não tem Unity. Tudo foi feito por script, com Blender para o modelo e as animações e three.js para os efeitos de luz.

### Como funciona no jogo

A Revelação Celestial só aparece para quem joga com a Kaira.

- **Fora de combate:** o botão **✦ REVELAÇÃO CELESTIAL** fica no canto da tela e dura 1 minuto. Tocar de novo desfaz as asas.
- **Em combate:** é uma **ação bônus**, no menu AÇÃO BÔNUS, e dura 10 rodadas. Se o combate acabar antes, o resto do minuto continua no relógio.
- **Voo:** enquanto a Revelação está ativa, ela voa com o próprio deslocamento (9 m), mesmo que o mestre não tenha dado voo.
- **Fim da Revelação:** quando acaba, se ela estiver no ar, desce ao chão.
- **Troca de modelo:** só acontece quando ela sai do chão (▲ ou Espaço). Até lá ela continua com o modelo normal.
- **Ao subir (cerca de 2,4 s):**
  - sobe uma coluna de luz dourada e um anel se abre no chão;
  - faíscas sobem em espiral;
  - ela salta girando duas voltas;
  - um clarão branco marca a troca de modelo e começa a animação `revelar`;
  - penas de luz caem em volta;
  - a auréola ganha um brilho que fica enquanto ela tem asas.
- **Ao pousar (cerca de 1,3 s):** toca `recolher`, faíscas descem, um clarão pequeno aparece e ela volta ao modelo normal.
- **Quem vê:** os outros jogadores e o mestre também veem a transição.
- **Código:** `public/js/revelacao.js`. Para usar com outra personagem, é só incluí-la em `REV_HEROES`, no servidor, e em `hasRevelation`, no cliente.

**Dragão do Véu Corrompido:** este modelo novo substitui o dragão negro antigo, que ficou guardado em `fontes/antigos/char_dragao_negro_modelo1.glb`. O original recebido também foi preservado, em `fontes/recebidos/dragao_veu_recebido.glb`.

O modelo foi preparado em duas etapas:
1. `fontes/blender/dragao_veu_1_reduzir.py`: reduz de 1,15 milhão para 40 mil triângulos.
2. `fontes/blender/dragao_veu_2_rig.py`: cria o esqueleto, distribui os pesos, gera as animações e exporta `public/assets/characters/dragao_negro/char_dragao_negro.glb`. O caminho do arquivo é o mesmo, então o jogo usa o modelo novo sem mudar nada.

- **Tamanho:** a escala segue a regra do antigo (3 × 3 quadrados e 3 de altura no mínimo): 11,6 m de comprimento, 7,6 m de envergadura e 4,55 m de altura.
- **Esqueleto:**
  - quadril → coluna → peito → dois ossos de pescoço → cabeça, com **mandíbula** separada;
  - cauda com 7 ossos;
  - patas com 3 ossos, com o cotovelo para trás e o joelho para a frente;
  - cada asa com braço, antebraço e três dedos (o maior em dois ossos).
- **Pesos:** separados por parte (corpo, asa, pata, mandíbula), com no máximo 4 ossos por vértice. A suavização só mistura vizinhos da mesma parte.
- **Animações:** gravadas quadro a quadro, a 30 por segundo, sem deslocamento embutido:
  - `idle`: 5 s; respira, olha em volta, ajeita a asa e entreabre a boca;
  - `walk`: andar de quadrúpede em sequência lateral, com 48 quadros. O corpo cai no apoio, a coluna faz um S, os ombros e o quadril rolam, a cabeça fica estável e a cauda ondula com atraso;
  - `run`: corrida em galope, com 24 quadros;
  - `attack`: mordida com antecipação, avanço em arco e a boca fechando;
  - `cast`: o sopro; ergue o peito puxando ar e abre as asas e a boca;
  - `roar`: rugido;
  - `hit` e `death`;
  - `fly_idle`: pairando, com duas batidas fortes por ciclo e o corpo inclinado de nariz para cima;
  - `fly`: voo para a frente, com uma batida larga e um trecho de planeio.
- **Batida das asas:** a descida é rápida, com a asa toda aberta. Na subida, mais lenta, o pulso dobra e os dedos recolhem. A ponta da asa vem atrasada.
- **Kaira e Guy:** também ganharam animações novas.
  - **Kaira:** andar novo (`walk_v2` em `kaira_glb_2_rig.py`). O pé rola do calcanhar à ponta, o passo cruza um pouco à frente e o quadril rola. Braços, cabelo, mangas e saia vêm com atraso.
  - **Kaira alada:** voo e pairar novos, com descida rápida e subida dobrando a asa.
  - **Guy:** o manto agora segue as pernas com atraso.
- **Skills e Blender:** a criação usou as skills `blender-skills` (blender-director, animation, rigging e as referências de creature-artist). O trabalho foi feito no Blender 5.3 sem tela, aqui no ambiente de trabalho. O Blender aberto no PC do Caio respondeu, mas não houve como trocar arquivos com ele sem uma pasta compartilhada.

**Dragão negro adulto:** vem do modelo recebido do Meshy (`fontes/recebidos/dragao_negro_recebido.glb`, original preservado), preparado em duas etapas:

1. `fontes/blender/dragao_1_reduzir.py`: reduz a malha de 2,4 milhões para 40 mil triângulos, em cerca de 1 minuto.
2. `fontes/blender/dragao_2_rig.py`: gira o corpo para andar para a frente, centra entre as quatro patas e escala para ocupar 3 × 3 quadrados. Depois cria o esqueleto e os pesos e aplica as animações. Leva cerca de 10 segundos.

- **Esqueleto:** 33 ossos, cobrindo coluna, pescoço, cabeça, cauda em 6 partes, 4 patas e 2 asas, cada asa com membrana em 3 pontas.
- **Animações:**
  - `idle`: respiração;
  - `walk`: passo diagonal;
  - `run`: corrida, com as asas meio abertas;
  - `attack`: mordida com garra;
  - `cast`: sopro, com as asas abertas;
  - `hit`: dano;
  - `death`: morte;
  - `fly_idle`: pairando, batendo as asas;
  - `fly`: voando para a frente.
- **Arquivo:** 3,6 MB.

## Organização dos assets

- `public/assets/characters`, `enemies`, `environment`, `buildings`, `props`, `animations`, `materials`, `textures`: assets no padrão novo.
- `public/assets/legacy/kaykit/`: os modelos KayKit em uso, até serem substituídos.
- `public/assets/manifest.json`: lista do que aparece na galeria.
- `fontes/recebidos/`: as folhas conceituais e referências recebidas, intactas.
- `fontes/kaykit/`: os pacotes KayKit originais completos.
- `fontes/blender/`: scripts e arquivos .blend que geram cada asset.
- `docs/inventario-assets.csv`: inventário de todos os modelos, arquivo por arquivo.

Padrão de exportação: metros, pivô no chão, frente para +Z no jogo, material com as propriedades extras `ramp`, `rim`, `spec`, `specSize`, `outline` e `noOutline`, que o jogo lê.

## Tela do jogador

- Lado esquerdo da tela: andar. Lado direito: olhar.
- Perto de uma porta aparece o botão de abrir e fechar.
- No computador: `W A S D`, arrastar o mouse e `E`.

## Importar mapas do Dungeon Alchemist

1. No Dungeon Alchemist, exporte o mapa como **Universal VTT** (arquivo `.dd2vtt`).
2. Na tela do mestre, clique em **Importar Universal VTT** e escolha o arquivo.
3. As paredes, portas e luzes do arquivo viram 3D. O botão **Chão** alterna entre as peças 3D e a imagem do mapa.

Para o resultado ficar melhor, exporte o mapa sem os móveis e coloque os móveis 3D pela lista de objetos.

## Luz e horário (iluminação dinâmica)

Em qualquer mapa (importado, pintado com bioma ou pronto), o mestre escolhe o horário na aba **Peças ▸ Luz e horário**. Só o mestre vê esse controle.

| Horário | Como fica |
|---|---|
| ☀ **Manhã** | cores vivas e saturadas, tudo iluminado |
| 🌇 **Tarde** | luz dourada de fim de dia: céu, neblina e sol alaranjados, e um filtro quente na imagem |
| 🌙 **Noite** | escuro de verdade: só aparece o que uma luz ilumina (luz plena ou penumbra) |

**Como a noite funciona:**
- **Luz e paredes:** cada fonte projeta luz só até as paredes e as portas fechadas. Uma luz dentro de uma sala ilumina só a sala, e a luz sai apenas pelas aberturas. Muretas e cercas baixas (até 1,6 m) não bloqueiam.
- **Luz plena e penumbra:** seguem o Livro do Jogador 2024. A penumbra é mais escura e tem menos cor.
- **Visão no escuro:** dentro do alcance, a penumbra aparece como luz plena e a escuridão como penumbra, só em tons de cinza. Paredes também cortam essa visão.
  - Personagens: Guy é halfling e não tem visão no escuro; Kaira é aasimar, 18 m; Ghult'ok é orc, 36 m. O alcance pode ser mudado na ficha.
  - Na visão de um monstro, o mestre enxerga como um monstro com visão no escuro: 18 m, ou 36 m nos grandes.
- **Tela do mestre:** o que está no escuro aparece só meio apagado, para o mestre enxergar o mapa. **Ver como os jogadores veem a noite** mostra a escuridão de verdade.
- **Por que vale para qualquer mapa:** a cena inteira é desenhada numa textura, e uma passada final lê, pixel por pixel, a posição no mundo e o mapa de luz calculado de cima. Isso vale para qualquer mapa, peça ou personagem.
  - A luz é medida um pouco para o lado de quem olha. Por isso a face da parede virada para a luz acende, e a de trás fica escura.

### Fontes de luz no mapa (mestre)

Na mesma aba, clique numa fonte e depois no mapa. Os anéis mostram até onde vai a luz plena (amarelo) e a penumbra (laranja). Selecionando uma fonte colocada:
- **Apagar a luz / Acender a luz** liga e desliga;
- Q/E giram (para encostar a tocha de parede na parede);
- **Remover** tira do mapa.

| Fonte | Luz plena + penumbra |
|---|---|
| 🔥 Tocha de parede, tocha em poste | 6 m + 6 m |
| 🏕 Fogueira | 9 m + 9 m |
| ♨ Braseiro | 4,5 m + 4,5 m |
| 🕯 Velas | 1,5 m + 1,5 m |
| 🕯 Candelabro | 3 m + 3 m |
| 🏮 Lanterna pendurada | 9 m + 9 m |
| 💎 Cristal arcano (azul) | 6 m + 6 m |
| ✨ Luz mágica | 6 m + 6 m |
| 👻 Fogo-fátuo (verde) | só 3 m de penumbra |
| ☀ Luz do Dia (magia) | 18 m + 18 m |

- **Animação:** todas são peças 3D animadas, com chamas que tremulam, brilho, a lanterna que balança, os fogos-fátuos que vagueiam e a esfera de luz que flutua. No escuro, a luz também tremula um pouco.
- **Mapas importados:** as luzes de um mapa do Universal VTT entram como fontes também.

### Luz que o personagem carrega (ficha ▸ ITENS)

- **Tocha:** 6 m + 6 m. Acender gasta uma tocha da mochila.
- **Lanterna coberta:** 9 m + 9 m. Acender gasta um frasco de óleo. **Baixar capuz** deixa só 1,5 m de penumbra.
- **Vela:** 1,5 m + 1,5 m.
- **Magia Luz (truque):** 6 m + 6 m.
- **Luz do Dia:** só o clérigo; 18 m + 18 m e gasta um espaço de 3º círculo.
- **No combate:** conjurar Luz ou Luz do Dia pelo menu acende a luz sozinho.
- **Todos veem:** a luz vai junto com o personagem e aparece na mão dele para todo mundo.
- **Mochila:** guarda a quantidade de tochas, velas e frascos de óleo, e se o personagem tem lanterna.
- **Visão no escuro:** o alcance fica na mesma aba.

Código: `public/js/luzes.js` (catálogo, peças animadas, mapa de luz e passada final), `Session.allLights` e `lightBlockers` em `common.js`, mensagens `hora` e `luz_pessoal` em `server.js`.

## Mesa: mapa do mundo, cena 3D e imagem (teatro da mente)

A aba **Mesa** do mestre escolhe o que aparece no celular dos jogadores:

| Modo | O que os jogadores veem |
|---|---|
| 🗺 **Mapa do mundo** | o mapa de Faerûn, para olhar à vontade (é o modo padrão quando o servidor abre) |
| ⚔ **Cena 3D** | o mapa de batalha 3D, como antes |
| 🖼 **Imagem** | uma imagem em tela cheia, com legenda, para o teatro da mente |

- **Cada jogador pode trocar a própria tela:**
  - **⚔ BATALHA**, na barra do mapa, volta para o mapa de batalha 3D;
  - **⚔ VOLTAR À BATALHA** sai da imagem;
  - **🗺 MAPA**, no canto esquerdo da cena, abre o mapa do mundo;
  - no PC, a tecla M alterna entre os dois.

  Quando o mestre muda o modo, todos voltam a acompanhar a mesa.
- **Tela do mestre:** a área do mapa mostra o mesmo que os jogadores veem. **⚔ CENA 3D (SÓ EU)**, na barra do mapa ou na imagem, e o botão da aba Mesa deixam o mestre olhar outra coisa só na tela dele.
- **O modo fica salvo** em `data/mesa.json`.
- **Desempenho:**
  - Com o mapa ou a imagem cobrindo a tela, o celular para de desenhar a cena 3D.
  - O mapa é desenhado num canvas, só a parte visível, e com a versão da imagem que basta para o zoom: 1/4 com o mapa inteiro, 1/2 no meio. A imagem grande só é baixada quando alguém aproxima bastante.
  - Os marcadores de lore não ficam mais pulsando: com o mapa parado, o trabalho do processador caiu 7 vezes.

### Mapa de Faerûn

- **Mover:** arraste com um dedo. Dois dedos ou a roda do mouse aproximam e afastam. **⌖ MAPA TODO** volta para o mapa inteiro.
- **Escala:** a do próprio mapa, que vai de 0 a 480 milhas em 601,5 pixels (0,8 milha por pixel). No canto, uma barra de escala acompanha o zoom.
- **📏 RÉGUA:** arraste de um ponto a outro. Aparecem a distância em milhas e em km e o tempo de viagem a pé, no ritmo normal (24 milhas por dia), rápido (30) e lento (18), como no Livro do Jogador 2024.
  - De Águas Profundas a Portal de Baldur, em linha reta, dá 466 milhas (749 km), uns 19 dias a pé.
- **🧭 ROTA:** toque ponto a ponto (partida, paradas, destino). A conta da viagem vai somando trecho por trecho.
  - **SALVAR** pede um nome e guarda a rota para todos. **DESFAZER** tira o último ponto.
  - **🗺 ROTAS** lista as rotas salvas, com autor, distância e tempo. 👁 leva até a rota, e ✕ apaga (quem fez a rota ou o mestre).
  - O mestre tem **Apagar todas as rotas** na aba Mesa. As rotas ficam em `data/mesa.json`.
- **Ao vivo:** quando alguém usa a régua ou desenha uma rota, todos veem na hora, na cor do personagem e com o nome.
  - Cores: Guy dourado, Kaira lilás, Ghult'ok laranja, mestre azul-claro.
  - A régua some 12 segundos depois de soltar.
- **Ping:** segure o dedo (ou o botão esquerdo do mouse) parado num ponto por meio segundo. Aparecem ondas com o nome de quem marcou.
  - **Ping do mestre:** a tela de todos os jogadores desliza até o ponto e aproxima.
  - Quem está na cena 3D recebe um aviso.
- **📍 LUGARES:** liga e desliga os pontos de lore de 53 lugares: as capitais, as cidades grandes da Costa da Espada e do Norte, os Vales e o Mar da Lua, além de ruínas e lugares famosos.
  - Toque num ponto para ler um resumo. O link leva à página do lugar na Forgotten Realms Wiki, em inglês.
  - Com o mapa inteiro aparecem só os nomes das capitais e regiões; aproximando, aparecem todos.
  - A escolha fica guardada no celular.
- **📜 FICHA:** abre a ficha sem sair do mapa.

**Dados:** `fontes/mundo/gerar_faerun.py` gera `public/assets/mundo/faerun.json`, com a escala e os lugares. As posições foram conferidas uma a uma sobre a imagem. Os textos de lore foram escritos aqui, em resumo próprio, para a época da 5ª edição. O mapa original enviado fica em `fontes/recebidos/mundo/` e não vai para o GitHub. O jogo usa três cópias em WEBP: 0,2 MB, 0,8 MB e 2,7 MB.

### Imagens (teatro da mente)

- **Enviar:** pelo botão **Enviar imagem…** ou arrastando os arquivos para a aba Mesa. Aceita PNG, JPG, WEBP ou GIF, até 40 MB. As imagens ficam em `data/imagens/`.
- **Mostrar:** clique numa imagem e ela aparece em tela cheia para todos, com a legenda, se você escreveu uma. Os jogadores podem aproximar com os dedos.
- **Apagar:** ✕ na miniatura.

Código: `public/js/mundo.js` (mapa e imagem), mensagens `mesa`, `ping`, `traco`, `rota_add`, `rota_del` e `rotas_limpar` em `server.js`.

## Régua

Mede a distância entre dois pontos do mapa, de quadrado a quadrado. Segue a regra do Livro do Jogador 2024: cada quadrado vale 1,5 m e a diagonal também conta 1 quadrado.

- **Jogador:** o botão **📏 RÉGUA**, no canto esquerdo, ou a tecla R no PC. Funciona dentro e fora de combate.
  - A câmera sobe num arco até a visão de cima, com a mesma transição da área de magia.
  - Toque num ponto e arraste o dedo: a linha tracejada vai sendo desenhada, e o rótulo na ponta mostra os metros, os quadrados e a distância em linha reta quando ela for diferente.
  - Os dois quadrados das pontas ficam destacados. A linha fica na tela até você medir de novo.
  - Dois dedos arrastam o mapa e aproximam ou afastam. No PC: botão direito arrasta, a roda dá zoom. **＋ / －** também funcionam.
  - **◀ VOLTAR** (ou Esc) volta para a visão de antes. Enquanto mede, o personagem fica parado.
- **Mestre:** o botão **📏 RÉGUA**, no canto superior direito do mapa, ou a tecla R. Com a régua ligada, arraste com o botão esquerdo para medir. O direito continua arrastando o mapa. Esc desliga.

- **Ao vivo:** o mestre e os outros jogadores veem a régua de quem está medindo na cena 3D, com o nome e a distância.

Código: `public/js/regua.js`.

## Ficha do personagem

Guy (clérigo), Kaira (feiticeira) e Ghult'ok (bárbaro) têm ficha. Quem joga com eles vê o botão **📜 FICHA** no canto esquerdo.

- **Onde fica salva:** no computador do mestre, na pasta `fichas` do projeto (`fichas/Guy.json`, `fichas/Kaira.json`, `fichas/Ghultok.json`). Salva sozinha a cada mudança, enquanto o servidor está aberto. A pasta não vai para o GitHub.
- **Aba FICHA:** o jogador preenche nível e atributos. O resto sai das regras da classe (Livro do Jogador 2024, dados do 5eTools):
  - modificadores, bônus de proficiência e salvaguardas da classe (marcadas com ●);
  - subclasse a partir do nível 3: domínio do clérigo, origem da feiticeira ou caminho do bárbaro. No Guy, também a Ordem Divina;
  - PV máximos sugeridos pelo dado de vida (pode mudar), CA, deslocamento, iniciativa, percepção passiva, CD e ataque de magia, dano de fúria;
  - perícias: toque para marcar proficiência; as opções da classe têm ★;
  - características de classe nível a nível, com as já liberadas acesas;
  - anotações livres.
- **Aba RECURSOS:**
  - pontos de vida, com botões de dano e cura e PV temporários;
  - espaços de magia por círculo (toque para gastar ou recuperar);
  - usos de Canalizar Divindade, Fúria, Feitiçaria Inata e pontos de feitiçaria;
  - **descanso curto:** recupera 1 uso de Canalizar Divindade e de Fúria;
  - **descanso longo:** tudo volta, inclusive os PV e os espaços. Toque duas vezes para confirmar.
- **Mestre:** a aba **Fichas** mostra o resumo de cada um: nível, PV, CA, espaços livres, usos e as magias preparadas do Guy.

### Magias preparadas do Guy

O clérigo pode preparar qualquer magia da lista de clérigo, até o círculo que o nível permite. A quantidade segue a tabela do clérigo 2024.

| Nível | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Magias preparadas | 4 | 5 | 6 | 7 | 9 | 10 | 11 | 12 | 14 | 15 |
| Círculo máximo | 1º | 1º | 2º | 2º | 3º | 3º | 4º | 4º | 5º | 5º |

Os truques são 3 até o nível 3, 4 do 4 ao 9 e 5 a partir do 10, com +1 pela Ordem Divina Taumaturgo.

- **Preparar:** na aba **MAGIAS**, fora de combate, toque nas magias. O contador mostra quantas cabem, e a ficha recusa passar do limite.
- **Domínio:** a partir do nível 3, as magias do domínio ficam sempre preparadas e não contam no limite.
- **Cada magia mostra:** efeito, tempo de conjuração, alcance ou área, e as marcas de concentração e ritual. O **ⓘ** abre a página da magia no 5e.tools, em inglês.
- **Em combate:** a lista fica travada. No menu **MAGIA** aparecem só os truques, as preparadas e as de domínio. Não aparecem as magias prontas genéricas nem as de 1 minuto ou mais.
  - **Espaços:** magias de 1º círculo ou mais gastam um espaço. Com mais de um círculo livre, o jogo pergunta qual usar e mostra o dano ou a cura no círculo elevado.
  - **Sem espaço:** a magia aparece apagada.
  - **Truques:** o dano sobe com o nível do personagem.
- **Item mágico:** a opção **Item mágico (alvo único)** e a área livre continuam no menu, para poções, varinhas e pergaminhos. Elas não gastam espaço.
- **Fora de combate:** o botão **◎ ÁREA DE MAGIA** mostra as magias de área preparadas, e confirmar também gasta o espaço.

**Kaira:** não prepara, mas o grimório dela agora segue a ficha. Em combate aparecem só os círculos que o nível permite, e cada magia gasta um espaço, do mesmo jeito. O grimório da Kaira no jogo continua indo até o 3º círculo.

**De onde vêm os dados:** `fontes/dados/gerar_dnd.py` lê os arquivos do 5eTools guardados em `fontes/dados/5etools/` e gera `public/js/dnd-dados.js`. São 139 magias: as 117 da lista de clérigo mais as dos quatro domínios. Os nomes em português foram traduzidos aqui. O nome original aparece ao parar o mouse em cima.

Código: `public/js/regras.js` (contas), `public/js/ficha-ui.js` (painel), mensagem `ficha` em `server.js`.

## Luna, a mascote do grupo

A Luna (golden retriever de armadura, nível 7) tem ficha própria e é controlada por quem joga de **Kaira**.

**Ficha** (`public/js/luna.js`): Fera Média, CA 16, PV 51 (7d8+14), deslocamento 12 m, FOR 16 · DES 14 · CON 15 · INT 6 · SAB 14 · CAR 12, proficiência +3, iniciativa +2, Percepção passiva 15, CD 14, salvaguardas FOR +6 / CON +5, perícias Atletismo +6, Percepção +5, Sobrevivência +5; traços Faro e Audição Aguçados e Lealdade Inabalável. A ficha tem as abas FICHA, AÇÕES (cada ação descrita por inteiro) e RECURSOS (usos de Latido Heroico e Instinto Protetor, descanso curto/longo, PV, dano, cura e PV temporários). Fica salva no servidor como `fichas/Luna.json`; o mestre vê o resumo na aba Fichas.

**Invocar**
- Fora de combate: botão redondo **🐾** (à direita, só para a Kaira). Os botões da Luna na tela da Kaira são só ícones: 🐾 invocar/chamar, 🐕 visão da Luna, 📜 ficha da Luna.
- Em combate: **Ação bônus › Invocar Luna**.
- Nos dois casos a tela vai para a visão tática; a Kaira arrasta o quadrado dentro do círculo de 9 m e confirma. Um brilho dourado (círculo de patas, coluna de luz e faíscas) aparece no ponto escolhido e a Luna surge no meio dele. Se ela já estiver no mapa, reaparece no novo ponto.
- Em combate, a Luna entra na ordem logo depois da Kaira e tem o próprio turno.

**Visão da Luna**: botão **🐕**. Abre a tela da Luna por cima (olhos à altura de um cão, sem visão no escuro); **◀ VOLTAR À KAIRA** fecha. Enquanto está aberta, a cena da Kaira para de desenhar para poupar o celular. Quando chega o turno da Luna, a tela da Kaira mostra "TURNO DA LUNA!" e o botão pulsa.

**Ações no turno da Luna**: o menu só mostra o que ela pode fazer:
- AÇÃO: Mordida, Disparada, Desengajar, Esquivar, Ajudar, Esconder, Procurar;
- AÇÃO BÔNUS: Latido Heroico;
- REAÇÃO: Instinto Protetor e ataque de oportunidade.

Latido e Instinto mostram os usos que restam e ficam apagados quando acabam. O servidor também recusa.

**Investida da Companheira (automática)**
- Quando a Luna anda 3 m ou mais em linha reta no turno dela (e a ação ainda está livre), aparece só um ícone **⚡** pulsando acima do medidor de movimento: é o aviso de que a Investida está pronta. Os alvos à frente aparecem marcados com ⚡ INVESTIDA na lista da Mordida, e a explicação completa está no menu da Mordida e na ficha.
- Ao morder um deles, o registro vira "Investida da Companheira (Mordida)" e todos veem o aviso **INVESTIDA!**: se a mordida acertar, o alvo faz um teste de Força CD 14 ou fica Caído. Os dados continuam na mesa.
- Regra usada: andou pelo menos 3 m desde o início do turno, o alvo está na direção do movimento e ela chegou mais de 2 m mais perto dele.

**Latido Heroico** (v39): ação bônus, 1 vez por dia (volta no descanso longo). Dá 5 + a proficiência da Luna em PV temporários (no nível 7: 8; sobe com o nível dela; sem acumular) e vantagem na primeira rolagem seguinte. Só afeta **personagens dos jogadores** aliados a até 9 m: o servidor escolhe sozinho quem está no alcance e deixa de fora inimigos e criaturas do mestre. No menu, a opção já mostra quem o latido alcança naquele momento. **PV da Luna**: botões −5, −1, +1, +5 direto na aba FICHA (e na aba RECURSOS); o dano gasta primeiro os PV temporários. **0 PV**: a Luna volta para o totem mágico em que fica guardada; a Kaira a invoca de novo. **Instinto Protetor** gasta um dos 2 usos.

**Modelo** (`public/assets/characters/luna/char_luna.glb`)
- O GLB recebido (4,75 milhões de triângulos) fica guardado em `fontes/recebidos/` e não foi alterado.
- `fontes/blender/luna_1_reduzir.py` importa o GLB e guarda a malha original (e uma primeira redução por fatias).
- `fontes/blender/luna_1b_textura.py` refaz a malha e a textura (v38): o modelo recebido é feito de milhões de lascas soltas com a textura em milhares de ilhas pequenas, e a redução direta deixava buracos e cacos de cor (pedaços verdes e pixelados). Agora a malha é refeita por remalha de voxels (3 mm) e reduzida para 70 mil triângulos, ganha UVs novas, e a cor é "assada" de volta do original (para cada pixel novo, o ponto mais próximo na malha original e a cor da textura original ali), em 2048×2048.
- `fontes/blender/luna_2_rig.py` faz o restante:
  - endireita o modelo, que vinha girado 25°;
  - cria um esqueleto de quadrúpede: coluna, pescoço, cabeça, mandíbula, orelhas, 4 ossos de cauda, patas com escápula, cotovelo, pulso, coxa, joelho e jarrete, ossos de pelagem no peito e na barriga, e 3 ossos de capa;
  - pesa os vértices por região e suaviza pela malha;
  - anima `idle` (ofegante, com a pelagem respirando e a cauda abanando), `walk` (trote), `run` (galope), `attack` (mordida) e `bark` (latido).
- Esse passo foi feito com o Blender (bpy) aqui na nuvem, não no Blender do seu computador.
- O retrato do turno é a ilustração "Cão Dourado em Armadura Fantástica" (`fontes/recebidos/retratos/luna_cao_dourado.png`).

## Modelos novos da Kaira, do Guy e do Ghult'ok (v38)

Os três heróis trocaram de modelo (GLB enviados em `fontes/recebidos/kaira_v2_recebido.glb`, `guy_v2_recebido.glb` e `ghultok_v2_recebido.glb`; os originais não são alterados). Os arquivos do jogo têm os mesmos nomes de antes, então nada muda nas fichas nem na escolha de personagem; os modelos antigos continuam no histórico do git.

Cada um tem um script (`fontes/blender/kaira_v2_rig.py`, `guy_v2_rig.py`, `ghultok_v2_rig.py`) e todos usam `heroi_v2.py`:
- **Esqueleto** com os mesmos nomes de ossos dos modelos antigos (assim idle, magia, ataque, dano e morte antigos continuam servindo), medido nas vistas do modelo novo. Ossos extras de pano e cabelo: capa e capuz do Guy, capa de pele e tanga do Ghult'ok, mangas, mechas, brincos e vestido (com cauda) da Kaira. As pernas da Kaira não são espelhadas (ela está parada com a esquerda à frente).
- **Pesos**: cada vértice é classificado (cabeça, braço, mão, perna, capa, saia...) por posição e cor da textura; braços, mãos e pernas são **soltos** do pano (viram ilhas separadas), e depois os pesos são suavizados pelas arestas da malha. É isso que evita lascas esticadas quando o braço ou a perna mexe dentro da capa ou do vestido.
- **Andar e corrida refeitos** para as proporções novas (contato, descida, passagem e subida; quadril, tronco, braços, cabelo e pano com atraso crescente):
  - Kaira: passo curto e elegante de vestido longo, centrado no quadril; a frente do vestido é empurrada pela perna e a cauda arrasta atrás.
  - Guy: passo curto e rápido de halfling com quique; a capa abre atrás e o tabardo segue as coxas.
  - Ghult'ok: passada pesada de orc grande; a capa de pele balança atrás.
- **Ataque novo do Ghult'ok**: soco cruzado com o punho esquerdo (no modelo antigo os braços eram colados no manto e o golpe era uma cabeçada).
- A forma alada da Kaira (Revelação Celestial, `char_kaira_asas.glb`) continua sendo o modelo antigo com asas.
- Rodar: `python3 fontes/blender/<herói>_v2_rig.py` (com `qa` no fim, gera uma folha de conferência em /tmp).

## Feitiços da Kaira (v41)

O grimório da Kaira (`public/js/area.js`, GRIMORIO_FEITICEIRO) vai até o 4º círculo. No 3º, além de Bola de Fogo, Relâmpago, Medo, Padrão Hipnótico, Lentidão, Nuvem Fétida, Tempestade de Granizo e Toque Vampírico, entraram Contramágica (reação), Dissipar Magia, Velocidade, Voo e Piscar. O 4º círculo é novo: Tempestade de Gelo, Esfera Vitriólica, Confusão, Muralha de Fogo, Definhar, Banimento, Metamorfose, Enfeitiçar Monstro, Dominar Fera, Invisibilidade Maior, Pele de Pedra e Porta Dimensional. Os círculos aparecem pelo nível da ficha: 3º a partir do nível 5, 4º a partir do nível 7.

## Ações lendárias (v42) — estilo "S-Break" de Trails

**Quem é lendário**
- Monstros listados em `public/assets/lendarias.json` já entram no combate como lendários. Hoje é o Dragão do Véu Corrompido: Dragão Negro Adulto do Livro dos Monstros 2024, com 3 usos e as ações Nuvem de Insetos, Presença Assustadora e Bote.
- Qualquer outro monstro vira lendário pelo botão **⚜** na linha dele na lista de combate do mestre. Clicar de novo muda o número de usos (0 desliga). Esses monstros usam a lista genérica do mesmo arquivo: Ataque, Mover-se, Recuo Ágil (sem oportunidade), Conjurar Magia e Golpe em Área.
- Na ordem de turno, todo monstro lendário leva um ⚜.

**Fluxo**
1. No fim do turno de qualquer criatura (que não seja o próprio monstro), se algum lendário ainda tem usos, a tela do mestre mostra **⚜ AÇÃO LENDÁRIA?** com uma barra de tempo (12 s, campo `tempo` do arquivo). Atalhos: **S** usa (quando é um monstro só) e **N** passa. Se o tempo acaba, a chance é perdida e a vez segue. Enquanto o mestre decide, ninguém anda nem age (reações continuam valendo), e os celulares mostram "⚜ AÇÃO LENDÁRIA? · o mestre está decidindo…".
2. Ao aceitar, todas as telas mostram a faixa **INIMIGO · AÇÃO LENDÁRIA!**. O monstro vai para o topo da ordem, com brilho vermelho e o rótulo "LENDÁRIA", e a visão dele abre sozinha na tela do mestre.
3. Na visão do monstro, o menu vira **⚜ AÇÃO LENDÁRIA**. Em **ESCOLHER AÇÃO** aparecem as ações com custo, efeito, se movem (provocando ou não ataque de oportunidade) e as de 1 vez por rodada. Escolhida a ação, todas as telas mostram o **corte dos olhos** do monstro numa faixa inclinada neon, com o nome da ação embaixo.
4. A ação usa o que o VTT já tem:
   - **ataque**: escolher o alvo; o ataque normal vai para o registro;
   - **alvo**: um efeito numa criatura;
   - **area**: a ferramenta de área, com a forma pronta (ex.: o cone de 9 m de Medo) ou escolhida na hora;
   - **magia**: a lista de magias prontas;
   - **mover**: anda até o limite da ação (metade ou todo o deslocamento, ou metros), e só as ações com `semAdO` não provocam ataque de oportunidade;
   - **mover_ataque**: anda e ataca, como o Bote.
5. Fora isso, o monstro não pode agir nem se mover. **CONCLUIR** encerra a ação; se outro lendário ainda pode agir, a pergunta vem de novo; senão a vez passa. Os usos voltam no início do turno do monstro.

**Arquivos**
- Efeitos: `public/js/lendaria.js` (faixa, corte e som sintetizado na hora) e o CSS no fim de `estilo.css`.
- Faixas dos olhos: `public/assets/olhos/<modelo>.webp`. As do dragão, esqueleto e kobold são recortadas da arte em alta (`fontes/olhos_gerar.py`). A do Troll vem de um render do modelo 3D (`fontes/blender/olhos_troll.py`). Um monstro sem faixa usa o retrato ampliado na altura dos olhos.

## Mapa pronto: o navio (v45) — galeão Albatroz Rubro

Na aba **Cena**, em **Mapas prontos**, o botão **Navio: galeão Albatroz Rubro** carrega um galeão de três mastros navegando em mar aberto, com 9 marujos trabalhando. Ele vem sem monstros. Os jogadores entram na cintura do convés principal.

**Um navio só, com andares de verdade (v45)**
- O navio é uma única estrutura 3D: os conveses ficam um em cima do outro, dentro do mesmo casco, e se desce e sobe **andando pelas escadas**. Não há mais conveses separados no mapa nem passagens de "teletransporte".
- O navio ficou maior: cerca de 52 m de casco (70 unidades) e 15 m de boca (20 unidades). O corredor dos oficiais tem 3,3 m de largura, as escadas grandes 2,7 m, a porta do tombadilho e a da cabine do capitão 2,4 m (portas duplas) e a passagem da cozinha para o refeitório 3,45 m.
- As escadas são maciças (cada degrau é um bloco até o piso de baixo), então não se vê o mar por entre os degraus. Os vãos das escadas têm guarda-corpo.
- Dentro do casco não há água: o mar não aparece no porão nem na bateria.
- A câmera em 3ª pessoa fica abaixo do teto de cada convés, e a visão tática corta o que está acima de quem joga.
- Tela do mestre: o seletor **CONVÉS** (Topo, Convés principal e cabines, Bateria, Porão) corta tudo o que está acima do convés escolhido. Monstros e objetos colocados ou arrastados pelo mestre ficam no convés que está à mostra.

**Os conveses**
- **Tombadilho e castelo (em cima):** o timão, a bitácula, a claraboia, o mastro da mezena, dois caçadores de popa e as lanternas; na proa, o sino, a chaminé da cozinha, o molinete e o traquete. Sobe-se pelas escadas junto da amurada, dos dois lados.
- **Convés principal:** a cintura tem 8 canhões, o cabrestante, a escada grande para a bateria, o escaler e as malaguetas. Sob o tombadilho ficam o corredor dos oficiais, com 4 camarotes, e no fim a cabine do capitão, com janelas de popa, escrivaninha, mesa de cartas, cama com cortinas, estante e lustre. Sob o castelo fica o paiol do contramestre.
- **Bateria:** 8 canhões, as mesas do rancho e as redes da tripulação, a sala de armas na popa e a cozinha na proa (fogão de tijolo e caldeirão). A escada do porão fica perto da cozinha.
- **Porão:** paiol de pólvora, prisão com grades, despensa, carga, beliches, bomba de porão, barris de água, velas e cabos de reserva.

**Colisão**
- Os NPCs (marujos, moradores) não bloqueiam ninguém: dá para passar por eles.
- Monstros e objetos do mestre bloqueiam: não se atravessa um inimigo. Só se passa se houver espaço livre para contorná-lo.

**Canhões (18)**
- São 8 na cintura, 2 caçadores de popa no tombadilho e 8 na bateria. Os da bateria atiram pelas portinholas do costado.
- Perto de um canhão aparece **🎯 USAR CANHÃO**, na coluna de botões da esquerda, acima de FICHA. Desde a v46 ele fica longe dos botões da Luna, e o botão de abrir porta também fica ali. Com o controle de voo ou de nado na tela, os botões da Luna vão para o lado dele. A câmera vai para a visão de cima, inclinada, olhando o mar na direção da portinhola. Na tela aparecem o arco de tiro e os dois alcances: a faixa dourada até 180 m (normal) e a laranja até 720 m (longo, com desvantagem).
- Os três passos seguem o Canhão do Guia do Mestre 2024:
  1. **CARREGAR**: ação Usar Objeto.
  2. **MIRAR**: toque no mar para escolher o ponto (ele fica preso ao arco e ao alcance), depois MIRAR. Também gasta a ação Usar Objeto.
  3. **FOGO!**: a ação de ataque, +6 para acertar, 44 (8d10) contundente.
- Fora de combate não há limite de ações. Em combate, cada passo gasta a ação do turno, então quem quer atirar rápido precisa de tripulação: um carrega, outro mira, outro dispara. O estado de cada canhão (carregado, mirado, quem fez) é o mesmo para todos.
- O tiro aparece e se ouve em todas as telas, inclusive na do mestre: clarão, fumaça, a bala em arco e o splash no mar ou a explosão. Quem atirou vê a câmera acompanhar a bala.
- O registro do combate mostra o ataque com a distância e o alvo, se houver alguém a até 1,5 m do ponto. **A rolagem continua na mesa.**
- **ver 180 m / ver 720 m / ＋ / －** e a roda do mouse (ou pinça) aproximam e afastam. **✕ SAIR** ou **Esc** voltam para a visão normal.

**Mar e balanço**
- O mar tem ondas de verdade, somadas no shader. Há espuma em volta do casco, a onda da proa e a esteira, e o padrão da água corre para trás porque o navio está navegando.
- O navio joga suave: rolagem, arfagem e subida em senoides de períodos diferentes. Quem balança de fato é o mundo de fora (mar e céu), ao contrário. Assim a colisão, o deslocamento e a rede continuam exatos.
- Nos conveses de baixo, as redes e o lustre ficam de prumo e balançam em relação ao navio.
- Na visão tática e no canhão, o balanço some devagar, para medir e mirar com o mapa parado.
- Velocidade, ondas e balanço ficam em `navio` dentro de `public/assets/maps/navio/dados.json`.

**Marujos (9 NPCs, cada um com a sua rotina)**
- No convés principal:
  - Tobias, o timoneiro, no timão;
  - Nilo, o vigia, no castelo, com a mão na testa;
  - Bento, ajoelhado esfregando o convés;
  - Joca, alando os cabos;
  - Zé, que desce a escada grande com um caixote até a bateria e volta;
  - Marta, a contramestra, que circula e sobe ao tombadilho pela escada de bombordo;
  - o Capitão Aurélio, na cabine sob o tombadilho (lê na mesa de cartas, olha pelas janelas, vai à estante).
- Na bateria: Gaspar, o cozinheiro (mexe o caldeirão e corta na mesa).
- No porão: Otto, o intendente, anotando a carga.
- Os modelos e as animações novas (timão, vigiar, esfregar, puxar), o tricórnio e o lenço de marinheiro foram feitos do zero por script no Blender.

**Arquivos e como gerar de novo**
- Planta (casco, alturas dos conveses, escadas, vãos, paredes com altura, móveis, canhões, luzes): `fontes/mapas/navio_planta.py`.
- `python3 fontes/mapas/navio_texturas.py`: texturas (convés, costado pintado, velas, bandeira, carta náutica, vista do mar das janelas…).
- `python3 fontes/blender/navio_cenario.py`: o navio inteiro no Blender, gerando `navio.glb` (cerca de 130 mil triângulos: casco, conveses, forro, anteparas, portas, escadas maciças, móveis e mastreação) e `fontes/blender/navio.blend`.
- `python3 fontes/mapas/navio_gerar.py`: os pisos (`camadas`: vários pisos por ponto), a colisão com altura, `dados.json`, `vida.json` e o mapa pronto `mapas/prontos/navio.json`, com `map.canhoes`, que o servidor confere.
- `python3 fontes/blender/npcs_navio.py` (modelos dos marujos) e `python3 fontes/mapas/navio_npcs.py` (rotas, conferidas contra a colisão).
- No jogo: `groundAt(x, z, yRef)` e `ceilingAt` em `public/js/cenario.js` (o piso de cada andar), `public/js/navio.js` (mar e balanço) e `public/js/canhao.js` (visão do canhão e o tiro). Jogadores e criaturas levam `fy` (o piso em que estão) pelo servidor.

## Água: nadar, mergulhar e prender a respiração (v44)

Vale em qualquer mapa com água funda: o mar do navio, o rio, as poças.

**Nadar e boiar**
- Quando a água passa da altura do pescoço, o herói **nada**. Ele boia com a cabeça fora d'água e sobe e desce com as ondas (no navio, com as ondas de verdade). Ninguém afunda sem parar.
- Guy, Kaira e Ghult'ok ganharam dois clipes novos:
  - `swim`: nado de peito. Os braços abrem e voltam ao peito, os joelhos dobram, e a pernada de sapo sai junto com os braços indo à frente. Depois vem o deslize. O corpo sobe a cada braçada, e a capa, a saia e o cabelo ondulam na água.
  - `swim_idle`: boiando no lugar, com o corpo quase em pé. Os braços fazem um oito para sustentar, as pernas pedalam alternadas e a cabeça olha em volta.
- No mar do navio a água ficou um pouco transparente olhando de cima: dá para ver o corpo de quem nada (e o casco) embaixo da superfície. De longe e em ângulo rasante ela continua opaca.
- Quem não tem clipe de nado (Luna, Kaira com asas, outros monstros) boia em pé, como antes.

**Mergulhar**
- Na água funda aparecem os mesmos botões do voo, com o rótulo **NADANDO**:
  - ▼ (ou **Shift**/**C**) mergulha;
  - ▲ (ou **Espaço**) volta à tona.
- O painel mostra a profundidade (**MERGULHO 3 m**). Ninguém passa do fundo.
- Com a câmera debaixo d'água, a tela fica azul. Em 3ª pessoa, a câmera não atravessa a superfície: fica acima de quem nada e embaixo de quem mergulha.
- **Custo no combate** (D&D 2024): nadar e mergulhar contam a distância em 3D. Quem não tem deslocamento de natação paga o dobro, como terreno difícil. Monstro com deslocamento de natação usa o dele: a tartaruga-dragão nada 15 m.

**Fôlego (regra de Asfixia do D&D 2024)**
- Com a cabeça debaixo d'água, o herói prende a respiração. A barra 🫧 no alto da tela mostra quanto resta.
- Duração: 1 + modificador de Constituição minutos, no mínimo 30 s. O servidor lê a CON da ficha: CON 14 dá 3 minutos.
- O fôlego corre assim:
  - fora de combate, pelo relógio de verdade;
  - em combate, 6 s (uma rodada) no fim de cada turno do herói.
- **Sem fôlego**: ganha 1 nível de Exaustão no fim de cada turno (fora de combate, a cada 6 s). Cada nível dá −2 nos testes de d20 e −1,5 m de deslocamento, e o servidor já desconta o deslocamento. Exaustão 6 = morre afogado.
- **Ao voltar à tona**: respira de novo, o fôlego enche e somem os níveis de Exaustão que vieram da asfixia.
- **Regra da mesa: dano tira fôlego.** Cada vez que o herói perde PV na ficha com a cabeça debaixo d'água, perde 6 s de fôlego (uma rodada). Para mudar, inicie o servidor com `FOLEGO_DANO=12 npm start` (o número é em segundos).
- O jogador vê os avisos na própria tela. O mestre vê os de todos (🫧). Em combate, eles também entram no registro.

## Tartaruga-dragão (v44)

Está em **Inimigos**: **Tartaruga-dragão**, Imensa (4 × 4 quadrados), com cerca de 10 m. O modelo veio do Tripo com 4,9 milhões de triângulos. Foi reduzido para 40 mil e ganhou esqueleto e animações por script.

**Os números** (Livro dos Monstros 2024; a rolagem continua na mesa)
- CA 20, 356 PV, anda 6 m, nada 15 m, anfíbia.
- Multiataque: três Mordidas, e uma delas pode virar Cauda.
- **Sopro de Vapor** (recarga 5–6): cone de 18 m, TR de Constituição CD 19. Falha: 56 (16d6) de fogo; sucesso: metade. Estar debaixo d'água não dá resistência.
- Ações lendárias da mesa (3 usos por rodada): veja **Tartaruga-dragão no combate (v46)**, logo abaixo.

**Animações**
- `swim`: duas remadas de tartaruga marinha por ciclo, com as nadadeiras da frente "voando" na água. Na descida, a borda de ataque fica para baixo e a nadadeira varre para trás; na subida, ela gira e volta. As pontas chicoteiam atrasadas, o casco sobe a cada remada, as traseiras fazem de leme e a cauda ondula.
- `swim_idle`: boiando com o casco fora d'água. Sobe e desce, balança, faz um oito curto com as nadadeiras, olha em volta e solta um bufo.
- `idle` e `walk` (em terra): respira com o casco e rasteja empurrando com as duas nadadeiras da frente juntas.
- `cast`, o Sopro de Vapor (2,8 s): recolhe o pescoço, incha e empina, firma as nadadeiras. Depois dispara a cabeça para a frente, escancara a boca e solta o vapor por mais de 1 s, varrendo o cone com o corpo tremendo.
- `attack`: mordida, com bote e tranco. `hit`: dano.
- `death`: debate-se, perde a força, vira de barriga para cima e afunda.

**Usar o sopro**
1. Na visão do monstro, abra **AÇÃO ▸ Magia** (ou **ÁREA DE MAGIA**, fora de combate).
2. Escolha **ARMA DE SOPRO ▸ Sopro de Vapor**. O cone de 18 m já vem pronto.
3. Aponte e confirme.

Em todas as telas, inclusive na do mestre, a tartaruga toca o `cast`. Da boca dela sai um jato de vapor escaldante que enche o cone, com som de chiado e um ronco grave. Depois fica uma névoa quente que sobe e se desfaz.

**Arquivos**
- `python3 fontes/blender/tartaruga_1_reduzir.py`: importa o GLB recebido (`fontes/recebidos/tartaruga_dragao_recebido.glb`), reduz e salva `tartaruga_reduzida.blend`.
- `python3 fontes/blender/tartaruga_2_rig.py`: esqueleto, pesos, os 8 clipes e o GLB do jogo.
  - O esqueleto tem casco rígido num osso só, pelve, pescoço em 2 ossos, cabeça, mandíbula, nadadeiras em 3 segmentos de cada lado, traseiras em 3, cauda em 8 e `socket_mouth`, o ponto de onde sai o vapor.
- O retrato da ordem de combate e a faixa dos olhos (corte da ação lendária) vêm da arte enviada pelo Caio (`fontes/recebidos/retrato_tartaruga_dragao.png`). O retrato antigo, renderizado do modelo por `python3 fontes/blender/retrato_tartaruga.py`, ficou guardado em `fontes/retratos_antigos/tartaruga_dragao_v44.webp`.
- Nadar dos heróis: `fontes/blender/heroi_v2.py` (`pose_swim`, `pose_swim_idle`). Os três scripts `*_v2_rig.py` gravam os clipes novos.
- No jogo:
  - `public/js/sopro.js`: o vapor;
  - `Session.agua()` em `common.js`: nadar, boiar e o fundo;
  - a superfície com as ondas: `superficie()` em `navio.js` e `waterTop` em `cenario.js`.
- No servidor: o fôlego (`folego`), o custo de nado em `costFrom` e o `fx` das áreas.

## Tartaruga-dragão no combate (v46)

**Retrato.** A ordem de combate usa a arte nova da tartaruga. O corte dos olhos da ação lendária também (`public/assets/olhos/Tartaruga_Dragao.webp`).

**Ações lendárias** (3 usos por rodada; ela já entra no combate como lendária). No fim do turno de outra criatura, o mestre aceita a oferta e, na visão do monstro, toca em **⚜ ESCOLHER AÇÃO**:

| Ação | Custo | O que faz |
|---|---|---|
| Ataque | 1 | um ataque de Garra ou de Cauda (o navio também pode ser o alvo) |
| Mover | 1 | anda até o deslocamento inteiro (nadando, 15 m). Nadando, não provoca ataque de oportunidade |
| Sopro de Vapor | 2 | o mesmo cone de 18 m do sopro, com a animação e o vapor. Use quando o sopro estiver recarregado |
| Aura Fervente | 3 | emanação de 6 m até o início do próximo turno dela. Quem começar o turno ali faz TR Con CD 24 ou sofre 40 (9d8) de fogo; estar debaixo d'água não dá resistência |

A **Aura Fervente** tem efeito próprio. Ao ligar, a tartaruga toca o `cast` e sai dela um anel quente que corre até a borda. Depois fica um disco de água fervendo, com ondas correndo para fora, borda acesa, ar tremendo na borda e brasas e vapor subindo. A área anda junto com a tartaruga e some sozinha no início do turno dela. Os testes de resistência continuam na mesa.

**Nado sem penalidade.** Quem tem deslocamento de natação (a tartaruga, 15 m) nada sem pagar dobrado e sem ser atrasado pela água. O medidor mostra **NADANDO**. Os heróis, sem deslocamento de natação, continuam pagando dobrado (**NADANDO ×2**).

**Mar fundo e o casco do navio.**
- O mar em volta do navio tem 22,5 m de profundidade.
- O casco é sólido até a quilha (cerca de 3,5 m abaixo da linha d'água). Na superfície, quem nada bate no costado.
- Por baixo do navio a passagem é livre: mergulhando abaixo da quilha (uns 7 m, para a tartaruga, que é alta), ela atravessa por baixo de um lado para o outro. Embaixo do casco o teto é o fundo do navio, e não dá para subir à tona ali.

**O navio como alvo (300 PV)**
- Na visão de um monstro do mestre, no mapa do navio, **Atacar** (e Magia, e o ataque lendário) mostra o alvo **⚓ O navio**. O mestre confere o alcance.
- Depois do ataque aparece um cartão para o mestre digitar o dano (**APLICAR**) ou **ERROU / NADA**.
- Os jogadores veem uma faixa: **"⚓ O NAVIO SOFREU 37 DE DANO"**. Nunca veem o total nem o máximo.
- Quando o navio passa de um nível, a faixa traz um aviso:

  | PV | Aviso |
  |---|---|
  | 75% | o casco range: o navio está avariado |
  | 50% | água entrando no porão: muito avariado |
  | 25% | NÍVEL CRÍTICO: o navio pode afundar (repete a cada golpe a partir daqui) |
  | 0 | O NAVIO ESTÁ AFUNDANDO |

- Na tela do mestre, a barra **CONVÉS** mostra **⚓ PV/300**, com os botões **− Dano** (qualquer dano, de qualquer fonte) e **Reparar** (volta a 300).
- O navio volta a 300 PV quando o mapa do navio é carregado de novo. O valor fica salvo em `data/navio.json`.

**Arquivos:** `public/assets/lendarias.json` (ações), `public/js/aura.js` (efeito da aura), `public/js/navio-ui.js` (avisos e cartão do dano) e, no servidor, `danoNavio`, `seguirAura` e o fim da aura em `beginTurn`.

## O que ainda não existe

- As paredes só têm um visual (pedra). Os monstros são o dragão negro adulto e quatro esqueletos.
- Na água, só Guy, Kaira (sem asas) e Ghult'ok têm animação de nado; os outros boiam em pé. A Luna não prende a respiração no app (o mestre controla). O fôlego é contado por herói, não por criatura: monstros que não respiram debaixo d'água ficam por conta do mestre.
- O ataque de oportunidade só avisa: o movimento de quem saiu não é interrompido, e o resultado continua na mesa.
- Mapas com corredores de 1 ou 2 quadrados não comportam uma criatura 3 × 3. A colisão do dragão é um círculo, então ele passa raspando onde caberia de lado.
- A vegetação é automática: ainda não dá para colocar ou tirar uma árvore específica.
- Olhar girando o celular (giroscópio).
- Andares de verdade só existem no navio. Nos outros mapas o relevo tem uma altura por ponto.
- Na tela do mestre, com um convés cortado, ainda dá para clicar sem querer numa criatura que está num convés de cima.
- Senha para a tela do mestre: qualquer pessoa na rede que abrir `/mestre` controla a cena.
- Condições e rolagem de dados no app. Os pontos de vida da ficha não aparecem nos tokens do mapa.
- Ficha para os outros heróis (Cavaleiro, Mago…): só Guy, Kaira e Ghult'ok têm classe definida.
- O alcance no chão é em linha reta: não desvia de paredes nem desconta terreno difícil antes de você andar.
- A ordem de combate não é salva: se o servidor for reiniciado no meio da luta, monte a ordem de novo.

- No Covil do Dragão Negro, pintar o terreno muda só o custo de movimento dos quadrados. A aparência do cenário continua a mesma. As ferramentas de parede e porta valem por cima do cenário.
- A altura do voo é contada a partir do chão de baixo. Quem voa por cima da crista sobe junto com o relevo.

## Créditos

Modelos 3D: KayKit Dungeon Remastered, KayKit Adventurers e KayKit Skeletons, de Kay Lousberg (www.kaylousberg.com), licença CC0.
Renderização: three.js (licença MIT).
Fontes: Anton e M PLUS Rounded 1c (SIL Open Font License), em `public/fonts`.

## Tela cheia no celular e botão direito do mestre

- **Jogador no celular:**
  - Ao tocar em ENTRAR, o jogo entra em tela cheia e a barra de endereço some, com o celular em pé ou deitado.
  - Se a tela cheia cair (o jogador saiu dela ou trocou de aba), aparece o botão **⛶** no canto direito para voltar.
  - No PC e na visão do monstro do mestre isso não acontece.
- **iPhone:** o Safari não deixa um site entrar em tela cheia. O jeito é tocar em Compartilhar e em "Adicionar à Tela de Início". Aberto por esse ícone, o jogo roda sem barra nenhuma, graças ao `manifest.webmanifest` e às metas `apple-mobile-web-app`. O jogo mostra essa dica uma vez.
- **Mestre:** o botão direito (que gira a câmera) não abre mais o menu do navegador em nenhum lugar da página, mesmo quando o clique termina fora do mapa. Nos campos de texto, o menu de copiar e colar continua funcionando.

## Movimento no combate: círculo a partir do início do turno

O movimento funciona como em Trails in the Sky.
- **Círculo:** no começo do turno fica marcado o ponto de partida, um losango ciano no chão. O anel mostra até onde o personagem pode ir, com raio igual a todo o deslocamento (9 m, por exemplo).
- **Reposicionar:** dentro do círculo o jogador anda à vontade. Ir para um lado e voltar não gasta nada, porque o gasto é a distância em linha reta do início até onde ele está.
- **Na borda:** o personagem para ali e desliza ao longo dela, sem atravessar.
- **Terreno difícil:** o trecho da linha reta que passa por ele conta dobrado, então o círculo encolhe daquele lado.
- **Voo:** no ar conta a distância 3D, incluindo subir e descer.
- **Disparada e metros extras:** a Disparada e os metros extras dados pelo mestre aumentam o círculo.
- **Ataque de oportunidade:** não mudou. Sair do alcance de uma criatura hostil dispara a reação na hora, mesmo que o personagem volte depois e mesmo sem terminar o movimento.
- **Paredes:** ao contornar uma parede, o caminho real pode ser maior que a linha reta. O jogo conta só a linha reta, como um círculo de movimento faz.
- **Medidor:** o medidor de movimento ficou menor. No celular deitado, ele mostra só os metros e a barra.


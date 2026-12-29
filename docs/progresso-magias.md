# Progresso: magias animadas, profundidade nos mapas e física

Ramo: `magias-e-profundidade` (sai da v46, `6523a4e`). Missão completa: `prompt-vtt-magias.md` (enviado pelo Caio em 2026-12-29).

## Situação

| Fase | Passo | Estado |
|---|---|---|
| 1 | 1.1 Diagnóstico | **feito** (2026-12-29) |
| 1 | 1.2 Fundação | **feito** (2026-12-29) |
| 1 | 1.3 Personagens | próximo |
| 1 | 1.4 Três provas (QA 1) | a fazer |
| 1 | 1.5 Assinaturas (QA 2) | a fazer |
| 2–4 | | a fazer (parada no fim de cada fase) |

**Próximo passo exato:** 1.3 (personagens).
1. Copiar os GLB do Meshy para `fontes/recebidos/<heroi>_v2_recebido.glb`.
2. Reconstruir a mão e o bracelete esquerdos do Ghult'ok e abrir os valores da pele dele.
3. Limpar as manchas e emendas da Kaira e suavizar a saia; igualar pele, cabelo e vestido da Kaira com asas.
4. Gravar relevo (normal map) e sombra de contato por script nos três.
5. Animações de base: criar o `attack` da Kaira e os 3 golpes + golpe em fúria do Ghult'ok.
6. Comparar antes e depois com `ferramentas/prova/closes.py`.

## 1.1 Diagnóstico (v46)

**A tabela "O que já existe" confere com o código**, com estes detalhes:
- `once()` em `makeCharacter` (`common.js`) trava o corpo inteiro (`locked`) até o clipe acabar. Toda magia cai em `ACT_CLIPS.magic` = `Spellcast_Shoot`, apelido de `cast`.
- Grimório da Kaira (`area.js`, `GRIMORIO_FEITICEIRO`): 50 entradas e 49 `en` únicos (Sopro do Dragão aparece duas vezes: a conjuração e o exalar).
- Clérigo (`dnd-dados.js`): 139 magias. Há 10 em comum com a Kaira, o que dá **178 magias únicas**.
- Na v46, a tela dos jogadores só desenha a cena 3D quando a mesa está no modo **Cena**. No modo Mapa do mundo (`mesa-cobre`), o desenho para.

**Clipes atuais**

| Modelo | Clipes | Observação |
|---|---|---|
| Kaira | idle, walk, run, cast, hit, death, swim, swim_idle | **não tem `attack`** |
| Kaira com asas | revelar, fly_idle, fly, recolher | 45 ossos, sem `cast`, sem sockets |
| Guy | idle, walk, run, cast, attack, hit, death, swim, swim_idle | |
| Ghult'ok | idle, walk, run, attack, cast, hit, death, swim, swim_idle | um só `attack` |

**Malhas e texturas**

| Modelo | Triângulos | Ossos | Arquivo | Texturas |
|---|---|---|---|---|
| Kaira | 12.448 | 81 | 1,85 MB | só cor (JPEG), sem normal map |
| Kaira com asas | 60.000 | 45 | 4,38 MB | cor + normal |
| Guy | 13.176 | 54 | 1,93 MB | só cor |
| Ghult'ok | 23.647 | 54 | 2,87 MB | só cor |

- **Os GLB "originais do Meshy"** que estão no PC (`pink_elf_woman`, `cleric_character`, `barbarian_warrior`) têm exatamente a mesma malha e a mesma única textura de cor que os modelos do jogo. **Não há fonte de alta resolução para gravar relevo**, então o relevo do passo 1.3 terá de ser esculpido ou pintado por script (cor e altura → normal, cavidade e AO).
- **O que se vê nas capturas** (`docs/capturas/v46/close_*.jpg` e `heroi_*.jpg`):
  - Kaira: tons verde-amarelados nas pernas e no tecido sob o vestido; saia e cauda do vestido com facetas.
  - Kaira com asas: pele e vestido mais claros e dessaturados que a Kaira normal.
  - Ghult'ok: muito escuro no couro, e a capa de pele cobre as mãos nos closes. A mão esquerda e o bracelete serão conferidos no Blender no passo 1.3.
  - Guy: o mais limpo. Rosto bom; os olhos atrás dos óculos estão sem brilho.

**Medidas de referência**

Medidas em navegador sem placa de vídeo (swiftshader, 960×540), com uma jogadora (Kaira) e a mesa no modo Cena. A medida serve para comparar versões, não é FPS de celular. Ela é tirada por `renderer.render` com `gl.finish()`; o download soma todos os arquivos da página.

| Mapa e hora | Download | Desenhos por quadro | Triângulos por quadro | Rasterização (mediana / p95) | Heap JS |
|---|---|---|---|---|---|
| Poço da Lua, manhã | 15,4 MB | 348 | 419 mil | 3,5 / 6,4 ms | 60 MB |
| Poço da Lua, noite | 15,5 MB | 350 | 431 mil | 4,1 / 7,9 ms | 37 MB |
| Navio, manhã | 28,8 MB | 304 | 562 mil | 4,0 / 6,5 ms | 70 MB |
| Navio, noite | 29,1 MB | 306 | 575 mil | 5,2 / 8,5 ms | 63 MB |

- O download inclui os heróis, a interface e o mapa. Só os arquivos de mapa equivalem aos 11 MB (poço) e 23 MB (navio) citados na missão.
- Nenhum erro no console nos quatro casos.
- Números brutos: `docs/capturas/v46/medidas.json`. Para gerá-los de novo: `python3 ferramentas/prova/diagnostico.py docs/capturas/v46` (servidor na porta 3111).
- **Teste com o mestre e dois jogadores juntos:** fica para a ferramenta de várias telas do passo 1.2, que vai medir origem, destino e atraso entre telas.

**Blender:** o do PC do Caio responde pelo addon MCP (versão 5.3.1, uma cena sem nome aberta: não mexer nela). No contêiner há o `bpy` 5.3.1 sem tela, para os scripts de `fontes/blender/`.

## 1.2 Fundação (feito)

**Mensagem `magia_fx` (server.js, bloco "magia_fx")**
- O cliente manda `conj` (id da conjuração) e `en` junto do `act` (combate) e do `aoe` (área).
- Fora de combate, uma magia sem área usa a mensagem nova `magia`.
- O servidor confere se a magia é do personagem (lê os grimórios) e espera 90 ms para juntar as partes. Depois manda uma `magia_fx` só, com id, quem conjura, `en`, círculo, tipo, origem, alvos (posição do servidor), área, semente e `t0`.
- As que têm área ficam em `magiasVivas` enquanto a área existir, e quem entra no meio as recebe no `init`.
- O registro de combate marca `fx: 1`, para as telas não tocarem o `cast` genérico.
- Teste: `node ferramentas/prova/ws_magia.mjs`.

**Diretor (`public/js/magias-fx.js`)**
- Fases: preparar → soltar (no tempo `soltar` do gesto, lido de `action.time`) → viajar → impacto → permanecer → encerrar.
- Os efeitos são desenhados numa cena própria, depois da passada do horário.
- Há uma luz só, criada no início. Ela também acende a noite, pelo uniforme `uMagiaP/uMagiaC` da `NightPass`.
- Efeitos de câmera: tremor por trauma² em tempo real, com respeito à redução de movimento e a `vtt.tremor = 0`; pausa de impacto só nos efeitos; câmera de conjuração (1ª → 3ª pessoa, que desliga em `vtt.camMagia = 0`).
- Com 3 efeitos grandes no ar, o próximo usa a versão leve.
- A agenda é no tempo da magia, então funciona em câmera lenta e no quadro a quadro.

**Efeitos**
- Peças ficam em `magias/pecas.js` e receitas em `magias/efeitos.js`.
- Receitas prontas: bola de fogo (carga, projétil com rastro, explosão no raio com marca de queimado e entulho que quica), cura (selo, pétalas, coluna e o pilar `Light` do Effekseer) e Fúria (pisada e aura).
- O Effekseer fica em `public/js/efk.js`. O motor é MIT e fica em `public/vendor/effekseer`; os efeitos `.efkefc` de exemplo (CC-0) ficam em `public/assets/magias/efk`.

**Outras peças**
- Catálogo: `public/assets/magias/catalogo.json`, gerado por `ferramentas/magias/gerar_catalogo.py`, com 178 magias + Fúria.
  - Nível A: 21 entradas.
  - Nível B: 120 entradas, com família de gesto escolhida pela forma, escola e efeito.
  - Nível C: 38 entradas.
  - Entradas com `fase` ainda usam a reserva.
- Validador: `node ferramentas/magias/validar.mjs` (`--estrito` na fase 2).
- Gestos: `public/assets/magias/gestos.json` diz o arquivo de cada herói e, por clipe, `soltar`, `dur` e `camada`. Ainda vazio, porque os gestos são gravados no passo 1.4.
- Camadas de animação (`makeCharacter`): `gesto(nome, {camada})` com peso 14. A camada `tronco` cobre `Spine` e tudo o que pende dele; as pernas seguem o clipe de baixo. Há também `pararGesto` (o `once()` de dano o chama) e `carregarGestos(url)`.
- Som (`magias/som.js`): gerado por código, com distância, volume e desligar (`vtt.somMagias`, de 0 a 1).
- Qualidade (`magias/qualidade.js`): alta, média ou leve. É automática pelo aparelho e desce um nível se o FPS ficar abaixo de 28 por 4 s; a escolha manual fica em `vtt.qualidade`. O medidor de FPS está na aba Magias da galeria e também em `window.__fps` no jogo.
- Tela de carregamento: etapa nova "Preparando as magias…", com progresso real.

**Ferramentas de prova**
- `/galeria.html?aba=magias`: personagem, magia, qualidade, câmera, lançar, repetir, câmera lenta, pausar, quadro a quadro, noite, som e FPS.
- `python3 ferramentas/prova/folha.py SAIDA.jpg 'Kaira:Fireball' ...`: folha de quadros, de frente, de lado e em 3ª pessoa.
- `python3 ferramentas/prova/telas.py`: mestre + 2 jogadores.
- `python3 ferramentas/prova/jogo_magia.py HEROI EN MAPA HORA SAIDA`: uma tela no jogo de verdade.
- `ferramentas/prova/sintaxe.sh`: confere a sintaxe dos módulos ES.

## Decisões

- **2026-12-29 (1.2):** o editor do Effekseer que vem com a skill é x86-64 e este contêiner é ARM, sem emulador. Por isso não dá para exportar os `.efkproj` (FireBall, MagicHeal…). Os 38 `.efkefc` de exemplo o motor web lê direto, e eles são usados onde ficam bons (`Light`, `ToonHit`…). A bola de fogo, a explosão, a cura e a fúria são shaders próprios em three.js (como `sopro.js` e `aura.js`). Se um dia o editor rodar (num PC x86), os `.efkproj` podem entrar sem mudar o diretor.
- **2026-12-29 (1.2):** os efeitos são desenhados depois da passada do horário, e a `NightPass` grava a profundidade da cena na tela (`gl_FragDepth`). Assim os efeitos ficam atrás de paredes e árvores (testado no muro da galeria e nas árvores do Poço da Lua), e a noite não os apaga.
- **2026-12-29 (1.2):** o corpo da explosão é opaco e pintado (mistura normal), porque de dia o fogo aditivo virava um véu branco. Só o clarão e as faíscas somam luz.
- **2026-12-29:** a régua de desempenho é chamadas de desenho + triângulos + rasterização no swiftshader, porque o FPS sem placa de vídeo não diz nada. O número real virá do medidor da aba Magias no celular.

## Pendências

- **Sincronia entre telas:** com três telas WebGL em dois núcleos sem placa de vídeo, cada quadro leva segundos, então os tempos medidos aqui não valem. A mesma origem e o mesmo destino foram confirmados nas três telas. O atraso real (alvo: até 150 ms) precisa ser medido no PC do Caio ou numa máquina com placa de vídeo.
- **Câmera de conjuração:** testada só por código. No jogo, o efeito em 3ª pessoa apareceu certo (`TERCEIRA=1`); a troca automática da 1ª para a 3ª pessoa ainda precisa ser vista no celular.
- **Revelação Celestial no meio do gesto:** o diretor ainda não chama `interromper` quando o modelo troca (passo 1.5).
- **Magia fora de combate sem área** (Curar Ferimentos, Fúria): o servidor aceita a mensagem `magia`, mas o menu fora de combate ainda só mostra magias de área (passo 1.4).

## Continuar em outro PC

1. Clonar ou atualizar: `git clone https://github.com/Caio-Santiago257/vtt3d` (ou `git fetch`), depois `git checkout magias-e-profundidade` e `git pull`.
2. Instalar: Node 22 e `npm install`.
3. Rodar: `node server.js`, depois abrir `http://IP:3000/` para os jogadores e `/mestre.html` para o mestre.
4. Ferramentas de prova (opcionais):
   - Python 3.11 ou mais novo, com `pip install playwright pillow`;
   - Chrome;
   - `bpy` 5.3.1 (`pip install bpy`) ou o Blender 5.3 para os scripts de `fontes/blender/`.
5. Fora do Git (copiar à mão só se for regravar modelos): os `.blend` e `fontes/recebidos/*.glb`. O jogo não depende deles.

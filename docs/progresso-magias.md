# Progresso: magias animadas, profundidade nos mapas e física

Ramo: `magias-e-profundidade` (sai da v46, `6523a4e`). Missão completa: `prompt-vtt-magias.md` (enviado pelo Caio em 2026-12-29).

## Situação

| Fase | Passo | Estado |
|---|---|---|
| 1 | 1.1 Diagnóstico | **feito** (2026-12-29) |
| 1 | 1.2 Fundação | próximo |
| 1 | 1.3 Personagens | a fazer |
| 1 | 1.4 Três provas (QA 1) | a fazer |
| 1 | 1.5 Assinaturas (QA 2) | a fazer |
| 2–4 | | a fazer (parada no fim de cada fase) |

**Próximo passo exato:** 1.2. Ordem planejada:
1. mensagem `magia_fx` no servidor;
2. `public/js/magias-fx.js` (diretor);
3. `public/assets/magias/catalogo.json` com o validador `ferramentas/magias/validar.mjs`;
4. camadas de animação em `makeCharacter`;
5. som;
6. câmera de conjuração;
7. aba Magias na galeria;
8. qualidade alta, média e leve.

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

## Decisões

- **2026-12-29:** a régua de desempenho é chamadas de desenho + triângulos + rasterização no swiftshader, porque o FPS sem placa de vídeo não diz nada. O número real virá do medidor da aba Magias no celular.

## Pendências

- (nenhuma ainda)

## Continuar em outro PC

1. Clonar ou atualizar: `git clone https://github.com/Caio-Santiago257/vtt3d` (ou `git fetch`), depois `git checkout magias-e-profundidade` e `git pull`.
2. Instalar: Node 22 e `npm install`.
3. Rodar: `node server.js`, depois abrir `http://IP:3000/` para os jogadores e `/mestre.html` para o mestre.
4. Ferramentas de prova (opcionais):
   - Python 3.11 ou mais novo, com `pip install playwright pillow`;
   - Chrome;
   - `bpy` 5.3.1 (`pip install bpy`) ou o Blender 5.3 para os scripts de `fontes/blender/`.
5. Fora do Git (copiar à mão só se for regravar modelos): os `.blend` e `fontes/recebidos/*.glb`. O jogo não depende deles.

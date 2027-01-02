# Progresso: magias animadas, profundidade nos mapas e física

Ramo: `magias-e-profundidade` (sai da v46, `6523a4e`). Missão completa: `prompt-vtt-magias.md` (enviado pelo Caio em 2026-12-29).

## Situação

| Fase | Passo | Estado |
|---|---|---|
| 1 | 1.1 Diagnóstico | **feito** (2026-12-29) |
| 1 | 1.2 Fundação | **feito** (2026-12-29) |
| 1 | 1.3 Personagens | **feito** (2026-12-29); o QA dele roda junto com o QA 1 |
| 1 | 1.4 Três provas (QA 1) | **encerrado** (2026-12-29, a pedido do Caio): 2,3 → 2,6 → 2,75; diferenças entre telas e regressão corrigidas, o resto ficou nas pendências |
| 1 | 1.5 Assinaturas (QA 2) | **feito** (2026-12-29): gestos, sons, pacote Effekseer nas 21 magias; QA 2 em `docs/qa/qa2.md` (21/21, 4 pendências) |
| 1 | Fim da fase 1 | etiqueta `fase-1-pronta` criada no `cc7b09f`, mas o envio dela ao GitHub foi recusado (HTTP 403 do proxy desta sessão; o ramo envia normalmente). Não tentei contornar. Clone limpo do ramo + `npm install` + servidor: ok |
| 2 | 2.1 Kaira e 2.2 Guy | **feito** (2027-01-01): 11 famílias de gestos x 2 variações por herói; visual das 158 magias B e C com a biblioteca Effekseer (`ferramentas/magias/visual_fase2.py`); validador com as 178 |
| 2 | 2.3 Revisão (QA 3) | **feito**: cor própria de cada magia para não repetir, 20 magias testadas (`docs/qa/qa3.md`), 2 pendências |
| C | Cinemáticas de assinatura (Kling) | **em andamento** (2027-01-01): 1. câmera da Bola de Fogo feita; 2. imagem-base v1 aprovada pelo Caio; 3. v1 reprovado (pediu vários planos); v2 de 6 s reprovado (quer mais movimento, ângulos e filtro JRPG); vídeo v3 **aprovado** (19h04) e ligado no jogo; o Caio pediu versão nativa 9:16 (e todas as novas em 9:16) |
| 3–4 | | a fazer (parada no fim de cada fase) |

**Ponto de parada (2026-12-29, 12h30, horário de Brasília): o Caio ficou sem internet.**

**QA 1 (passos 1.3 e 1.4): REPROVADO.** O resultado chegou depois da pausa. A média foi 2,3. Notas: reconhecimento 4, diferença 3, atuação 2, sincronia 3, regra 2, arte 2, mesa 2, desempenho 2, robustez 1, regressão 3. O relatório inteiro está em `docs/qa/qa1.md`.

O arquivo "estranho" que o QA viu aparecer (`fontes/blender/kaira_asas_4_gestos.py`) é rascunho meu do 1.5, escrito enquanto ele rodava.

**Correções do QA 1 (feitas em 2026-12-29, à tarde)**

1. **Carregamento (feito):**
   - o `effekseer.wasm` é conferido antes (HEAD); o script, o `initRuntime` e cada `.efkefc` têm prazo (`comPrazo`, em `efk.js`), e o `Magias.carregar` captura qualquer falha;
   - testado com o `.wasm` bloqueado (404): o jogo carrega em 5 s, sem Effekseer, e só registra um aviso no console.
2. **Formas (feito):**
   - a onda da Bola de Fogo para no raio da regra (antes ia a 1,25 × R);
   - a bola é escalada em 0,82, e com a deformação (até +16%) fica dentro do raio;
   - o clarão encolheu para 0,95 × R e os raios dele somem antes da borda do quadro;
   - o `FRAG_ONDA` descarta tudo com `uR` 0 e fora do círculo, o que tira o quadrado aceso;
   - a Fúria ficou sem anel no chão (só poeira e pedras), e o selo da cura ficou do tamanho dos pés do alvo (0,9 u).
3. **Luz (feito):**
   - a luz da carga da Bola de Fogo foi de 4 + 10k para 1 + 2,2k;
   - à noite, a luz da magia cai suave (curva cúbica, força até 1), sem o disco de borda dura;
   - na Fúria, a luz foi de 3,2 para 1,2, e as chamas da aura ficam nos lados da silhueta e uma sobre a cabeça, vistas de cada tela. Assim não cobrem o corpo e aparecem também de costas.
4. **Gesto (feito):**
   - corpo inteiro só quando o personagem está parado de pé (`estado()` do personagem igual a `Idle`); andando, nadando ou voando, o gesto fica no tronco;
   - a Bola de Fogo da Kaira sai da mão direita (`saida` por herói no catálogo: Kaira `mao_d`, Guy `duas_maos`);
   - a soltura é contada no tempo da própria conjuração, e não na ação do mixer, então duas conjurações seguidas não se misturam;
   - a troca de modelo no meio do gesto (Revelação) interrompe a magia que ainda não saiu;
   - um `once` de dano ou de morte também interrompe. O jogo hoje não toca `hit` em lugar nenhum: fica pronto para quando tocar;
   - os socos no peito do Ghult'ok ficaram maiores e mais longos, e o cotovelo abre para fora.
5. **Fúria e mesa (feito):**
   - o servidor manda `magia_fim` quando a área de uma magia some (antes não mandava nunca) e quando a Fúria acaba (10 minutos; uma Fúria nova troca a anterior);
   - a Fúria fica em `magiasVivas`, então quem entra no meio a recebe;
   - **não feito:** usar o `t0` para acertar uma tela atrasada (os relógios das telas não estão sincronizados).
6. **Desempenho (medido, sem regressão clara):** medi a v46 e a versão atual na mesma hora, intercaladas (rasterização no swiftshader, mediana).

   | Mapa e hora | v46 | Atual |
   |---|---|---|
   | Poço, manhã | 2,6 / 3,7 / 4,6 ms | 7,3 / 4,7 / 5,6 / 4,0 / 6,1 ms |
   | Navio, noite | 3,5 / 3,7 ms | 4,9 / 3,9 ms |

   - Tirar a máscara (6,0 / 4,6 / 6,1) ou o `gl_FragDepth` (10,8 / 4,5 / 9,4) não melhorou. O ruído desta máquina é de ±50%, então não dá para atribuir a diferença a nenhuma das duas.
   - Chamadas de desenho: +5 no poço. Download do poço: 15,4 → 20,5 MB (os heróis ficaram com relevo, máscara e gestos).
   - O número real precisa vir do celular (medidor na aba Magias).
7. **Kaira com asas:** não refeita. Precisa reduzir o modelo original de 5,4 milhões de triângulos, e isso não cabe nos 8 GB daqui (dá para fazer no Blender do Caio).
8. **Miúdos:**
   - a linha morta de `common.js` `play()` saiu;
   - a seção "Pendências" foi atualizada;
   - o `diagnostico.py` aceita `MAPAS=poco-da-lua:manha,...`;
   - a "Chama do Altar" do Guy ainda tem o efeito da Bola de Fogo da Kaira (fica para a fase 2);
   - o `telas.py` com Fúria ficou como estava.

**Testes depois das correções:** passaram validador, sintaxe, `ws_magia.mjs` e `personagens.py`. Pela tela, a Fúria do Ghult'ok fora de combate deu `magia_fx`, o gesto e a aura, sem erro no console. As folhas (`docs/capturas/1.4/qa1_*.jpg`) mostram: sem quadrado no impacto, a Kaira sem estourar, a aura visível de costas e os socos legíveis.

**1ª repetição do QA 1 (commit `67230dc`): REPROVADA (média 2,6).** Relatório em `docs/qa/qa1_repeticao1.md`.

**Correções da 1ª repetição**
- **Fúria na troca de mapa** (diferença entre telas): o diretor guarda as magias que duram e acompanham uma pessoa (`pessoais()`) e as recria depois do `limpar()` do mapa novo, sem repetir o que vier no `init`. Vale no jogador e no mestre.
  - Testado pela tela: Fúria no poço, troca para o navio, e ela continua `permanecer`, sem erro.
  - Quem entra no meio recebe o tempo que falta (`ate` do servidor, com `session.agora()`).
- **Revelação:** o diretor usa o modelo que aparece (`form.char`) e marca `voando` por `form.state` (`asas` ou `subindo`). Assim a troca de modelo no meio do gesto interrompe a magia, e o `voando` funciona no jogo, não só na galeria.
- **`t0`:** a tela que recebe atrasada adianta a magia pelo relógio do servidor (`session.agora()` e `clockOff`, que já existiam), até a soltura.
- **Luz na soltura:**
  - a luz do projétil cresce ao se afastar da mão (22 só a 4 u);
  - no Guy, a bola na mão e o projétil ficam a 0,55 do tamanho (`ESCALA_HEROI`);
  - o rastro ficou mais longo, com borda macia;
  - a bola da explosão sobe no máximo 0,12 × R.
- **Socos no peito:** os ângulos saíram de uma busca no rig. O punho fica a 2 cm de um ponto 30 cm à frente do `Spine2`, na frente da capa.
- **Desempenho:**
  - o Effekseer só desenha quando há efeito no ar;
  - fiz uma bisseção no poço de manhã, com v46, 1.2, 1.3 e atual, em servidores separados e intercalados. Resultado (mediana, ms): v46 3,7 e 3,2; 1.2 3,4 e 3,0; 1.3 3,5 e 5,0; atual 5,6 e 3,8. O ruído é da mesma ordem que a diferença;
  - o número de triângulos muda de servidor para servidor (219 mil contra 282 mil), porque os jogadores que ficaram dos testes entram na cena. Comparações entre servidores diferentes não valem;
  - **orçamento** (no swiftshader, contra a v46 na mesma hora): rasterização mediana até 1,5 vez a v46, chamadas de desenho até +10% parado, download até +35% por mapa. O número que vale é o do celular.

**2ª repetição do QA 1 (commit `4d598f7`): REPROVADA (2,75).** Relatório em `docs/qa/qa1_repeticao2.md`. As 2 repetições que a missão permite acabaram. Mesmo assim, corrigi o que não tem discussão (diferença entre telas e regressão) e anotei o resto.

**Depois da 2ª repetição**
- **`ate` antes do envio:** todas as telas contam o mesmo tempo da Fúria, também depois da troca de mapa.
- **Fim que chega antes da hora:** o diretor guarda os ids encerrados. Uma permanência que ainda não começou não começa mais, e uma mensagem que chega depois do fim é ignorada. Assim, duas Fúrias seguidas dão uma aura só em todas as telas.
- **Interromper não apaga mais a magia:** na troca de modelo (Revelação) ou no dano, o gesto para e a magia sai na hora, de onde a mão estiver. O resultado é o mesmo em todas as telas, porque o servidor já aceitou a magia.
- **Desempenho, causa achada:** fiz uma bisseção com o `data/` limpo, em servidores separados e intercalados. Só ter o contexto do Effekseer no WebGL dobrava a rasterização, mesmo sem efeito nenhum no ar.

  | Medida (ms) | Valores |
  |---|---|
  | v46 | 2,1 a 2,8 |
  | Com o contexto | 4,5 a 6,0 |
  | Sem o contexto | 2,7 a 3,7 |
  | Sem o `update` dele | continuou alto (o custo é do contexto) |

  O Effekseer ficou **desligado por padrão** (liga com `localStorage vtt.efk = '1'`). Medição final, intercalada com a v46 (mediana em ms):

  | Mapa e hora | Atual | v46 |
  |---|---|---|
  | Poço, manhã | 2,1 / 2,5 / 3,3 | 2,0 / 4,3 / 2,3 |
  | Navio, noite | 2,9 / 4,1 / 3,4 | 3,4 / 3,7 / 3,2 |

  Ficou dentro do orçamento. O download do poço é 16,7 MB, contra 15,4 na v46.
- **Aura da Fúria:** esmaece quando a câmera está colada no Ghult'ok.
- **Rastro da Bola de Fogo:** quase o dobro da largura.
- **Testes:** passaram o validador, `personagens.py` e `ws_magia.mjs`. A Fúria continua viva depois da troca de mapa.

**Pendências do QA 1** (ficam registradas e não travam o 1.5):
- trava de cerca de 2 s na primeira conjuração (pré-compilar os materiais dos efeitos na tela de carregamento);
- os socos no peito se leem pouco de longe;
- a vista de cima do mestre mostra pouco da Fúria;
- o rosto da Kaira com asas;
- a "Chama do Altar" do Guy tem o efeito da Bola de Fogo da Kaira;
- a sincronia real entre telas, com a meta de 150 ms, não foi medida aqui.

**Direção nova do Caio (2026-12-29, 16h):** ele vai mandar os efeitos do Effekseer já exportados, inclusive a Bola de Fogo que aprovou no celular. Esses efeitos passam a ser a base visual das magias, e o three.js fica como complemento.
- **Efeitos do 1.5:** só depois de os arquivos chegarem.
- **Gestos e sons do 1.5:** podem seguir.
- **Problema a resolver quando os arquivos chegarem:** o contexto do Effekseer dobra a rasterização.
- **Plano:**
  1. criar o contexto só quando a primeira magia com Effekseer chegar, com o motor (script e wasm) já baixado na tela de carregamento;
  2. medir se o custo vem do `initRuntime` ou do `createContext`/`init`;
  3. soltar o contexto (`releaseContext`) quando não houver efeito no ar por alguns segundos;
  4. medir de novo contra a v46.

**Próximo passo exato:** gestos e sons do 1.5.
1. Levar os gestos de `fontes/rascunhos_1.5/gestos_15.py` para `fontes/blender/gestos.py`, gravar e conferir na galeria.
2. Rodar `fontes/blender/kaira_asas_4_gestos.py` (gestos da Kaira com asas) e carregar os gestos no modelo com asas.
3. Gestos de quem está nadando.
4. Sons de `fontes/rascunhos_1.5/som_15.js` em `public/js/magias/som.js`.
5. Catálogo com os gestos e os sons, mas os efeitos novos esperam os arquivos do Effekseer.

**Rascunhos do 1.5** (feitos enquanto o QA rodava; nada disso está ligado ao jogo nem foi testado):
- `fontes/rascunhos_1.5/gestos_15.py`: os gestos que faltam da Kaira (sopro, mãos flamejantes, relâmpago, mísseis, raio de gelo, tempestade de gelo, padrão hipnótico, muralha de fogo, porta/piscar) e do Guy (palavra curativa, chama sagrada, raio guia, bênção, guardiões, arma espiritual, coluna de chamas, revivificar). Eles entram em `fontes/blender/gestos.py`.
- `fontes/rascunhos_1.5/efeitos_15.js`: efeitos novos (cone, linha de relâmpago, dardos, feixe, granizo, trama, muralha, fenda, selo, coluna de luz e de fogo, fios, espíritos, arma de luz, convergir). Eles entram em `public/js/magias/efeitos.js`.
  - Para isso, o diretor precisa passar `area`, `de` e `alvos` para o impacto, e a permanência precisa ganhar a opção de lugar (área, alvo ou a própria pessoa).
- `fontes/rascunhos_1.5/som_15.js`: receitas de som novas, para `public/js/magias/som.js`.
- `fontes/blender/kaira_asas_4_gestos.py`: gestos da Kaira com asas (`asas_projetar`, `asas_varrer`, `asas_erguer`), gravados sobre o esqueleto do próprio GLB.
  - O teste de ida e volta deu os 46 nós iguais.
  - O script ainda **não foi rodado**: quando rodar, ele grava `char_kaira_asas_gestos.glb` e `gestos.json`.
- Ainda faltam no 1.5:
  - gestos de quem está nadando (forçar a camada tronco quando o clipe atual for de nado);
  - interromper o gesto na troca da Revelação Celestial;
  - melhorar os efeitos da Revelação Celestial;
  - catálogo das assinaturas restantes;
  - o QA 2.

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

## 1.3 Personagens (feito)

Foram usadas as skills de Blender character-artist, rigging e animation (as diretrizes), mais o bpy 5.3.1 deste contêiner. O Blender do Caio está conectado, mas não foi usado nesta etapa: o arquivo aberto lá não foi tocado.

**Malha e pesos**
- **Ghult'ok:** a mão e a braçadeira esquerdas "quebradas" eram pesos. O lado de fora da braçadeira ficava longe do osso e ia para a cintura, as fivelas soltas ficavam meio no braço, meio no tronco, e o pelo da cintura junto ao punho ia para a mão. Assim, quando o braço subia, a braçadeira rasgava.
  - Agora `corrigir_bracos()` decide por peça solta (ilha da malha): 355 vértices trocaram de parte.
  - No soco, a braçadeira e o punho ficam inteiros (`docs/capturas/1.3/ghultok_braco_esquerdo_no_soco.jpg`, v46 em cima e 1.3 embaixo).
- **Kaira:** as normais ficaram lisas na saia, nas mangas e nas pernas, e as costuras da UV foram unidas, o que tira o facetado e as emendas duras. A malha não mudou.
- **Guy e Ghult'ok:** só as costuras da UV foram unidas.

**Textura** (`fontes/blender/acabamento.py`, chamado no script de cada herói)
- **Relevo (normal map, 1024 px):** é pintado a partir do brilho da textura de 4096 px, porque não há malha de alta resolução.
  - A força muda por material: couro e pelo marcam mais, a pele quase nada.
  - O Cycles grava o relevo pelo nó Bump, então as milhares de ilhas da UV do Meshy não deixam emenda.
- **Sombra de contato:** um bake de AO na própria malha, multiplicado de leve na cor (o cabelo recebe menos, para as mechas não virarem manchas).
- **Máscara de material (1024 px, no lugar de metallicRoughness):** R guarda a pele, G a aspereza e B o metal.
  - O jogo só lê a máscara nos materiais com a propriedade `mascara` (os três heróis), em `gfx.js` `addMascara`.
  - O metal ganha um brilho curto, o cabelo um brilho largo e fraco, e a pele um calor leve na borda.
- **Cor:**
  - Ghult'ok: os escuros e os meios-tons da pele e do couro subiram, um pouco mais no rosto.
  - Kaira: a pele amarelada das pernas e das mãos foi para o tom do rosto, e o véu amarelado foi para o rosa do vestido. O dourado ficou.
  - Guy: a íris ganhou cor e contraste.
- **Kaira com asas (`fontes/blender/kaira_asas_3_cor.py`):** pele, cabelo e vestido foram puxados para as cores da Kaira normal. A pele estava pálida e esverdeada, o cabelo desbotado.
  - O `.blend` reduzido da etapa 1 não está aqui, e reduzir os 5,4 milhões de triângulos estourou a memória deste contêiner (8 GB).
  - Por isso só a imagem de cor foi trocada dentro do GLB. Malha, ossos, pesos e animações ficam idênticos (o teste confere), e o arquivo não cresceu (JPEG com qualidade 72).

**Animações de base**
- **Kaira `attack` (novo):** um giro de dança que termina num golpe de palma. O quadril gira antes do ombro, e cabelo, mangas e saia chegam atrasados.
- **Ghult'ok:**
  - `attack` continua sendo o soco cruzado da esquerda;
  - `attack2` é um gancho da direita, saindo de baixo da capa;
  - `attack3` é agarrar e dar cabeçada;
  - `attack_furia` são os dois punhos acima da cabeça, descendo com tudo, afundando a base e parando seco.
  - O servidor manda o número do golpe (`golpe`) e se ele declarou Fúria neste combate (`furia`). São só para a animação e não mudam regra. Todas as telas escolhem o mesmo clipe (`golpeDe` em `common.js`).
- **Pé escorregando:** os heróis andam a 4,2 u/s, mas o passo dos clipes de andar era de 2,4 u/s (Kaira), 1,7 (Guy) e 2,6 (Ghult'ok). O pé deslizava quase o dobro.
  - Agora cada GLB grava a velocidade do pé de apoio (`passo` nos extras do esqueleto).
  - O jogo mede a velocidade real do boneco, escolhe o clipe mais perto (andar ou correr) e acerta o ritmo entre 0,65 e 1,5. Na velocidade cheia, os três usam a corrida.
  - Quem não tem `passo` (monstros, NPCs, Luna, kit antigo) não muda.
- **Gesto da magia de quem joga:** a tela de quem joga não toca mais o `cast` genérico por cima do gesto (`!e.fx` no `clog`).

**Medidas** (`python3 ferramentas/prova/personagens.py`, que compara com a v46 no Git)

| Personagem | Triângulos | Arquivo | Altura | Clipes novos |
|---|---|---|---|---|
| Kaira | 12.448 (igual) | 1,94 → 2,64 MB (+36%) | 1,80 m (igual) | `attack` |
| Guy | 13.176 (igual) | 2,02 → 2,58 MB (+28%) | 1,00 m (igual) | — |
| Ghult'ok | 23.647 (igual) | 3,01 → 4,12 MB (+37%) | 2,10 m (igual) | `attack2`, `attack3`, `attack_furia` |
| Kaira com asas | 60.000 (igual) | 4,59 → 4,58 MB | 2,14 m (igual) | — |

- O teste também confere: ossos e hierarquia iguais, sockets, clipes antigos, normal map, máscara, `passo`, e se o pé escorrega na velocidade de andar.
- No jogo (`python3 ferramentas/prova/passo_jogo.py HEROI`), nos três heróis: o clipe e o ritmo seguem a velocidade medida (Kaira `walk` 0,96, Guy `run` 0,75, Ghult'ok `walk` 0,90, a 2,5 u/s no swiftshader), sem erro no console.
- Antes e depois em `docs/capturas/1.3/` (v46 em cima, 1.3 embaixo): `antes_depois_*.jpg`, `golpes_ghultok.jpg`, `golpe_kaira.jpg` e `kaira_asas_rosto_blender.jpg` (normal, asas v46, asas 1.3).

**Não feito no 1.3** (fica para o QA 1 apontar):
- revisão de `hit`, `death`, `swim` e `swim_idle`, de tecido atravessando a perna e da volta brusca;
- as mãos da Kaira ainda puxam um pouco para o amarelo;
- os retratos são a arte desenhada pelo Caio (`assets/retratos`), não fotos do modelo, então não foram refeitos.

## 1.4 Três provas (feito, QA 1 a seguir)

**Gestos** (`fontes/blender/gestos.py`, chamado pelo script de cada herói depois de exportar o modelo)
- Cada herói tem o seu `char_<herói>_gestos.glb`, só com esqueleto e animação, sem os canais que não mudam: Kaira 90 KB, Guy 60 KB, Ghult'ok 48 KB.
- O tempo da soltura, a duração e a camada de cada gesto ficam em `gestos.json`. A soltura fica entre 45% e 65% do clipe, e o script recusa fora disso.

| Gesto | Duração | Soltura | Camada | O que faz |
|---|---|---|---|---|
| `kaira_bola_de_fogo` | 1,8 s | 0,99 s (55%) | corpo | Junta as mãos no quadril direito, o fogo cresce entre as palmas e o tronco enrola. Depois o quadril desenrola, o ombro e a mão vêm atrás, e o braço direito arremessa por cima com meio passo à frente. Cabelo, mangas e saia chegam atrasados. |
| `guy_curar_ferimentos` | 1,2 s | 0,6 s (50%) | tronco | Mão no peito e cabeça baixa, depois a palma firme até o alvo. |
| `guy_chama_do_altar` | 1,67 s | 0,9 s (54%) | tronco | Bola de Fogo do Guy (domínio): ergue as duas mãos juntas, arqueia e olha para cima, desce os braços à frente de uma vez. |
| `ghultok_furia` | 1,6 s | 0,8 s (50%) | corpo | Dois socos no peito (direita, esquerda), afunda a base e segura, depois urra com os braços abertos em V e a cabeça para trás. Treme no urro e para seco. |

**Efeitos**
- **Bola de Fogo:**
  - o rastro deixou de somar luz (de dia virava um risco branco no céu) e agora é pintado: fumaça na cauda, brasa no meio, cabeça amarela;
  - a cúpula ganhou variação por dentro: bolsões claros, línguas de fogo e fuligem que cresce enquanto esfria, com o ruído preso à bola e não à tela.
- **Curar Ferimentos:** as luzes baixaram. Perto do corpo, a luz estourava o Guy e o alvo em dourado.
- **Fúria:**
  - a luz vermelha baixou de 10 para 3,2, porque pintava o corpo inteiro de laranja;
  - as chamas da aura foram para trás do corpo (do ponto de vista de cada tela), então o corpo tapa o meio e a aura aparece em volta da silhueta.

**Fora de combate**
- O menu de magia passou a listar também as magias sem área. Ao escolher uma, aparece a lista de quem está perto, do mais perto ao mais longe. Quem está fora do alcance aparece apagado.
- O espaço de magia é gasto como na área fora de combate.
- O Ghult'ok ganhou a opção Fúria nesse menu.
- Testado pela tela: o Guy lança Curar Ferimentos em si mesmo, chega a `magia_fx` e o gesto toca. O Ghult'ok usa a Fúria e o gesto toca. Nenhum erro no console.

**Kaira com asas:** o gesto `asas_projetar` fica para o 1.5. Até lá, o catálogo não o cita, e com asas a Bola de Fogo sai sem gesto próprio.

**Galeria:** vista nova `perto` (de frente, mais perto) na aba Magias e na folha (`VISTAS=perto`).

**Folhas** em `docs/capturas/1.4/`:
- `folha_kaira_bola_de_fogo.jpg` e `folha_kaira_bola_de_fogo_impacto.jpg`;
- `folha_guy_curar_ferimentos.jpg`, a 1,5 m, que é o alcance de toque;
- `folha_ghultok_furia.jpg` e `folha_ghultok_furia_inteira.jpg`.

**Testes**
- Passaram: validador, `ws_magia.mjs`, `personagens.py` e o de sintaxe.
- Várias telas (`telas.py`, mestre + Kaira + Guy, Poço da Lua à noite): a mesma origem e o mesmo destino nas três. Os tempos não valem aqui (cada quadro leva segundos), e as capturas dessa folha saem antes do efeito aparecer.

## 1.5 Assinaturas (em andamento)

**Pedido do Caio (2026-12-29, 16h02):** não começar os efeitos do 1.5. Ele vai mandar os efeitos do Effekseer já exportados (inclusive a bola de fogo aprovada no celular). Eles serão a base visual das magias; o three.js fica como complemento. Gestos e sons podiam seguir.

**Gestos (feito)** — `fontes/blender/gestos.py`, gravados pelos scripts de cada herói:

| Herói | Gestos novos | Magias |
|---|---|---|
| Kaira | `kaira_sopro`, `kaira_maos_flamejantes`, `kaira_relampago`, `kaira_misseis`, `kaira_raio_gelo`, `kaira_tempestade_gelo`, `kaira_padrao`, `kaira_muralha_fogo`, `kaira_porta` | Dragon's Breath, Burning Hands, Lightning Bolt, Magic Missile, Ray of Frost, Ice Storm, Hypnotic Pattern, Wall of Fire, Dimension Door e Blink |
| Kaira com asas | `asas_projetar`, `asas_varrer`, `asas_erguer` (`char_kaira_asas_gestos.glb`, 111 KB, feito no esqueleto do próprio GLB) | as mesmas, menos Dimension Door e Blink (usam o gesto de tronco); a Bola de Fogo voando agora usa `asas_projetar` |
| Guy | `guy_palavra_curativa`, `guy_chama_sagrada`, `guy_raio_guia`, `guy_bencao`, `guy_guardioes`, `guy_arma_espiritual`, `guy_coluna_chamas`, `guy_revivificar` | Healing Word, Sacred Flame, Guiding Bolt, Bless, Spirit Guardians, Spiritual Weapon, Flame Strike, Revivify |

- A soltura de todos ficou entre 45% e 65% do clipe (o script recusa fora disso).
- O catálogo (`GESTOS_15` em `gerar_catalogo.py`) dá a cada uma dessas 18 magias o gesto, o ponto de saída (mão direita, esquerda, as duas ou a cabeça) e o som. O efeito delas continua o de reserva, marcado `fase: 1.5-efeito`, até chegarem os do Caio.
- Com asas, o diretor (`escolherGesto`) usa a tabela `Kaira_Asas` quando ela está voando.
- **Nadando:** decisão minha — a magia usa o próprio gesto só no tronco (a camada `tronco` já vale para qualquer estado que não seja `Idle`). Não há gesto de nado separado.
- Folhas de quadros (vista `perto`, de frente) em `docs/capturas/1.5/gestos_kaira.jpg` e `gestos_guy.jpg`. Olhei os quadros: as poses saem certas e nenhum eixo ficou invertido. **Não conferido:** como os gestos leem de longe e de lado, e os gestos com asas no jogo (só no teste de personagens).
- A luz do efeito de reserva estourava a Kaira em branco nas magias de cone e linha: baixei de 30 para 5 e limitei o anel a 3 u em cones e linhas. É só a reserva; sai quando entrarem os efeitos do Caio.

**Sons (feito)** — receitas novas em `public/js/magias/som.js`, sintetizadas como as do 1.4 (sem arquivos): trovão, gelo, granizo, sopro elemental, muralha, fenda, dardo, trama, sino de luz, coluna de luz, coluna de fogo, espíritos, arma de luz e revivificar. **Não ouvidas aqui** (o contêiner não tem som); só conferi que tocam sem erro.

**Testes:** validador, sintaxe, `ws_magia.mjs` e `personagens.py` passaram; a folha rodou sem erro no console.

**Próximo:** quando chegarem os `.efkefc` do Caio:
1. criar o contexto do Effekseer só na primeira magia (com o script e o `.wasm` já baixados), porque o contexto ligado o tempo todo dobrava a rasterização (ver QA 1, 2ª repetição);
2. medir `initRuntime` contra `createContext`, e soltar o contexto quando não houver efeito vivo;
3. ligar os efeitos dele como base, com o three.js de complemento (luz, onda, marca no chão), e medir de novo contra a v46;
4. depois, QA 2.

## Pacote Effekseer do Caio (2026-12-29, 16h33)

**Regras novas de teste (substituem as do prompt):** eu mesmo faço todos os testes, inclusive o QA 2; só o que mudou, em grupos de magias, sem repetir medições; porcentagem a cada grupo; refazer no máximo uma vez, e se não ficar bom, a melhor versão fica e vira pendência; se travar o jogo ou quebrar regra, volta para a versão que funcionava. Commit e envio ao fim de cada grupo.

**Instalação**
- `public/assets/magias/efk/vtt/` (118 efeitos, 8,9 MB), `catalogo-efk.json`, `public/js/magias/efk-receitas.js` e `fontes/effekseer/` copiados; o `integracao.patch` teve 2 conflitos com o que veio depois do `4d598f7` (magia já encerrada, anel da reserva) e foi juntado à mão, mantendo os dois lados.
- O Effekseer volta a ser ligado por padrão. Desliga sozinho na qualidade leve ou se o wasm falhar; `localStorage vtt.efk = '0'` desliga para teste. Sem ele, cada parte usa a `reserva` three.js da receita.
- **Desempenho (medido, mesma página, contexto ligado e solto em seguida, Poço manhã):** 3,7/3,0 · 3,5/3,6 · 5,0/3,9 ms, sem diferença. O que a 2ª repetição do QA 1 viu (2x) não se repete com o `renderer.resetState()` logo depois de criar o contexto. Criar o contexto só na primeira magia levava 6–12 s aqui, e a primeira magia sairia diferente em cada tela; por isso ele nasce na tela de carregamento. Download do Poço: 20,7 → 25,1 MB (os arquivos das 21 magias).
- O validador mescla o `catalogo-efk.json` como o jogo, aceita `efk_*`, confere os arquivos da lista, a `reserva` e o `junto`.
- O gerador do catálogo tirou o espaço do fim das cores (`"#ff9ae6 "` virava branco no three.js) e não marca mais como pendentes as 21 magias com visual do Effekseer.
- Piscar: o efeito sai em quem conjura (`em: origem`).


- **2026-12-29 (1.2):** o editor do Effekseer que vem com a skill é x86-64 e este contêiner é ARM, sem emulador. Por isso não dá para exportar os `.efkproj` (FireBall, MagicHeal…). Os 38 `.efkefc` de exemplo o motor web lê direto, e eles são usados onde ficam bons (`Light`, `ToonHit`…). A bola de fogo, a explosão, a cura e a fúria são shaders próprios em three.js (como `sopro.js` e `aura.js`). Se um dia o editor rodar (num PC x86), os `.efkproj` podem entrar sem mudar o diretor.
- **2026-12-29 (1.2):** os efeitos são desenhados depois da passada do horário, e a `NightPass` grava a profundidade da cena na tela (`gl_FragDepth`). Assim os efeitos ficam atrás de paredes e árvores (testado no muro da galeria e nas árvores do Poço da Lua), e a noite não os apaga.
- **2026-12-29 (1.2):** o corpo da explosão é opaco e pintado (mistura normal), porque de dia o fogo aditivo virava um véu branco. Só o clarão e as faíscas somam luz.
- **2026-12-29 (1.3):** o relevo é pintado da textura, e não esculpido, porque os GLB do Meshy são as mesmas malhas do jogo. O Cycles grava pelo Bump, sem emendas.
- **2026-12-29 (1.3):** a Kaira com asas teve só a textura trocada, sem reexportar. A redução dos 5,4 milhões de triângulos não cabe na memória daqui, e trocar só a imagem garante que malha e animações não mudam.
- **2026-12-29:** a régua de desempenho é chamadas de desenho + triângulos + rasterização no swiftshader, porque o FPS sem placa de vídeo não diz nada. O número real virá do medidor da aba Magias no celular.

## Cinemáticas de assinatura (pedido do Caio, 2027-01-01)

Regra acima de tudo: nenhum vídeo entra no jogo, no GitHub ou num .zip sem o Caio dizer claramente que aquele vídeo está aprovado. Vídeos e imagens ficam fora do repositório (`/home/claude/cinematicas/`) até lá.

**1. Câmera da magia (Bola de Fogo), sem vídeo — feito**
- `Magias.poseCamera()` (magias-fx.js) diz para onde olhar em cada fase da magia com `camera` no catálogo: atrás da mão na preparação; atrás do projétil no voo (mesma curva e duração do `efk_projetil`); aberta na explosão, segurando ~1,1 s.
- `aplicarCamMagia()` (jogador.js), em quem conjura e em quem assiste: entra em 0,35 s, volta em 0,6 s para a câmera e a direção de cada um. Não mexe no personagem (testado: posição igual antes e depois).
- Não atravessa: parede (só quando o raio passa na altura dela), chão, mar (superfície, como a área) e teto do navio. Na explosão testa 6 posições candidatas contra o cenário (árvores, casco) e fica com a primeira livre; se nenhuma for, a que fica mais longe.
- Desliga com `localStorage vtt.camMagia = '0'` e com redução de movimento.
- **Testado** (câmera lenta de teste `__magias.lento`, gravação da câmera a cada quadro): Navio à noite e Poço de manhã, sem erro no console. No Poço, a explosão é vista de cima, por entre as copas; ainda aparecem folhas na frente.
- **Pendente:** os nomes dos outros jogadores perto de quem conjura podem cobrir o primeiro plano (no teste, eram jogadores velhos parados no mesmo lugar).

**2. Imagem-base da Bola de Fogo (Kling Image 4.0, imagem para imagem, 2K, 16:9)**
- Referências: capturas do modelo do jogo (corpo `docs/capturas/v46/heroi_Kaira.jpg` e rosto `close_Kaira_rosto.jpg`, recortadas); o Caio não anexou folha conceitual.
- v1 (tarefa `AUKvXazW…`): 2 créditos. A Kaira saiu fiel e centrada, mas a bola de fogo ficou na esquerda e sai do corte em pé. Arquivos fora do Git, em `/home/claude/cinematicas/bola_de_fogo/`.

- O Caio aprovou a imagem v1 (2027-01-01 18h30: "gostei do v1, siga com ele").

**3. Vídeo da Bola de Fogo (Kling 4.5 Preview, imagem para vídeo, 480p, 4 s, 16:9, primeiro quadro = imagem v1)**
- Tarefa `AUv_yDZF…`: 16 créditos. Original 848x480, 24 qps, 3,3 MB, com faixa de som gerada pelo Kling.
- Para o jogo: sem som, H.264 main, faststart. Deitado 848x480 = 1,4 MB (SSIM 0,986 contra o original); em pé 270x480 (recorte central) = 0,5 MB. Na versão em pé, a bola de fogo só entra no quadro a partir de ~1,5 s.
- **Fora do jogo e do Git até o Caio aprovar** (`/home/claude/cinematicas/bola_de_fogo/`). O rascunho pode virar 1080p até 15/01/2027, mas o Caio pediu para não converter.

- v1 reprovado pelo Caio: pediu vários planos em direções diferentes (aproximação com encantamento, círculos arcanos, disparos com impacto) e 6 s.
- v2 (tarefa `Aal8Fz0Y…`, 6 s, 480p): 24 créditos. Planos: de frente (olhos acendem, encantamento) → de baixo (círculos arcanos dourados) → perfil/costas (arremesso, faíscas) → de frente (a bola vem na câmera, fogo e clarão branco no fim). Jogo: deitado 2,5 MB (SSIM 0,985), em pé 0,9 MB; no plano do arremesso, a versão em pé mostra mais o braço e o fogo que a Kaira. Fica mais longo que os 3–4 s do plano original, a pedido do Caio.

- v2 reprovado: o Caio quer ângulos diferentes, mais movimento nas mãos (controlar a bola com maestria), mais dinamismo e um filtro bem JRPG. Pediu uma imagem-base nova e que eu recomende a duração.
- Imagem-base v2 (tarefa `AT3FaLpd…`, 2 créditos): anime cel, contraste e brilho fortes, dois fogos orbitando em fitas de chama, círculo arcano atrás. No corte em pé, as bolas ficam fora do quadro (só a fita de fogo passa embaixo).

- Imagem-base v2 aprovada pelo Caio, com a duração recomendada de 8 s ("faça em 8 segundos como você falou").
- v3 (tarefa `ASpeV9o8…`, 8 s, 480p): 32 créditos. Planos: giro conduzindo as fitas de fogo → close das mãos passando a bola e desenhando no ar → órbita, três esferas que se fundem → vista de cima com três círculos arcanos → por cima do ombro, arremesso, e de frente, a bola na câmera e tela de fogo. Jogo: x264 CRF 22 (o CRF 19 dava 4,5 MB sem diferença visível): deitado 3,2 MB (SSIM 0,975, quadro a quadro sem diferença visível), em pé 1,1 MB.
- Total da Bola de Fogo até aqui: 76 créditos (imagens 4, vídeos 16 + 24 + 32).

- **v3 aprovado pelo Caio** (2027-01-01 19h04: "esse vídeo tá aprovado"). Ele pediu também uma versão voando e, depois, que todas as novas sejam nativas em 9:16 (inclusive uma da Bola de Fogo).

**4. Integração no jogo (vídeo aprovado)**
- `public/assets/cinematicas/cinematicas.json` lista só os aprovados (`"Kaira:Fireball"` → `bola_de_fogo.mp4`, 8,04 s). O arquivo é o `bola_de_fogo_deitado.mp4` aprovado, sem mudança (mesmo conteúdo, conferido com `cmp`).
- Servidor (`cinematica()` em server.js): decide e manda `cine` em `magia_fx`; só a primeira vez por combate (fora de combate, a primeira da cena; a cena recomeça no início e no fim de cada combate); `soEmCombate` para Curar Ferimentos; `t0` soma a duração do vídeo, para a espera não contar como atraso; o mestre liga/desliga (`cine_liga`, botão "Cinemáticas" na aba Mesa); novas telas recebem o estado no `init`.
- Servidor de arquivos: `.mp4` com `video/mp4` e pedidos por partes (Range → 206), que o Safari do iPhone exige; `.wasm` com `application/wasm`.
- `public/js/cinematica.js`: pré-carrega só os vídeos dos heróis na mesa (e de quem entrar depois); toca mudo com `playsinline` (toca sozinho no iPhone e no Android), botão "Pular", clarão branco no fim; se não carregar em 0,7 s ou o navegador recusar, a magia segue sem ele; desliga com `localStorage vtt.cine = '0'` e com redução de movimento; durante o vídeo a cena 3D não é desenhada (jogador e mestre).
- Diretor (`receber`): com `cine`, toca o vídeo e só depois começa gesto, projétil, som, impacto e a câmera da magia; quem entra no meio não vê o vídeo.
- **Testado** (Chrome for Testing com H.264, mestre + Kaira + Guy, Poço): o vídeo pré-carregou nas três telas, tocou inteiro (8,04 s) nas três, e a magia começou no mesmo instante em que o vídeo acabou; a 2ª Bola de Fogo na mesma cena veio sem vídeo; sem erro no console. As telas começaram o vídeo 0,8 s e 1,3 s uma depois da outra: é a fila de mensagens de três navegadores no swiftshader dividindo a mesma CPU; não dá para medir aqui o atraso real entre celulares.

**Versão nativa 9:16 (pedido do Caio, 19h09: "todas as novas devem ser assim")**
- Imagem-base 9:16 da Bola de Fogo (tarefa `AWxBgQQB…`, 2 créditos, saldo 2748 → 2746): mesmo estilo da v2, Kaira de corpo quase inteiro, duas bolas orbitando perto da cabeça, fitas de fogo subindo em espiral. **Aguardando a aprovação do Caio.**
- Plano no jogo: tela em pé toca o 9:16; tela deitada (mestre no PC, celular deitado) continua com o 16:9 aprovado.
- O Caio aprovou a imagem 9:16 ("Sim, jogue duro", 19h41). Vídeo 9:16 (tarefa `Acg2WcHL…`, 8 s, 32 créditos): mesma direção do v3; jogo 480x848, 3,9 MB (SSIM 0,972). **Aguardando a aprovação do Caio.**
- **Voando:** imagem-base 9:16 com asas (tarefa `AZMu7fsj…`, 2 créditos; referência `docs/capturas/v46/heroi_Kaira_Asas.jpg`), aprovada pelo Caio ("Perfeito. Tá ótimo, agora faça dela voando", 19h47), que pediu acrobacias no voo. Vídeo (tarefa `AVCMD1Rp…`, 8 s, 32 créditos): parafuso subindo, looping de costas, mergulho, círculos arcanos, arremesso para baixo e quadro de impacto branco e preto no fim; jogo 480x848, 4,0 MB. **Aguardando a aprovação do Caio.** Saldo 2680.
- **20h33, o Caio:** só colocar no jogo quando todos os vídeos de cada personagem estiverem feitos. A Bola de Fogo 16:9 saiu do `cinematicas.json` (o arquivo aprovado fica guardado em `public/assets/cinematicas/`, sem tocar); os dois 9:16 continuam fora, esperando a vez da Kaira. Próximo: Revelação Celestial.
- Código pronto para as versões (`arquivos` no cinematicas.json: deitado, em_pe, voando_deitado, voando_em_pe): a tela escolhe pela orientação e pelo voo de quem conjura; só entram no manifesto os aprovados.

**Revelação Celestial (Kaira, as asas nascendo)**
- Imagem-base 9:16 v1 (tarefa `Aerj5SCj…`, 2 créditos, saldo 2680 → 2678): Kaira flutuando de olhos fechados, braços abertos, coluna de luz dourada, penas de luz girando, asas translúcidas começando a aparecer, auréola de estrelas, selo celestial branco-dourado aos pés, céu índigo. Caio pediu que a revelação comece sem asas (as asas e a auréola nascem no vídeo).
- Imagem-base 9:16 v2 (tarefa `AdjwWcf3…`, 2 créditos, saldo 2678 → 2676): a mesma cena, sem asas e sem auréola. Aprovada pelo Caio às 20:43.
- Vídeo 9:16 v1 (Kling 4.5, 480p, 8 s, tarefa `ATu-aLNf…`, 32 créditos, saldo 2676 → 2644): cinco planos (luz crescendo, close nos olhos dourados, asas rompendo vistas de trás, auréola se formando com o corpo brilhando, de frente com sorriso confiante chamando para a luta, clarão no fim). Comprimido: `revelacao_celestial_9x16.mp4`, 2,7 MB. O gesto final saiu como um chamado com a mão curvada, não só com o indicador. Quadros em `docs/capturas/cine/revelacao_v1_quadros.jpg`. Caio às 20:59: "Está ótimo, vamos seguir pra o próximo" (pedida a confirmação explícita de aprovação).

**Curar Ferimentos (Guy, calmo)**
- Referência: `ref_guy.jpg` (corpo e rosto do modelo v2, capturas da galeria, sem o texto da interface); estilo: a imagem 9:16 aprovada da Bola de Fogo.
- Imagem-base 9:16 v1 (tarefa `Adn9hgIV…`, 2 créditos, saldo 2644 → 2642): Guy de olhos fechados, mão no peito, a outra aberta com uma luz dourada e verde-clara começando a juntar, penas de luz subindo, fundo azul-esverdeado com bokeh. Aprovada pelo Caio às 21:03, com o roteiro de 8 s.
- Vídeo 9:16 v1 (Kling 4.5, 480p, 8 s, tarefa `ATXzNSqI…`, 32 créditos, saldo 2642 → 2610): reza com a mão no peito, close na palma com a luz pulsando, close no rosto abrindo os olhos com sorriso calmo, palma estendida e luz se expandindo até o clarão. Comprimido: `curar_ferimentos_9x16.mp4`, 1,9 MB. Quadros em `docs/capturas/cine/curar_ferimentos_v1_quadros.jpg`. **Aprovado pelo Caio às 21:17**; fora do jogo até o Guy ficar completo.

**Troca (Caio, 21:17):** a Coluna de Chamas sai da lista; no lugar entra o **Raio Guia** do Guy (Guiding Bolt): ele segura o símbolo divino, ergue a mão, uma lança dourada de magia surge no ar e ele estende a mão mandando atacar.

**Raio Guia (Guy)**
- Imagem-base 9:16 v1 (tarefa `AaofJ4c7…`, 2 créditos, saldo 2610 → 2608): Guy segurando o símbolo sagrado (cruz dourada na corrente) brilhando diante do peito, olhar decidido, raios dourados vindo de cima, espaço livre acima da cabeça para a lança. Aprovada pelo Caio às 21:22, com o roteiro de 8 s.
- Vídeo 9:16 v1 (Kling 4.5, 480p, 8 s, tarefa `AT1oOTYT…`, 32 créditos, saldo 2608 → 2576): close no símbolo, mão erguida com a luz subindo, lança dourada se formando no ar com raios, close no rosto decidido, mão estendida mandando atacar e a lança voando para a câmera, clarão branco no fim. No close do rosto o cabelo puxa para verde-água, um pouco mais claro que o modelo. Comprimido: `raio_guia_9x16.mp4`, 2,2 MB. Quadros em `docs/capturas/cine/raio_guia_v1_quadros.jpg`. Caio às 21:29: "Perfeito" (contado como aprovação); fora do jogo.

**Caio, 21:29:** o Revivificar fica para depois (ou sai; a confirmar); agora o Ghult'ok.

**Fúria (Ghult'ok)**
- Referência: `ref_ghultok.jpg` (corpo e rosto do modelo v2, sem o texto da interface). Cor da aura como a do jogo (vermelho-alaranjado, `#ff3a1a`).
- Imagem-base 9:16 v1 (tarefa `Afi7si54…`, 2 créditos, saldo 2576 → 2574): Ghult'ok curvado, dentes cerrados, punhos fechados em brasa, aura vermelha começando a subir dos ombros, fundo carmim escuro com brasas. Caio pediu (21:32): pele mais acinzentada, proporções maiores, uma presa só, do lado direito do rosto, e câmera mais afastada.
- Imagem-base 9:16 v2 (tarefa `AXbjuBNm…`, 2 créditos, saldo 2574 → 2572): pele cinza, uma presa só no lado direito do rosto dele, olhos em brasa, aura mais alta. O enquadramento quase não afastou em relação à v1.
- Caio (21:36) mandou um esboço a lápis do rosto: a presa é pequena. Referência guardada em `ref_esboco_rosto.jpg` (fora do Git).
- Imagem-base 9:16 v3 (tarefa `AajM8T-V…`, 2 créditos, saldo 2572 → 2570): igual à v2, com uma presa pequena só, no canto da boca do lado direito da imagem, como no esboço. Aprovada pelo Caio às 21:38, com o roteiro de 8 s (câmera recuando no vídeo).
- Vídeo 9:16 v1 (Kling 4.5, 480p, 8 s, tarefa `AUBU7A85…`, 32 créditos, saldo 2570 → 2538): close no punho, close nos olhos acendendo em vermelho com a presa pequena, grito com a câmera recuando, coluna de fogo em plano aberto com ele inteiro no meio, meia-volta por trás com a pintura brilhando como lava, punhos batendo com estouro de luz, clarão no fim. Comprimido: `furia_9x16.mp4`, 2,4 MB. Quadros em `docs/capturas/cine/furia_v1_quadros.jpg`. **Aguardando a aprovação do Caio; fora do jogo.**

**Golpe crítico em fúria (Ghult'ok), com o machadão** (Caio, 22:02: "animação de ataque com o machado grande")
- Imagem-base 9:16 v1 (tarefa `AT6euo5N…`, 2 créditos, saldo 2538 → 2536): Ghult'ok em fúria, de baixo, erguendo acima da cabeça um machado de duas mãos enorme (lâmina de ferro rachada com o fio em brasa, cabo de madeira com couro, amuletos de osso), chamas saindo da lâmina. O modelo 3D do jogo não tem machado. Caio (22:22): os braços estão bugados.
- Imagem-base 9:16 v2 (tarefa `AXNKe6ed…`, 2 créditos, saldo 2536 → 2534): nova pose, machado armado sobre o ombro, as duas mãos no cabo, os dois braços à vista (um cruza o peito). Caio (22:25): colocar o machado à frente dele.
- Imagem-base 9:16 v3 (tarefa `AcIrztpt…`, 2 créditos, saldo 2534 → 2532): de frente, machado à frente do corpo, cabo na diagonal, as duas mãos à vista no cabo, lâmina em brasa no alto. **Aguardando a aprovação do Caio.** Arquivos em `/home/claude/cinematicas/critico_furia/`. Arquivos em `/home/claude/cinematicas/furia/`. Arquivos em `/home/claude/cinematicas/raio_guia/`. Arquivos em `/home/claude/cinematicas/curar_ferimentos/`. Arquivos em `/home/claude/cinematicas/revelacao/`.

### Vídeos no jogo (Caio, 23:00: "vamos atualizar o jogo com o que já temos"; o ataque de machado do Ghult'ok saiu)
- Entraram só os vídeos que o Caio aprovou: Bola de Fogo (16:9, `bola_de_fogo.mp4`), Revelação Celestial, Curar Ferimentos e Raio Guia (9:16, `*_em_pe.mp4`). Conferido com `cmp`: são os mesmos arquivos enviados a ele.
- Caio (23:31): a Bola de Fogo 9:16 em pé também está aprovada; entrou como `bola_de_fogo_em_pe.mp4` (mesmo arquivo enviado, conferido com `cmp`). **Testado:** celular em pé tocou a versão em pé, o mestre (deitado) a 16:9, e a magia seguiu; sem erro.
- Caio (23:35): a Fúria do Ghult'ok e a Bola de Fogo voando também estão aprovadas. Entraram `furia_em_pe.mp4` e `bola_de_fogo_voando_em_pe.mp4` (os mesmos arquivos, conferidos com `cmp`). A Fúria ganhou a câmera `furia`: meia-volta em volta do Ghult'ok por 2,2 s enquanto a aura acende.
- **Testado** (`ferramentas/prova/cine_voo_furia.py`, Kaira + Ghult'ok em pé e mestre deitado): a Fúria tocou o vídeo nas três telas, a câmera girou e voltou, o Ghult'ok não saiu do lugar. A Kaira com a Revelação, voando (asas abertas nas telas dela e do Ghult'ok), lançou a Bola de Fogo: as três telas tocaram a versão voando e a magia seguiu. Sem erro. Detalhe: a versão voando depende de a tela já mostrar as asas; uma tela que ainda não carregou as asas toca a versão normal.
- Nenhum vídeo fica de fora agora.
- Pacote `vtt3d-v50.zip` (252 MB, `git archive` + `VIDEOS_NO_JOGO.txt`): extraído em pasta limpa, `npm install`, servidor no ar; mestre e jogador abriram e a Fúria tocou o vídeo nos dois, sem erro. Ficam em `/home/claude/cinematicas/`.
- Revelação Celestial: fluxo próprio. `setRevelacao` (servidor), ao ligar, manda `cine_fx` a todas as telas (a primeira vez por combate ou cena); a regra não espera o vídeo. Depois do vídeo, a câmera dos jogadores sobe com a Kaira por 2,4 s e volta (`poseRevelacao` em jogador.js).
- Câmeras novas (catálogo `camera`): Curar Ferimentos `cura` (das mãos para o aliado; em si mesmo, meia-volta de trás para a frente), Raio Guia `raio` (por cima do ombro, vendo o raio chegar).
- **Testado** (`ferramentas/prova/cinematicas.py`, Chrome for Testing, mestre deitado + Kaira e Guy em pé, Poço da Lua à noite), 100% dos itens:
  - os quatro vídeos pré-carregaram nas três telas (readyState 4) e tocaram inteiros (8,07 a 8,13 s);
  - telas em pé tocaram a versão em pé; a Bola de Fogo, que só tem a deitada, tocou a deitada com faixas;
  - a magia começou (fase `preparar`) 1 a 4 ms depois do fim do vídeo;
  - Curar Ferimentos fora de combate: sem vídeo; em combate: vídeo na 1ª, sem vídeo na 2ª;
  - a câmera da magia entrou e voltou em todas; a Kaira não saiu do lugar; nenhum erro no console.
  - Pacote `vtt3d-v48.zip` (242 MB, feito com `git archive` do ramo + `VIDEOS_NO_JOGO.txt`): extraído numa pasta limpa, `npm install`, servidor no ar; tela do mestre e do jogador abriram, o Raio Guia do Guy tocou o vídeo nas duas e a magia seguiu depois, sem erro. O `iniciar.bat` não dá para rodar aqui (Linux): o servidor foi iniciado com `node server.js`, que é o que ele chama. Os dados locais daqui são de teste e não foram no pacote (fichas/, data/mesa.json, data/imagens/, data/navio.json: copiar da pasta antiga).
  - Não medido aqui: o tempo real das câmeras (no swiftshader cada quadro leva muito) e o atraso entre celulares de verdade (aqui as telas começaram o vídeo até 1,2 s uma depois da outra, dividindo a mesma CPU).

## Pendências

- **QA 3:** a Rajada de Vento fica clara demais perto da Kaira; conferir de lado a 12 m a leitura dos gestos de família do Guy.
- **Fase 2:** as magias B e C seguem moldes por categoria (projétil, feixe, área, cone, linha, zona, cura, escudo, melhoria, condição, invocar, teleporte, discreta). Magias parecidas da mesma categoria diferem pela cor, pelo gesto e pela mão; ajuste à mão quando alguma pedir assinatura própria.

- **QA 2 (Effekseer):** de frente e de perto, o jato das Mãos Flamejantes, do Sopro e do Relâmpago deixa a Kaira amarela ou branca; o Padrão Hipnótico clareia a tela de branco no começo (testar `nevoa_rosa` com escala fixa ~0,4); a Arma Espiritual não aparece para quem entra no meio; a Chama do Altar do Guy usa o mesmo visual da Bola de Fogo.
- **Carga inicial:** o diretor baixa os arquivos de todas as magias do catálogo (+4,4 MB). Na fase 2, baixar só os das magias de quem está na mesa.
- **Primeira magia:** o engasgo de ~2 s na primeira conjuração (compilação dos shaders three.js) não foi medido de novo com o Effekseer.

- **Sincronia entre telas:** com três telas WebGL em dois núcleos sem placa de vídeo, cada quadro leva segundos, então os tempos medidos aqui não valem. A mesma origem e o mesmo destino foram confirmados nas três telas. O atraso real (alvo: até 150 ms) precisa ser medido no PC do Caio ou numa máquina com placa de vídeo.
- **Câmera de conjuração:** testada só por código. No jogo, o efeito em 3ª pessoa apareceu certo (`TERCEIRA=1`); a troca automática da 1ª para a 3ª pessoa ainda precisa ser vista no celular.
- **Kaira com asas:** o rosto continua diferente (QA 1). Refazer pela etapa 1 do modelo, numa máquina com mais memória.

## Continuar em outro PC

1. Clonar ou atualizar: `git clone https://github.com/Caio-Santiago257/vtt3d` (ou `git fetch`), depois `git checkout magias-e-profundidade` e `git pull`.
2. Instalar: Node 22 e `npm install`.
3. Rodar: `node server.js`, depois abrir `http://IP:3000/` para os jogadores e `/mestre.html` para o mestre.
4. Ferramentas de prova (opcionais):
   - Python 3.11 ou mais novo, com `pip install playwright pillow`;
   - Chrome;
   - `bpy` 5.3.1 (`pip install bpy`) ou o Blender 5.3 para os scripts de `fontes/blender/`.
5. Fora do Git (copiar à mão só se for regravar modelos): os `.blend` e `fontes/recebidos/*.glb`. O jogo não depende deles.
   - Para regravar os heróis: copiar os GLB do Meshy para `fontes/recebidos/kaira_v2_recebido.glb`, `guy_v2_recebido.glb` e `ghultok_v2_recebido.glb`. Depois rodar `python3 fontes/blender/<heroi>_v2_rig.py`, que inclui o acabamento de textura (cerca de 20 s cada).
   - A Kaira com asas: `python3 fontes/blender/kaira_asas_3_cor.py ENTRADA.glb SAIDA.glb`, com a entrada sendo o GLB da v46 (`git show 6523a4e:public/assets/characters/kaira/char_kaira_asas.glb > /tmp/asas_v46.glb`).

## Fase 3: texturas, profundidade e física (Poço da Lua e Navio)

### Passo 1: medidas e capturas da v50 (`ferramentas/prova/fase3_medir.py`)
- A v50 foi medida de uma cópia limpa do commit `edd46f0` (outra porta), para a mudança nova não entrar na conta. Poses fixas em 1ª pessoa: `poco_praca`, `poco_lajes`, `navio_conves`, `navio_tabuas`, `navio_meia` (esta entrou depois: na `navio_conves` o cabrestante tapa a vista), de manhã e à noite, e o Navio em combate. Capturas e números em `docs/capturas/fase3/v50/`.
- O tempo de desenho aqui é de navegador sem placa de vídeo (swiftshader) e varia muito de uma medida para outra: serve para ver se algo dobrou, não para dizer FPS de celular. Chamadas de desenho e download são exatos.

### Passo 2: piloto (praça do Poço e convés principal do Navio), só texturas e profundidade
- **Material Maker: não deu para usar.** Ele precisa de placa de vídeo e tela, e o download do programa foi bloqueado neste servidor. Os mesmos passos de um grafo dele foram feitos em código (`fontes/mapas/fase3_texturas.py`): ruídos e Voronoi → altura → normal e oclusão tiradas da altura → cor com desgaste, sujeira, musgo, rachaduras, líquen, pregos, arranhões e sal.
- **Oclusão e sombra de contato:** não foi preciso o Blender. `fontes/mapas/fase3_oclusao.py` lê os triângulos do próprio GLB, desenha de cima a pegada do que fica logo acima do chão e desfoca: escurece o pé dos objetos, os cantos e a base das paredes (`tex/oclusao.png`, um texel a cada 12,5 cm; o canal G guarda a altura do piso, para não escurecer tampo de mesa).
- **Motor:** `public/js/cenario-detalhe.js`, ligado por `fase3.json` de cada mapa (o `dados.json` só ganhou `"fase3": "fase3.json"`, e os geradores também escrevem isso). Troca texturas e normais de materiais do GLB pelo nome (sem reexportar o modelo), aplica variação de tom, matiz e manchas em grande escala pela posição no mundo, mistura uma segunda escala da textura só no brilho (sem apagar o detalhe) e põe relevo de detalhe no terreno (terra e lajes). Os originais ficaram intactos: as texturas novas têm nome `_v2`.
- Qualidade leve: fica só a troca de textura e a oclusão (sem normais, sem macro).
- Texturas novas do piloto: Poço `lajes_v2`, `pedra_v2` (+ normais), `terra_v2`, `chao_n`, `macro`, `oclusao`; Navio `conves_v2` (+ normal), `macro`, `oclusao`. Normais em JPG (qualidade 92), não PNG: 4 a 6 vezes menores.
- **Medidas do piloto** (`docs/capturas/fase3/piloto/medidas.json`): chamadas de desenho iguais (Poço 245 a 248; Navio 384 a 386); download +1,3 MB no Poço (+3%) e +0,5 MB no Navio (+1%); tempo de desenho na mesma faixa da v50.
- Capturas lado a lado em `docs/capturas/fase3/piloto/`. **Aguardando a aprovação do estilo pelo Caio.**

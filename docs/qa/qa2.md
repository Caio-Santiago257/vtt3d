# QA 2 (feito por mim, regras do Caio de 2026-12-29 16h33)

Folhas de quadros na galeria (vistas `lado` a 12 m e `perto`), com o Effekseer ligado. Capturas em `docs/capturas/qa2/`.

## Grupo 1: as três provas (Bola de Fogo, Curar Ferimentos, Fúria)
- Bola de Fogo (Kaira e Guy): carga na mão, bola em arco, explosão pintada do pacote atrás do muro (a parede esconde o efeito), fumaça no fim. Sem erro no console.
  - **Refeito 1x:** a luz da explosão estourava a tela em branco: força 140 → 60, raio 20 → 14. Continua muito clara de dia, mas isso é o próprio efeito aprovado pelo Caio no celular; fica assim.
- Curar Ferimentos: coluna de luz no alvo e brilho na mão do Guy. Ok.
- Fúria: **refeito 1x:** a aura do Effekseer pintava o corpo inteiro de vermelho de perto; a cor dela caiu de alfa 170 para 105. Agora o corpo aparece, com o redemoinho no chão e as chamas em volta. Ok.
- Pendente (já era): a Chama do Altar do Guy usa o mesmo visual da Bola de Fogo da Kaira.

## Grupo 2: fogo e raio da Kaira (Mãos Flamejantes, Sopro do Dragão, Relâmpago, Muralha de Fogo)
- Todas tocam e terminam, sem erro no console. O jato do cone e o raio em linha saem na direção do alvo; o muro esconde o que está atrás.
- **Refeito 1x:**
  - **Muralha de Fogo** nascia em cima da Kaira (a magia não tem área; a permanência caía na origem). Agora fica no ponto do alvo, atravessada à linha de quem conjura (diretor, `iniciarPermanencia`). Luz 40 → 18.
  - **Luz dos cones e do raio** ficava em quem conjura: a receita ganhou `luz.frente` (fração do raio à frente). Mãos Flamejantes 40 → 16, Sopro 44 → 18, Relâmpago 120 → 40.
- **Pendente:** na vista de perto, de frente, o próprio jato (aditivo) passa pela câmera e a Kaira fica amarela ou branca nesse quadro; de lado ainda dá um tom amarelo nela no início do jato. É a melhor versão das duas.

## Grupo 3: resto da Kaira (Mísseis Mágicos, Raio de Gelo, Tempestade de Gelo, Padrão Hipnótico, Piscar, Porta Dimensional)
- Mísseis (três dardos em curvas, golpe em cada), Raio de Gelo (feixe da mão ao alvo), Piscar (névoa em quem conjura) e Porta Dimensional (portal na saída e na chegada): ok, sem erro.
- **Refeito 1x:**
  - Tempestade de Gelo: a luz da explosão estourava de branco: 90 → 35. Ok.
  - Padrão Hipnótico: luz 50 → 14, galáxia menor (escR 0,15 → 0,10) e mais transparente.
- **Pendente:** o Padrão Hipnótico continua clareando a tela inteira de branco e rosa no começo (a névoa `nevoa_rosa`, escala pelo raio do cubo de 9 m) e a galáxia ainda vira um disco branco de dia. Fica a versão refeita; o próximo passo seria trocar a escala da névoa por um valor fixo (cerca de 0,4) e testar à noite.

## Grupo 4: Guy (Chama Sagrada, Bênção, Palavra Curativa, Raio Guia, Arma Espiritual, Guardiões Espirituais, Revivificar, Coluna de Chamas)
- Todas tocam e terminam (ou ficam, quando duram), sem erro no console. Os Guardiões giram em volta do Guy, a Coluna de Chamas desce no alvo, a Palavra Curativa viaja até o alvo.
- **Refeito 1x:**
  - Arma Espiritual: a espada do pacote chegava e sumia. Entrou a maça flutuante `arma_luz` do rascunho do 1.5 como permanência (1 minuto, no alvo). Ok.
  - Guardiões Espirituais: **no jogo**, a explosão de penas nasce em quem conjura e enchia a tela do próprio Guy por uns 2 s. Penas menores (escR 0,05 → 0,028) e mais rápidas. Ok.
- **Pendente:** quem entra no meio não vê a Arma Espiritual (o servidor só guarda o fim das magias com área e da Fúria).

## No jogo, nos mapas, de noite e com várias telas
- `jogo_magia.py`: Relâmpago da Kaira no Navio à noite e Guardiões do Guy no Poço da Lua à noite. O Effekseer ligou (`efk: true`), as fases chegaram na ordem e não houve erro no console.
- `telas.py` (mestre + Kaira + Guy, Bola de Fogo, Poço à noite): mesma origem e destino nas três telas, sem erro. O atraso entre telas continua sem medida real aqui (cada quadro leva segundos no swiftshader).

## Resultado
21 de 21 magias testadas; 8 refeitas uma vez; 4 pendências (luz e jato dos cones vistos de frente, Padrão Hipnótico claro demais, Arma Espiritual para quem entra no meio, Chama do Altar do Guy igual à Bola de Fogo).

## Fase 2, antes das magias novas: as 4 pendências do QA 2 (2027-01-01)
Capturas: `docs/capturas/qa2/f2_pendencias.jpg` e `f2_pendencias_refeito.jpg`.
1. **Cones e linha de frente:** o jato das Mãos Flamejantes e do Sopro nasce 0,7 u à frente da mão e sem a primeira explosão colada nela; a luz vai a 80% do raio e caiu para 6; o golpe da mão do Relâmpago foi para 0,9 u à frente, menor, luz 20. **Refeito 1x.** De lado ficou bom. **Continua pendente:** na vista `perto` da galeria a câmera fica dentro do cone, e o jato aparece em quadrados grandes e tinge a Kaira; o Relâmpago ainda a deixa branca nesse quadro. No jogo, quem conjura vê de trás da mão; essa vista não existe para os outros jogadores.
2. **Padrão Hipnótico:** a névoa tem escala fixa (0,4) e não cobre mais a tela inteira; luz 8, galáxia menor e mais fraca. **Refeito 1x.** Melhorou; ainda fica um clarão e um disco claro de dia (efeito aditivo). Fica assim.
3. **Arma Espiritual para quem entra no meio:** o servidor guarda 1 minuto para ela (como a Fúria). Achei e corrigi um defeito antigo: quando o mapa já estava carregado, a tela que entrava no meio nunca tocava as magias que duram (a Fúria também). Agora toca, e a mesma magia não toca duas vezes. **Testado:** o Guy lança, a Kaira sai e volta, e a arma está nela (`permanecer`).
4. **Chama do Altar do Guy:** visual próprio (`porHeroi.Guy`): bola e explosão radiantes, douradas, com o golpe de fogo. Ok.

## Carga só das magias de quem está na mesa
- O diretor recebe `herois()` (jogador e mestre: os heróis da sessão). Na carga, baixa só os arquivos das magias deles; quem entra depois baixa os seus ao aparecer; uma magia de fora da lista baixa os dela na hora e, nessa primeira vez, usa a reserva three.js (a receita confere se cada arquivo está pronto).
- Arquivo que falha ou estoura o prazo sai da lista e é tentado de novo na próxima magia.
- **Medido (servidor limpo, Poço):** Kaira sozinha baixa 36 dos 49 arquivos; quando o Guy entra, a tela dela completa para 48. Download da Kaira sozinha: 25,7 MB (a galeria continua baixando tudo). A diferença vai crescer na fase 2.
- Com três navegadores abertos no swiftshader, 7 a 15 arquivos estouraram o prazo de 8 s na carga; agora eles são tentados de novo. Não dá para saber aqui como fica num celular.

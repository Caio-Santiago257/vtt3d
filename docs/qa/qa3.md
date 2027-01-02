# QA 3 (fase 2, feito por mim, regras de teste do Caio de 2026-12-29)

20 magias escolhidas para cobrir todos os moldes da biblioteca e os dois heróis, mais a Kaira com asas e duas no jogo.
Capturas em `docs/capturas/qa3/`.

## Gestos das famílias
- **Refeito 1x:** os braços da Kaira não abriam para o lado (na Kaira, Y positivo abaixa o braço; as famílias usavam o sinal do Guy). Depois da troca, as poses leem: braços abertos na Lentidão e na Velocidade, braço ao céu na Tempestade de Granizo, apontar no Banimento (`familias_kaira.jpg`).
- Guy (`familias_guy.jpg`): os gestos saem, mas de frente os de apontar ficam curtos (o braço vai na direção da câmera). **Pendente:** conferir de lado a leitura a 12 m.
- A Kaira usa 10 famílias e 19 dos 22 gestos; o arquivo dela tem 1,497 MB (limite 1,5 MB). O Guy usa as 11 famílias e os 22 gestos (0,77 MB).

## Grupo 1: Kaira (Raio de Fogo, Raio Ardente, Spray de Cores, Rajada de Vento, Trovão)
- Raio de Fogo, Raio Ardente e Spray de Cores: ok.
- **Refeito 1x:** Trovão e, do Guy, Palavra Radiante cobriam quem conjura de branco (emanação menor e mais fraca); Orientação clareava a cabeça do Guy (detalhe menor). Ok.
- **Pendente:** a Rajada de Vento (linha) ainda fica clara demais perto da Kaira.

## Grupo 2: Kaira (Despedaçar, Teia, Imobilizar Pessoa, Velocidade, Pele de Pedra, Orbe Cromático)
- Todas ok, menos as zonas. **Refeito 1x:** o redemoinho das zonas (Teia, Praga de Insetos) passava do tamanho da área: escala 0,12 → 0,085, teto 1,2, mais transparente. Ok.

## Grupo 3: Guy (Dobre Fúnebre, Palavra Curativa em Massa, Animar Mortos, Aura de Vitalidade, Escudo da Fé, Explosão Solar)
- Todas ok, menos a Explosão Solar. **Refeito 1x:** com 18 m de raio, a explosão cobria a tela inteira; as áreas ganharam teto de escala (`escMax`). Continua grande, como a regra, mas não apaga a tela.

## Kaira com asas
- Raio de Fogo, Velocidade e Teia com asas: o efeito sai, com os gestos de asa. Na galeria, a vista `perto` enquadra só a saia (a Kaira voa 1,2 m acima): limitação da vista, não do jogo.

## No jogo
- Orientação (Guy, Poço à noite) e Trovão (Kaira, Navio de manhã; a tela caiu para a qualidade leve sozinha e usou a reserva three.js): as fases chegaram, sem erro no console.
- **Refeito 1x:** a Orientação, na terceira pessoa, cobria meia tela (a `forca_*` perto da câmera). As 38 discretas passaram a usar uma faísca pequena na mão. Ok.

## Resultado
20 de 20 testadas, 7 refeitas uma vez, 2 pendências (Rajada de Vento clara perto da Kaira; leitura dos gestos do Guy de lado a 12 m).

# QA 1, 2ª repetição (commit 4d598f7): REPROVADO, média 2,75

Notas: atuação 3, sincronia 3, regra 4, arte 3, **mesa 2**, **desempenho 2**, **robustez 2**, regressão 3. Não houve erro no console.

Correções pedidas:
1. **`ate`:** preencher o `ate` antes do `broadcast`. A mensagem ao vivo saía sem ele, e cada tela recontava os 600 s na troca de mapa.
2. **Fim antes da hora:** um `magia_fim` que chega antes da permanência começar se perdia. Com duas Fúrias em 0,8 s, ficavam duas auras em três telas e uma só na quarta.
3. **Desempenho:** achar a causa real da rasterização cerca de 2 vezes mais lenta (o reparo feito no Effekseer não mudava nada) e pré-compilar a primeira conjuração, que trava a tela de 1,6 a 2,4 s.
4. **Revelação:** a interrupção não pode apagar numa tela uma magia que o servidor já aceitou.
5. **Aura e rastro:** a aura da Fúria deve esmaecer quando a câmera está colada nela, e o rastro precisa de largura de fogo.

Esta foi a última repetição permitida, porque a missão aceita no máximo 2. Erro no console, regressão e diferença entre telas mesmo assim foram corrigidos. O que foi feito está em `docs/progresso-magias.md`, em "Depois da 2ª repetição".

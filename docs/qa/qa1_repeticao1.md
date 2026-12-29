# QA 1, 1ª repetição (commit 67230dc): REPROVADO, média 2,6

Agente de qualidade novo, só para os itens corrigidos. Resumo do relatório dele. As provas ficaram em `/tmp/qa2` daquela máquina.

| # | Item | Nota | Motivo |
|---|---|---|---|
| 3 | Atuação | 3 | O gesto no tronco andando e nadando funciona. Os socos do Ghult'ok sobem à altura da cabeça e não batem no peito. Voando, não há gesto. |
| 4 | Sincronia | 3 | A soltura sai no quadro certo, e duas conjurações seguidas ficam separadas. A Revelação no meio do gesto não interrompe. |
| 5 | Fidelidade à regra | 4 | Onda, bola e clarão ficam dentro do raio. A bola subia ao queimar e passava de R. |
| 6 | Direção de arte | 2 | A luz de 22 do projétil estourava a Kaira na soltura. A bola do Guy ficava maior que o corpo dele, e o rastro saía em fitas chapadas. O rosto da Kaira com asas não foi refeito. |
| 7 | Mesa | 2 | **Diferença entre telas:** depois de uma troca de mapa, a Fúria sumia de quem já estava no jogo e aparecia para quem entrava depois. A justificativa para não usar o `t0` estava errada: o `clockOff` já existe. |
| 8 | Desempenho | 2 | O poço de manhã ficou 1,9 a 2,6 vezes mais lento que a v46. O navio à noite ficou igual. Não há orçamento escrito. |
| 9 | Robustez | 2 | Sem o `.wasm` ou sem os gestos, o jogo segue. A Revelação não interrompe (`ator.char` era sempre o modelo de chão), e `form.on` nunca era verdadeiro no jogo. |
| 10 | Regressão | 3 | Os testes passam e as funções continuam iguais. A rasterização do poço piorou. |

Correções pedidas:
1. Fúria na troca de mapa.
2. Revelação (`form.char` e `form.state`).
3. Luz e forma na soltura.
4. Rasterização do poço e um orçamento escrito.
5. Usar o `t0` e fazer os socos baterem no peito.

O que foi feito com cada uma está em `docs/progresso-magias.md`, em "Correções da 1ª repetição".

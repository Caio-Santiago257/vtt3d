# QA 1 (passos 1.3 + 1.4): REPROVADO

O agente de qualidade avaliou o commit `e4a06ce` em 2026-12-29. Foi um subagente novo, com o texto da missão. Este arquivo é a cópia do relatório dele. As capturas citadas ficaram em `/tmp/qa` daquela máquina e não estão no Git.

## Notas

| # | Item | Nota | Prova / motivo |
|---|---|---|---|
| 1 | Reconhecimento | 4 | Acertou as 4 magias em folhas sem nome. A ressalva dele: já sabia que eram 4 possíveis. |
| 2 | Diferença | 3 | A "Chama do Altar" do Guy tem o mesmo efeito da Bola de Fogo da Kaira (só o gesto muda). As outras 176 magias ainda usam o pulso de reserva. |
| 3 | Atuação | 2 | A luz estoura o Guy na Bola de Fogo. Os socos no peito do Ghult'ok não se leem. O gesto de corpo inteiro toca mesmo andando ou nadando (`userData.andando` nunca é ligado em `magias-fx.js`). |
| 4 | Sincronia | 3 | A soltura sai no quadro certo (1,00 s). Mas a bola nasce entre as mãos (`duas_maos`), a 0,47 m da mão que arremessa, e no impacto aparece um quadrado que dura a pausa inteira. |
| 5 | Fidelidade à regra | 2 | A onda da explosão vai a 7,5 m, contra 6 m da regra, e a bola deformada também passa do raio. Um clarão de 15 × 15 m aparece no quadro do impacto. A Fúria e a cura deixam anéis no chão, mas não têm área. A aura da Fúria fica 600 s, sem `magia_fim`. |
| 6 | Direção de arte | 2 | A luz da carga deixa a Kaira e o Guy de uma cor só. A Fúria pinta o Ghult'ok de laranja. A cura cobre a tela de perto. À noite, aparece um disco de borda dura no chão. A Kaira com asas tem o rosto diferente e facetado. |
| 7 | Mesa | 2 | Quem usa a Fúria quase não vê a aura em 3ª pessoa. Quem entra no meio não recebe a Fúria (`magiasVivas` só guarda magias com área). O `t0` não é usado. |
| 8 | Desempenho | 2 | A rasterização ficou 1,3 a 2,5 vezes mais lenta que a v46. A Bola de Fogo soma 50 chamadas de desenho e tem um pico de 130 ms. O download do poço passou de 15,4 para 19,1 MB. |
| 9 | Robustez | 1 | Sem o `effekseer.wasm`, o carregamento trava para sempre (`efk.js`, `initRuntime` sem retorno de erro). Um golpe aos 0,5 s atrasa a soltura. Duas conjurações seguidas dividem a mesma ação. |
| 10 | Regressão | 3 | Monstros, mapas e NPCs ficaram iguais. Mas a rasterização piorou, e o gesto de corpo inteiro andando traz de volta o pé escorregando. |

Desempenho (rasterização em ms, mediana / p95):

| Mapa e hora | v46 | 1.4 |
|---|---|---|
| Poço, manhã | 2,4/3,8 | 4,4/20,5 |
| Navio, noite | 3,3/8,1 | 8,0/13,7 |

## Correções pedidas, da mais importante para a menos importante

1. Pôr prazo e tratar a falha no carregamento do Effekseer. O `Magias.carregar` não pode travar a tela.
2. Acertar o `FRAG_ONDA` com `uR = 0` (o quadrado), limitar a onda e a bola ao raio da regra, e tirar ou reduzir os anéis da Fúria e da cura.
3. Baixar a luz da carga, tirar o disco duro à noite e o corpo laranja na Fúria, e deixar a aura visível de trás.
4. No gesto:
   - usar a camada `tronco` quando o personagem anda, nada ou voa;
   - fazer a Bola de Fogo da Kaira sair da mão direita (`mao_d`);
   - ligar `interromper` no dano e na troca de modelo;
   - não deixar duas conjurações dividirem a mesma ação.
5. Na Fúria e no desempenho:
   - mandar `magia_fim` no fim da Fúria e guardá-la em `magiasVivas`;
   - investigar a rasterização mais lenta (suspeitos: `gl_FragDepth` e `addMascara`).

## O que o QA não conseguiu verificar

- Som.
- Atraso real entre telas.
- FPS no celular.
- Troca de mapa no meio da magia.
- Lançar voando ou nadando no jogo de verdade.
- Detalhe de dedos e tecido.
- Vista de cima do mestre com zoom.
- Câmera de conjuração.

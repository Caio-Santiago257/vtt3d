// gera catalogo-efk.json: o que muda em cada magia do catálogo do jogo
import fs from 'fs';
const P='pierre/',N='nextsoft/',T='tktk/',V='v16/',L='basico/';
const ouro=[255,214,120,255], verdeOuro=[190,255,150,255];
const luz=(cor,forca,raio,dur)=>({cor,forca,raio,dur});
const carga=(el,esc=.11,reserva='reserva_carga')=>({efeito:'efk_carga',reserva,lista:[{f:P+'bola_'+el,esc}]});
const golpe=(el,esc=.2)=>({f:T+'golpe_'+el,esc,y:1.3,vel:1.5});
const expl=(el,esc,y=1.2,x={})=>({f:P+'explosao_'+el,fLeve:P+'explosao_leve_'+el,esc,y,...x});
const labareda=(l)=>l.map(([d,esc,t])=>({f:P+'explosao_leve_fogo',esc,t,frenteU:d,em:'mao',vel:1.7}));
const raios=(t,esc)=>[0,1].map(k=>({f:N+'raio_linha',t:t+k*.03,esc,em:'mao',eixo:'dir',frente:'y',comp:30,compU:20.5,frenteU:10.2+k*20}));
const C={
 'Fireball':{carga:carga('fogo',.11,'fogo_carga'),projetil:{efeito:'efk_projetil',reserva:'fogo_bola',arco:1.1,lista:[{f:P+'bola_fogo',esc:.4,luz:luz('#ff8a3c',22,7)}]},
  impacto:{efeito:'efk_impacto',reserva:'fogo_explosao',escalaPeloRaio:true,lista:[{f:P+'explosao_fogo',fLeve:P+'explosao_leve_fogo',escR:.07,y:1.2,luz:luz('#ff8a3c',140,20,1)},{f:T+'golpe_fogo',escR:.1,y:2,vel:1.25}]}},
 'Cure Wounds':{impacto:{efeito:'efk_impacto',reserva:'cura_luz',porAlvo:true,lista:[{f:T+'pilar_luz_ja',esc:.5,vel:1.2,luz:luz('#ffd78a',14,6,2.4)},{f:N+'cura_circulo_branco',esc:.3,vel:1.6,cor:ouro}]}},
 'Rage':{permanece:{efeito:'efk_permanece',reserva:'furia_aura',dur:600,alt:2.9,lista:[{f:V+'aura_furia',esc:.9,repete:2.1,cor:[255,150,110,170],luz:{cor:'#ff3a1a',forca:1.2,raio:3,fixa:true}}]}},
 'Ray of Frost':{carga:carga('gelo',.07),impacto:{efeito:'efk_impacto',lista:[{f:L+'feixe_gelo',esc:.16,em:'mao',eixo:'alvo',frente:'z',comp:20,vel:1.4},{...golpe('gelo',.18),t:.12,luz:luz('#8fdcff',26,6,.6)},{...expl('gelo',.075),t:.15}]}},
 'Burning Hands':{carga:carga('fogo',.1),impacto:{efeito:'efk_impacto',lista:[{f:N+'jato_loop_fogo',esc:.85,em:'mao',eixo:'dir',frente:'x',leque:{n:3,graus:40},fim:.5,luz:luz('#ff8a3a',40,8,1.1)},...labareda([[1.6,.05,.05],[2.8,.075,.1],[4.1,.1,.17]])]}},
 "Dragon's Breath":{porTipo:{fogo:'fogo',frio:'gelo',acido:'acido',eletrico:'raio',veneno:'veneno'},carga:carga('fogo',.08),impacto:{efeito:'efk_impacto',lista:[{f:N+'jato_loop_fogo',esc:.85,em:'mao',eixo:'dir',frente:'x',leque:{n:4,graus:42,dt:.16},fim:.45,luz:luz('#ffb347',44,8,1.5)},...labareda([[1.8,.05,.05],[3,.075,.18],[4.3,.1,.32],[4.6,.11,.55]])]}},
 'Magic Missile':{carga:carga('arcano',.07),projetil:{efeito:'efk_projetil',n:3,dt:.16,arco:1.6,dur:.55,lista:[{f:P+'bola_arcano',esc:.2,luz:luz('#b58cff',14,5)}],cada:{f:T+'golpe_arcano',esc:.15,vel:1.7}},impacto:{efeito:'efk_impacto',lista:[{...expl('arcano',.07),t:.3,luz:luz('#b58cff',26,6,.7)}]}},
 'Lightning Bolt':{carga:{efeito:'efk_carga',reserva:'reserva_carga',lista:[{f:L+'relampago_carga',esc:.1,repete:.5}]},impacto:{efeito:'efk_impacto',lista:[{...golpe('raio',.16),em:'mao',y:0,luz:luz('#7fd8ff',120,20,.5)},...raios(0,.8),...raios(.14,.4)]}},
 'Hypnotic Pattern':{impacto:{efeito:'efk_impacto',lista:[{f:P+'nevoa_rosa',escR:.085,y:3.5,vel:1,luz:luz('#ff9ae6',50,14,2.5)}]},permanece:{efeito:'efk_permanece',segue:false,lista:[{f:'andrew/galaxia',escR:.15,y:3.2,repete:3.2,cor:[255,150,235,255]}]}},
 'Blink':{impacto:{efeito:'efk_impacto',lista:[{f:P+'nevoa_arcana',esc:.11,y:1.2,vel:1.6,luz:luz('#b58cff',40,7,.9)}]}},
 'Dimension Door':{carga:carga('arcano',.08),impacto:{efeito:'efk_impacto',lista:[{f:L+'portal_arcano',esc:.42,em:'origem',eixo:'dir',frente:'z',fim:1.6},{f:L+'portal_arcano',t:.35,esc:.42,eixo:'dir',frente:'z',fim:1.9,luz:luz('#b58cff',40,8,2)},{f:P+'explosao_leve_arcano',t:.4,esc:.09,y:1.4}]}},
 'Ice Storm':{carga:carga('gelo',.12),impacto:{efeito:'efk_impacto',escalaPeloRaio:true,lista:[{f:N+'neve_chao',esc:.75,vel:1.5,espalha:{n:9,dt:.11,dentro:.75}},{f:P+'explosao_gelo',fLeve:P+'explosao_leve_gelo',t:.75,escR:.052,y:.8,luz:luz('#bfe3ff',90,18,1.2)},{f:T+'golpe_gelo',t:.6,esc:.3,y:.8,vel:1.4,espalha:{n:5,dt:.16,dentro:.7}}]}},
 'Wall of Fire':{carga:carga('fogo',.1),permanece:{efeito:'efk_permanece',segue:false,lista:[{f:N+'jato_loop_fogo',esc:.85,eixo:'cima',frente:'x',linha:{n:17,comp:24,dt:.05},luz:{cor:'#ff8a3a',forca:40,raio:12,fixa:true}}]},impacto:{efeito:'efk_impacto',lista:[{f:'andrew/estouro_chao',esc:.35,linha:{n:7,comp:24,dt:.09}}]}},
 'Sacred Flame':{carga:carga('radiante',.07),impacto:{efeito:'efk_impacto',porAlvo:true,lista:[{f:L+'feixe_radiante',esc:.22,y:9,eixo:'baixo',frente:'z',comp:20,compU:9,vel:1.4,luz:luz('#ffe9a0',46,8,.9)},{...expl('radiante',.12,.9),t:.16},{...golpe('radiante',.2),t:.08}]}},
 'Bless':{carga:carga('radiante',.06),impacto:{efeito:'efk_impacto',porAlvo:true,lista:[{f:N+'cura_circulo_branco',esc:.28,vel:2,cor:ouro,luz:luz('#ffe08a',18,6,1.6)},{f:N+'forca_radiante',esc:1,vel:1.3}]}},
 'Healing Word':{carga:carga('radiante',.05),projetil:{efeito:'efk_projetil',arco:.5,lista:[{f:P+'bola_radiante',esc:.17,cor:verdeOuro,luz:luz('#8fffb0',10,4)}]},impacto:{efeito:'efk_impacto',porAlvo:true,lista:[{f:N+'cura_circulo_verde',esc:.32,vel:1.9,cor:[120,255,140,255],luz:luz('#8fffb0',16,6,1.6)}]}},
 'Guiding Bolt':{carga:carga('radiante',.09),impacto:{efeito:'efk_impacto',lista:[{f:L+'feixe_radiante',esc:.24,em:'mao',eixo:'alvo',frente:'z',comp:20,vel:1.3},{f:P+'bencao_luz',t:.05,esc:.1,y:1.3,vel:1.2,luz:luz('#ffe9a0',60,8,1.2)},{f:N+'forca_radiante',t:.6,esc:1}]}},
 'Spiritual Weapon':{carga:carga('radiante',.08),impacto:{efeito:'efk_impacto',lista:[{f:N+'espada_luz',esc:.9,y:2.7,luz:luz('#e8d8ff',50,8,1)},{...golpe('radiante',.2),t:.05}]}},
 'Spirit Guardians':{carga:carga('radiante',.08),impacto:{efeito:'efk_impacto',escalaPeloRaio:true,lista:[{f:P+'penas',escR:.05,y:1,vel:1.2}]},permanece:{efeito:'efk_permanece',escalaPeloRaio:true,lista:[{f:N+'redemoinho_branco_leve',escR:.14,achata:.5,cor:[255,190,90,120]}]}},
 'Revivify':{carga:carga('radiante',.08),impacto:{efeito:'efk_impacto',porAlvo:true,lista:[{f:T+'pilar_luz_ja',esc:.6,vel:1.1},{f:N+'cura_circulo_branco',esc:.36,vel:1.8,cor:ouro},{f:P+'penas',t:1,esc:.13,y:1},{f:P+'bencao_luz',t:.95,esc:.11,y:1,luz:luz('#ffe9b0',80,10,1.6)}]}},
 'Flame Strike':{carga:carga('fogo',.12),impacto:{efeito:'efk_impacto',escalaPeloRaio:true,lista:[{f:T+'coluna_fogo',escR:.095,vel:1.5},{f:P+'explosao_fogo',fLeve:P+'explosao_leve_fogo',t:.42,escR:.07,y:1,luz:luz('#ffb04a',150,16,1.3)},{f:P+'explosao_leve_radiante',t:.5,escR:.05,y:3}]}},
};
for(const e of Object.values(C)) for(const k of ['carga','projetil','impacto','permanece']) if(e[k]&&!e[k].reserva) e[k].reserva=k==='carga'?'reserva_carga':'reserva_pulso';
for(const e of Object.values(C)) for(const k of ['carga','projetil']) if(e[k]) e[k].tam=1;
for(const e of Object.values(C)) if(e.impacto&&JSON.stringify(e.impacto).includes('escR')) e.impacto.escalaPeloRaio=true;
fs.mkdirSync('pacote/public/assets/magias',{recursive:true});
fs.writeFileSync('pacote/public/assets/magias/catalogo-efk.json',JSON.stringify(C,null,1));
const us=new Set(JSON.stringify(C).match(/"f(?:Leve)?":"[^"]+"/g).map(x=>x.split('"')[3]));
for(const u of us) if(!fs.existsSync('out/'+u+'.efk')) console.log('FALTA',u);
console.log(Object.keys(C).length,'magias',us.size,'arquivos');fs.writeFileSync('usados.json',JSON.stringify([...us]));

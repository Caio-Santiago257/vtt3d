// Fase 3 (texturas e profundidade): detalhe extra dos mapas prontos, ligado pelo bloco "fase3" do mapa (arquivo fase3.json).
// - materiais: troca a textura e o relevo (normal) de materiais do GLB pelo nome, sem reexportar o modelo;
// - macro: variação de tom, matiz e manchas em grande escala, lida pela posição no mundo (some a repetição de longe);
// - duas escalas: a mesma textura misturada com ela mesma maior e deslocada (quebra o padrão repetido);
// - oclusão: sombra de contato no chão, pré-calculada de cima (fontes/mapas/fase3_oclusao.py);
// - terreno: relevo de detalhe no chão (normal na posição do mundo).
// Na qualidade leve fica só a troca de texturas e a oclusão (uma leitura a mais por pixel).
import * as THREE from 'three';
import { qualidade } from './magias/qualidade.js';

export async function carregarDetalhe(D, base, texLoader) {
  if (!D.fase3) return null;
  let F;
  try { F = typeof D.fase3 === 'string' ? await (await fetch(base + D.fase3)).json() : D.fase3; } catch (e) { return null; }
  const leve = qualidade() === 'leve';
  const T = {};
  const carregar = (nome, srgb) => texLoader.loadAsync(base + 'tex/' + nome).then((t) => {
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = leve ? 2 : 8;
    T[nome.replace(/\.(jpg|png|webp)$/, '')] = t; return t;
  }).catch(() => null);
  const pedidos = new Set();
  for (const m of Object.values(F.materiais || {})) { if (m.tex) pedidos.add([m.tex + '.jpg', true]); if (m.normal && !leve) pedidos.add([m.normal + '.jpg', false]); }
  if (F.terreno && F.terreno.normal && !leve) pedidos.add([F.terreno.normal, false]);
  if (F.terreno && F.terreno.normal_piso && !leve) pedidos.add([F.terreno.normal_piso, false]);
  for (const [r, f] of Object.entries((F.terreno && F.terreno.papeis) || {})) pedidos.add([f, true]);
  if (F.macro && !leve) pedidos.add([F.macro.tex, false]);
  if (F.oclusao) pedidos.add([F.oclusao.tex, false]);
  await Promise.all([...pedidos].map(([n, s]) => carregar(n, s)));
  const sem = (n) => n && n.replace(/\.(jpg|png|webp)$/, '');
  const macroT = F.macro && !leve ? T[sem(F.macro.tex)] : null;
  const oclT = F.oclusao ? T[sem(F.oclusao.tex)] : null;
  if (oclT) { oclT.wrapS = oclT.wrapT = THREE.ClampToEdgeWrapping; }
  const O = F.oclusao || {};
  const M = F.macro || {};

  // pedaço de shader comum: posição e normal do mundo, macro e oclusão
  function injetar(sh, { chao = false, duasEscalas = false, terrenoN = null }) {
    Object.assign(sh.uniforms, {
      tMacro: { value: macroT }, uMacro: { value: new THREE.Vector4(M.escala || 40, macroT ? (M.forca ?? 0.2) : 0, M.matiz ?? 0.05, M.manchas ?? 0.1) },
      uMancha: { value: new THREE.Color(...(M.cor_mancha || [0.2, 0.22, 0.2])) },
      tOcl: { value: oclT }, uOclA: { value: new THREE.Vector4(O.x0 || 0, O.z0 || 0, (O.x1 || 1) - (O.x0 || 0), (O.z1 || 1) - (O.z0 || 0)) },
      uOclB: { value: new THREE.Vector3(O.y0 || 0, (O.y1 || 1) - (O.y0 || 0), oclT && chao ? (O.forca ?? 0.5) : 0) },
      tChaoN: { value: terrenoN ? terrenoN.t : null }, tPisoN: { value: terrenoN && terrenoN.piso ? terrenoN.piso : null }, uChaoN: { value: new THREE.Vector2(terrenoN ? terrenoN.esc : 1, terrenoN ? terrenoN.forca : 0) },
    });
    if (!/varying vec3 vWPos;/.test(sh.vertexShader)) {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos; varying vec3 vWNorm;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vWNorm = normalize(mat3(modelMatrix) * objectNormal);');
    }
    let fs = sh.fragmentShader;
    const decl = (/varying vec3 vWPos;/.test(fs) ? '' : 'varying vec3 vWPos; varying vec3 vWNorm;\n') +
      'uniform sampler2D tMacro, tOcl, tChaoN, tPisoN; uniform vec4 uMacro, uOclA; uniform vec3 uOclB, uMancha; uniform vec2 uChaoN;\n';
    fs = fs.replace('#include <common>', '#include <common>\n' + decl);
    if (duasEscalas) fs = fs.replace('#include <map_fragment>', `
#ifdef USE_MAP
  vec4 t1 = texture2D(map, vMapUv), t2 = texture2D(map, vMapUv * 0.29 + vec2(0.37, 0.13));
  float wDuas = 0.28;
  ${macroT ? 'wDuas = 0.12 + 0.36 * texture2D(tMacro, vWPos.xz / (uMacro.x * 0.7)).g;' : ''}
  // a textura de perto fica inteira; a cópia grande só muda o brilho (não apaga o detalhe)
  float l2 = dot(t2.rgb, vec3(0.333));
  diffuseColor *= vec4(t1.rgb * (1.0 + (l2 - 0.42) * 1.2 * wDuas), t1.a);
#endif`);
    fs = fs.replace('#include <color_fragment>', `#include <color_fragment>
${macroT ? `{ vec3 mc = texture2D(tMacro, vWPos.xz / uMacro.x).rgb;
  diffuseColor.rgb *= mix(1.0, 0.78 + 0.44 * mc.r, uMacro.y) * (1.0 + (mc.g - 0.5) * uMacro.z * vec3(1.0, 0.2, -1.0));
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uMancha * 2.0, mc.b * uMacro.w); }` : ''}
${chao && oclT ? `{ vec2 ou = (vWPos.xz - uOclA.xy) / uOclA.zw;
  if (ou.x > 0.0 && ou.y > 0.0 && ou.x < 1.0 && ou.y < 1.0 && vWNorm.y > 0.55) {
    vec2 oc = texture2D(tOcl, ou).rg; float piso = uOclB.x + oc.g * uOclB.y;
    diffuseColor.rgb *= 1.0 - uOclB.z * oc.r * (1.0 - smoothstep(0.12, 0.35, abs(vWPos.y - piso)));
  } }` : ''}`);
    if (terrenoN) fs = fs.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 nt = texture2D(tChaoN, vWPos.xz / uChaoN.x).xyz * 2.0 - 1.0; nt.xy *= uChaoN.y;
  ${terrenoN.piso ? 'vec3 np = texture2D(tPisoN, vWPos.xz / uEsc.w).xyz * 2.0 - 1.0; np.xy *= uChaoN.y * 1.2; nt = normalize(mix(nt, np, sb.r));' : ''}
  vec3 Nw = normalize(vWNorm), Tw = normalize(vec3(1.0, 0.0, 0.0) - Nw * Nw.x), Bw = normalize(vec3(0.0, 0.0, 1.0) - Nw * Nw.z);
  normal = normalize((viewMatrix * vec4(normalize(Tw * nt.x + Bw * nt.y + Nw * nt.z), 0.0)).xyz); }`);
    sh.fragmentShader = fs;
  }
  function encadear(mat, opts, chave) {
    const prev = mat.onBeforeCompile, prevK = mat.customProgramCacheKey;
    mat.onBeforeCompile = (sh, r) => { prev && prev.call(mat, sh, r); injetar(sh, opts); };
    mat.customProgramCacheKey = () => (prevK ? prevK.call(mat) : '') + '|f3' + chave;
    mat.needsUpdate = true;
  }
  return {
    F, T, leve,
    // troca de texturas de um material do GLB (antes de converter): devolve os extras ajustados
    extras(nome, ex) {
      const m = (F.materiais || {})[nome]; if (!m) return ex;
      const o = { ...ex };
      if (m.tex && T[m.tex]) o.tex = m.tex;
      if (m.normal && T[m.normal]) o.normal = m.normal; else if (m.normal && leve) delete o.normal;
      o._f3 = m; return o;
    },
    // detalhe no material já convertido (toon do GLB)
    aplicar(mat, ex, texturas) {
      const m = ex && ex._f3; if (!m) return mat;
      if (m.tex && T[m.tex]) { mat.map = T[m.tex]; texturas[m.tex] = T[m.tex]; }
      if (m.normal && T[m.normal]) { mat.normalMap = T[m.normal]; mat.normalScale = new THREE.Vector2(m.forca_n ?? 1, m.forca_n ?? 1); }
      if (m.repetir && mat.map) { for (const t of [mat.map, mat.normalMap]) if (t) t.repeat.set(m.repetir, m.repetir); }
      encadear(mat, { chao: !!m.chao, duasEscalas: !leve && m.duas !== false }, (m.chao ? 'c' : '') + (leve ? 'l' : '') + (m.duas === false ? 'u' : ''));
      return mat;
    },
    // terreno: relevo de detalhe, macro e oclusão (o shader do terreno já mistura duas escalas)
    terreno(tmat) {
      const TN = F.terreno && F.terreno.normal && !leve ? T[sem(F.terreno.normal)] : null;
      encadear(tmat, { chao: true, terrenoN: TN ? { t: TN, esc: F.terreno.esc_n || 3, forca: F.terreno.forca_n ?? 0.8, piso: F.terreno.normal_piso ? T[sem(F.terreno.normal_piso)] : null } : null }, 'terreno' + (leve ? 'l' : ''));
      return tmat;
    },
    papel(r) { const f = F.terreno && F.terreno.papeis && F.terreno.papeis[r]; return f ? T[sem(f)] : null; },
  };
}

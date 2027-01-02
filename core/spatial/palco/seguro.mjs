// Blindagem de todos os efeitos, num ponto so.
//
// Uma conta invalida na placa (potencia de numero negativo, vetor de tamanho zero, divisao por
// zero) vira NaN: um pixel preto que nada mais corrige, e que o brilho espalha em volta. Com a
// suavizacao de bordas ligada, a placa avalia pontos um fio para fora da peca, e ate um inocente
// `1.-y` fica negativo ali: era a listra verde e preta em volta do holograma e dos fixados.
import * as THREE from 'three';
const CONTAS=`
#define pow(x,y) pow(abs(x),y)
vec2 nz_(vec2 v){return v*inversesqrt(max(dot(v,v),1e-12));}
vec3 nz_(vec3 v){return v*inversesqrt(max(dot(v,v),1e-12));}
vec4 nz_(vec4 v){return v*inversesqrt(max(dot(v,v),1e-12));}
#define normalize nz_
`;
// max() com NaN devolve o outro numero: nada invalido nem infinito sai daqui para a luz.
const SAIDA='\nvoid main(){principal_();gl_FragColor=min(max(gl_FragColor,vec4(0.)),vec4(60.));}\n';
export const blindar=(fragmento)=>CONTAS+fragmento.replace(/void\s+main\s*\(\s*(?:void)?\s*\)/,'void principal_()')+SAIDA;
THREE.ShaderMaterial.prototype.onBeforeCompile=function(s){s.vertexShader=CONTAS+s.vertexShader;s.fragmentShader=blindar(s.fragmentShader);};

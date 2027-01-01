// Composicao final: mundo em resolucao menor, holograma em HDR, brilho em cascata,
// separacao de cor, varredura e revelacao. Em temas claros o holograma vira tinta.
import * as THREE from 'three';
const quad='varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
// O primeiro passo pesa cada amostra pelo inverso do brilho: um ponto minusculo e
// muito claro nao acende e apaga o halo inteiro quando se move.
const DOWN='uniform sampler2D uMap;uniform vec2 uStep;varying vec2 vUv;void main(){vec3 c=texture2D(uMap,vUv).rgb*4.;c+=texture2D(uMap,vUv+uStep).rgb;c+=texture2D(uMap,vUv-uStep).rgb;c+=texture2D(uMap,vUv+uStep*vec2(1.,-1.)).rgb;c+=texture2D(uMap,vUv+uStep*vec2(-1.,1.)).rgb;gl_FragColor=vec4(c/8.,1.);}';
const FIRST='uniform sampler2D uMap;uniform vec2 uStep;varying vec2 vUv;vec4 k(vec2 o){vec3 c=min(texture2D(uMap,vUv+o).rgb,vec3(6.));float l=max(c.r,max(c.g,c.b));return vec4(c*smoothstep(.22,1.25,l),1.)/(1.+l*1.6);}void main(){vec4 c=k(vec2(0.))*2.+k(uStep)+k(-uStep)+k(uStep*vec2(1.,-1.))+k(uStep*vec2(-1.,1.));gl_FragColor=vec4(c.rgb/c.a,1.);}';
const UP='uniform sampler2D uMap,uBase;uniform vec2 uStep;uniform float uMix;varying vec2 vUv;void main(){vec3 c=texture2D(uMap,vUv+uStep*vec2(-1.,.4)).rgb+texture2D(uMap,vUv+uStep*vec2(.4,1.)).rgb+texture2D(uMap,vUv+uStep*vec2(1.,-.4)).rgb+texture2D(uMap,vUv+uStep*vec2(-.4,-1.)).rgb;gl_FragColor=vec4(texture2D(uBase,vUv).rgb+c*.25*uMix,1.);}';
const FINAL=`uniform sampler2D uWorld,uHolo,uBloom;uniform vec2 uSize;uniform vec3 uInk,uCenter,uFlash;uniform float uTime,uLight,uSplit,uScan,uBloomGain,uVignette,uShock,uReveal,uWorldGain,uClear,uGlitch,uAspect;uniform vec4 uSombras[6];varying vec2 vUv;
// Sombra macia so sobre o mundo de fundo: o que flutua na frente continua aceso.
float sombra(vec2 p){float m=0.;for(int i=0;i<6;i++){vec4 s=uSombras[i];if(s.z<=0.)continue;vec2 q=abs(p-s.xy)/s.zw;float d=length(pow(q,vec2(2.6)));m=max(m,1.-smoothstep(.12,1.,d));}return m;}
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 tone(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec2 uv=vUv,q=(uv-uCenter.xy)*vec2(uAspect,1.);float r=length(q);
  float w=r-uShock*1.35;uv-=normalize(q+1e-5)/vec2(uAspect,1.)*exp(-w*w*240.)*max(0.,1.-uShock)*.028;
  float row=floor(uv.y*46.),on=step(.86,h(vec2(row,floor(uTime*9.)+7.)));uv.x+=on*(h(vec2(row,floor(uTime*9.)))-.5)*.05*uGlitch;
  vec2 d=(uv-.5)*uSplit;vec3 holo=vec3(texture2D(uHolo,uv+d).r,texture2D(uHolo,uv).g,texture2D(uHolo,uv-d).b);vec3 bloom=texture2D(uBloom,uv).rgb;
  float scan=1.-uScan*(.5+.5*sin(vUv.y*uSize.y*1.55-uTime*2.));holo*=scan;vec3 lightField=holo+bloom*uBloomGain;
  if(uClear>.5){vec3 c=tone(lightField*1.05);float a=max(clamp(max(c.r,max(c.g,c.b))*1.25,0.,1.),sombra(vUv)*.72);c=pow(c,vec3(1./2.2));gl_FragColor=vec4(c*uReveal,a*uReveal);return;}
  vec3 world=texture2D(uWorld,uv).rgb*uWorldGain*(1.-sombra(vUv)*.80*(1.-uLight*.9));vec3 c;
  if(uLight>.5){float k=max(lightField.r,max(lightField.g,lightField.b));vec3 hue=lightField/max(k,1e-4);float cover=1.-exp(-k*3.6);vec3 ink=mix(hue*hue*.34,uInk*.5,.18);c=mix(world,ink,cover*.96);c=mix(c,mix(hue,vec3(1.),.75),smoothstep(1.,3.2,k)*.8);}
  else {float k=max(lightField.r,max(lightField.g,lightField.b));c=world*(1.-.55*clamp(k,0.,1.))+lightField;c=tone(c);}
  c=pow(c,vec3(1./2.2));float v=smoothstep(1.25,.35,length((vUv-.5)*vec2(1.25,1.12)));c*=mix(1.,.55+.45*v,uVignette*(1.-uLight*.8));
  // Clarao so em volta do nucleo: luz somada na tela inteira aparece como piscada.
  c+=uFlash*exp(-r*r*5.5);c+=(h(vUv*uSize+fract(uTime)*91.)-.5)*.009*(1.-uLight*.6);gl_FragColor=vec4(c*uReveal,1.);}`;

export class Light{
  constructor(renderer){
    this.renderer=renderer;this.levels=5;this.probe();this.scene=new THREE.Scene();this.camera=new THREE.OrthographicCamera(-1,1,1,-1,0,1);this.plane=new THREE.Mesh(new THREE.PlaneGeometry(2,2));this.plane.frustumCulled=false;this.scene.add(this.plane);
    const m=(fragmentShader,uniforms)=>new THREE.ShaderMaterial({vertexShader:quad,fragmentShader,uniforms,depthTest:false,depthWrite:false});
    this.first=m(FIRST,{uMap:{value:null},uStep:{value:new THREE.Vector2()}});this.down=m(DOWN,{uMap:{value:null},uStep:{value:new THREE.Vector2()}});this.up=m(UP,{uMap:{value:null},uBase:{value:null},uStep:{value:new THREE.Vector2()},uMix:{value:.9}});
    this.final=m(FINAL,{uWorld:{value:null},uHolo:{value:null},uBloom:{value:null},uSize:{value:new THREE.Vector2()},uInk:{value:new THREE.Color('#182038')},uCenter:{value:new THREE.Vector3(.5,.5,0)},uFlash:{value:new THREE.Color(0,0,0)},uTime:{value:0},uLight:{value:0},uSplit:{value:.0016},uScan:{value:.13},uBloomGain:{value:.40},uVignette:{value:1},uShock:{value:1},uReveal:{value:1},uWorldGain:{value:1},uClear:{value:0},uGlitch:{value:0},uAspect:{value:1.7},uSombras:{value:Array.from({length:6},()=>new THREE.Vector4(0,0,0,0))}});
  }
  // `ratio` e a densidade da tela; `scale` e so dos alvos internos. Mudar a escala
  // nunca redimensiona a tela, entao a troca de qualidade nao aparece.
  resize(w,h,ratio,{scale=1,world=.6,samples=0,bloom=.5}={}){
    const W=Math.max(2,Math.round(w*ratio)),H=Math.max(2,Math.round(h*ratio)),key=[W,H,scale,world,samples,bloom].join();if(key===this.key)return;this.key=key;
    const target=(x,y,depth=false,n=0)=>{const t=new THREE.WebGLRenderTarget(Math.max(2,Math.round(x)),Math.max(2,Math.round(y)),{format:this.compact?THREE.RGBFormat:THREE.RGBAFormat,type:this.compact?THREE.UnsignedInt101111Type:THREE.HalfFloatType,depthBuffer:depth,samples:n,magFilter:THREE.LinearFilter,minFilter:THREE.LinearFilter,generateMipmaps:false});return t;};
    this.release();this.world=target(W*world,H*world,true);this.holo=target(W*scale,H*scale,true,samples);this.chain=[];this.back=[];let x=W*bloom,y=H*bloom;for(let i=0;i<this.levels;i++){this.chain.push(target(x,y));this.back.push(i&&i<this.levels-1?target(x,y):null);x/=2;y/=2;}
    this.final.uniforms.uSize.value.set(W,H);this.final.uniforms.uAspect.value=w/Math.max(1,h);
  }
  // Formato compacto de cor, com metade da memoria, quando a placa aceita.
  probe(){
    const r=this.renderer,gl=r.getContext();this.compact=false;if(!gl.getExtension('EXT_color_buffer_float'))return;
    const t=gl.createTexture(),f=gl.createFramebuffer();gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,gl.R11F_G11F_B10F,4,4);gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);
    this.compact=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;gl.deleteFramebuffer(f);gl.deleteTexture(t);r.resetState();
  }
  pass(material,target){this.plane.material=material;this.renderer.setRenderTarget(target);this.renderer.render(this.scene,this.camera);}
  // O mundo se move devagar: em placas simples ele e refeito a cada dois quadros.
  render({world,hologram,camera,clear=false,skip=false}){
    const r=this.renderer,auto=r.autoClear;
    if(!clear&&!(skip&&this.painted)){r.setRenderTarget(this.world);r.setClearColor(0,1);r.autoClear=true;r.render(world.sky,world.skyCamera);r.autoClear=false;r.clearDepth();r.render(world.scene,camera);this.painted=true;}
    r.autoClear=true;r.setRenderTarget(this.holo);r.setClearColor(0,1);r.render(hologram,camera);
    let source=this.holo;this.chain.forEach((t,i)=>{const m=i?this.down:this.first;m.uniforms.uMap.value=source.texture;m.uniforms.uStep.value.set(1/source.width,1/source.height);this.pass(m,t);source=t;});
    // O halo e suave por natureza: um quarto da resolucao basta e custa bem menos.
    for(let i=this.levels-2;i>=1;i--){const from=i===this.levels-2?this.chain[i+1]:this.back[i+1];this.up.uniforms.uMap.value=from.texture;this.up.uniforms.uBase.value=this.chain[i].texture;this.up.uniforms.uStep.value.set(1.25/from.width,1.25/from.height);this.pass(this.up,this.back[i]);}
    const u=this.final.uniforms;u.uWorld.value=this.world.texture;u.uHolo.value=this.holo.texture;u.uBloom.value=this.back[1].texture;u.uClear.value=clear?1:0;r.setClearColor(0,0);this.pass(this.final,null);r.autoClear=auto;
  }
  materials(){return [this.first,this.down,this.up,this.final];}
  release(){this.painted=false;for(const t of [this.world,this.holo,...(this.chain||[]),...(this.back||[])])t?.dispose();}
  dispose(){this.release();this.first.dispose();this.down.dispose();this.up.dispose();this.final.dispose();this.plane.geometry.dispose();}
}

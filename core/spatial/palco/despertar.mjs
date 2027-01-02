// A entrada do Jarvis: a conta aparece, quebra em moleculas, ele nasce delas, olha em volta,
// chega perto para ver quem e, se desfaz e escreve o proprio nome. Os instantes sao os mesmos da
// trilha (tools/gerar_trilha.py): imagem e som batem juntos.
import {ICONES} from './dados.mjs';
import {som} from './som.mjs';
import {Espetaculo} from './espetaculo.mjs';
export const T={detecta:.25,chega:.70,trava:1.45,conecta:2.05,treme:2.60,quebra:3.10,nasce:3.95,olho:5.35,esquerda:5.80,direita:6.55,baixo:7.15,frente:7.60,pisca:8.30,desfaz:8.65,palavra:9.80,implode:11.30,mundo:11.80,fim:13.2};
export const CURTA={desfaz:.25,palavra:1.55,implode:2.4,mundo:2.75,fim:4.0};
const safe=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]),svg=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${ICONES[n]?.corpo||''}</svg>`;
const suave=k=>k*k*(3-2*k),lim=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const letras=t=>[...String(t)].map((c,i)=>`<i style="--i:${i}">${c===' '?'&nbsp;':safe(c)}</i>`).join('');

export class Despertar{
  constructor(palco,host,entrada){
    this.palco=palco;this.entrada=entrada;const r=this.root=document.createElement('div');r.className='despertar';r.setAttribute('aria-hidden','true');
    r.innerHTML=`<div class="detectada"><b></b><u></u></div><div class="medalhao"><div class="giro"><div class="camada aro-a"></div><div class="camada aro-b"></div><div class="camada aro-c"></div><canvas class="camada rosto"></canvas><div class="camada lente"></div></div></div><div class="ficha"><strong></strong><span></span><em>${svg('circle-check')}<q></q></em></div><div class="risco"></div><p class="pular">Clique para pular</p>`;
    host.append(r);this.q=s=>r.querySelector(s);this.show=palco.espetaculo=new Espetaculo(palco);
  }
  ativo(){return this.root.dataset.on==='sim';}
  // A foto da conta, ou a inicial dela desenhada na cor do tema.
  async rosto(pessoa){
    const c=this.q('.rosto'),s=c.width=c.height=360,g=c.getContext('2d');g.clearRect(0,0,s,s);g.save();g.beginPath();g.arc(s/2,s/2,s/2,0,7);g.clip();let ok=false;
    if(pessoa?.foto){const im=new Image();im.src=pessoa.foto;try{await im.decode();const k=Math.max(s/im.width,s/im.height);g.drawImage(im,(s-im.width*k)/2,(s-im.height*k)/2,im.width*k,im.height*k);ok=true;}catch{}}
    if(!ok){const e=getComputedStyle(document.documentElement),cor=n=>e.getPropertyValue('--'+n).trim()||'#39f',f=g.createLinearGradient(0,0,s,s);f.addColorStop(0,cor('accent'));f.addColorStop(1,cor('accent2'));g.fillStyle=f;g.fillRect(0,0,s,s);g.fillStyle=cor('bg');g.font=`700 ${s*.5}px 'Chakra Petch','Segoe UI',sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillText((pessoa?.nome||'J').trim().slice(0,1).toUpperCase(),s/2,s*.53);}
    g.restore();return c;
  }
  // Luz da foto para as particulas nascerem exatamente onde o rosto estava.
  luz(c){const n=224,o=document.createElement('canvas');o.width=o.height=n;const g=o.getContext('2d',{willReadFrequently:true});g.drawImage(c,0,0,n,n);const d=g.getImageData(0,0,n,n).data,light=new Float32Array(n*n);for(let i=0;i<light.length;i++)light[i]=(d[i*4]*.3+d[i*4+1]*.59+d[i*4+2]*.11)/255;return {light,size:n};}
  raio(escala){const {rig}=this.palco;return 1.56*.98*escala*Math.min(1,innerWidth/innerHeight/1.15)/(Math.tan(rig.fov*Math.PI/360)*rig.z)*innerHeight/2;}
  async tocar({pessoa={},frase='',palavra='JARVIS',curta=false}={},acabou=()=>{}){
    const {rig,holo,world,state}=this.palco,e=this.entrada,em=(t,f)=>e.after(t,f),vida=holo.life,vez=this.vez=(this.vez||0)+1;
    // Quem vem do login ve o holograma se apagar no lugar, e nao sumir num corte.
    if(!curta&&holo.assembly>.25&&!new URLSearchParams(location.search).has('manual')){holo.assemblyTarget=0;holo.assemblySpeed=8;rig.worldTarget=this.palco.theme?.tone==='light'?.86:.30;this.palco.pulse(1.6);await new Promise(r=>setTimeout(r,560));if(vez!==this.vez)return;}
    // Com poucas particulas (placa simples) cada uma brilha mais, para a palavra ter a mesma forca.
    const mundo=v=>this.palco.theme?.tone==='light'?Math.max(.86,v):v;       // em tema claro o fundo nao pode apagar
    const forca=Math.min(2.1,Math.sqrt(26000/Math.max(3000,Math.min(holo.count,holo.geometry.drawRange.count))));
    rig.reveal=1;rig.targetX=rig.coreX=0;rig.targetY=rig.coreY=0;state.phase='idle';state.resting=false;vida.cena=null;holo.espiaAlvo=0;
    const nascer=at=>{
      em(at,()=>{holo.become('nucleo',{seconds:1.3});holo.assembly=.12;holo.assemblyTarget=1;holo.assemblySpeed=1.9;this.palco.pulse(2.4);this.show.impacto(1);rig.flash=.20;rig.worldTarget=mundo(1);rig.targetScale=1;rig.dollyTarget=1.5;rig.dollySpeed=3.4;world?.dawn();});
      em(at+.62,()=>{rig.dollyTarget=0;rig.dollySpeed=1.8;if(frase)e.say(frase,2.3);});
    };
    const nome=t=>{
      em(t.desfaz,()=>{this.show.correr(46,1);this.show.chegar(palavra,t.palavra-t.desfaz);vida.cena=null;holo.espiaAlvo=0;rig.worldTarget=mundo(.10);rig.targetScale=1;rig.dollyTarget=.1;rig.dollySpeed=2.6;holo.become('texto',{word:palavra,seconds:Math.max(.5,t.palavra-t.desfaz),burst:true,width:5.2});holo.assemblyTarget=.20*forca;holo.assemblySpeed=3.4;});
      // A palavra chega reta: a respiracao do corpo e a inclinacao se apagam antes dela.
      em(t.desfaz+(t.palavra-t.desfaz)*.45,()=>{holo.look.flat=1;holo.look.tx=holo.look.ty=holo.look.sway=0;holo.turn=0;});
      em(t.palavra,()=>{this.show.travar();this.show.parar();this.palco.pulse(3);rig.flash=.26;rig.dolly-=.55;holo.assemblyTarget=0;holo.assemblySpeed=9;this.root.dataset.fase='palavra';});
      // So os blocos ficam: as particulas voltam quando tudo implode.
      em(t.palavra+.10,()=>{holo.root.visible=false;});
      em(t.implode,()=>{this.show.implodir(t.mundo-t.implode);holo.root.visible=true;holo.assemblyTarget=.34*forca;holo.assemblySpeed=5;holo.become('ponto',{seconds:t.mundo-t.implode,burst:false});rig.dollyTarget=-2.4;rig.dollySpeed=5;this.root.dataset.fase='fim';});
      nascer(t.mundo);em(t.fim,()=>{this.limpar();acabou();});
    };
    this.root.dataset.on='sim';this.root.dataset.fase='';this.root.dataset.curta=curta?'sim':'';
    if(curta){
      som.tocar('curta').catch(()=>{});rig.worldTarget=mundo(.1);if(rig.worldGain>.9&&!holo.assembly)rig.worldGain=0;rig.dolly=1.1;if(holo.form!=='foto'){holo.become('ponto',{seconds:.05,burst:false});holo.morph=1;holo.assembly=0;}nome(CURTA);return;
    }
    // -- a conta
    const [c]=await Promise.all([this.rosto(pessoa),this.show.preparar().catch(()=>{})]);if(vez!==this.vez)return;const escala=.62,R=this.raio(escala);this.root.style.setProperty('--r',R.toFixed(1)+'px');
    this.q('.detectada b').innerHTML=letras('Conta detectada');this.q('.ficha strong').textContent=pessoa.nome||'';this.q('.ficha span').textContent=pessoa.cargo||'';this.q('.ficha q').textContent='Painel Dief conectado';
    rig.targetScale=rig.scale=escala;rig.worldTarget=mundo(.30);rig.dollyTarget=0;rig.dolly=.7;rig.dollySpeed=1.4;holo.form='';holo.become('foto',{seconds:.05,photo:this.luz(c),burst:false});holo.morph=1;holo.assembly=holo.assemblyTarget=0;
    await som.tocar('abertura');if(vez!==this.vez)return;
    const fase=(t,n)=>em(t,()=>{this.root.dataset.fase=n;});
    fase(T.detecta,'detecta');fase(T.chega,'chega');em(T.trava,()=>{this.root.dataset.fase='trava';this.palco.pulse(1.2);holo.assemblyTarget=.16;holo.assemblySpeed=3;});fase(T.conecta,'conecta');fase(T.treme,'treme');
    // -- quebra em moleculas
    em(T.quebra,()=>{this.show.quebrar(c,1.56*.98*escala*Math.min(1,innerWidth/innerHeight/1.15));this.root.dataset.fase='quebra';this.palco.pulse(3.2);rig.flash=.30;holo.assembly=.5;holo.assemblyTarget=.62;holo.assemblySpeed=1.2;rig.dollyTarget=.5;rig.dollySpeed=2;});
    em(T.quebra+.16,()=>holo.become('nucleo',{seconds:2.1,burst:false}));
    em(T.nasce,()=>{rig.targetScale=1;rig.worldTarget=mundo(.42);holo.assemblyTarget=1;holo.assemblySpeed=1.5;vida.olhe([0,-.05,1],{palpebra:1,pupila:.1});this.palco.pulse(1);});
    // -- ele olha em volta
    em(T.olho,()=>{this.root.dataset.fase='olho';vida.olhe([0,0,1],{palpebra:0,pupila:.9});this.palco.pulse(1.6);rig.worldTarget=mundo(.55);});
    em(T.esquerda,()=>vida.olhe([-1.25,.42,.72],{pupila:.35}));em(T.direita,()=>vida.olhe([1.3,.20,.72],{pupila:.30}));em(T.baixo,()=>vida.olhe([.35,-.75,.8],{pupila:.45}));
    em(T.frente,()=>{vida.olhe([0,.02,1],{pupila:.95});holo.espiaAlvo=1;rig.dollyTarget=-1.5;rig.dollySpeed=3.6;});
    for(const n of [0,.17])em(T.pisca+n,()=>{vida.blink=.15;});
    em(T.desfaz-.08,()=>{holo.espiaAlvo=0;rig.dollyTarget=.4;rig.dollySpeed=6;});
    nome(T);
  }
  // Quem volta numa sessao que ja estava aberta: a foto de perfil se parte em particulas e, delas,
  // o nucleo renasce. Curto, mas sempre termina no holograma normal, nunca preso na forma da foto.
  async renascer(pessoa={},acabou=()=>{}){
    const {rig,holo,world,state}=this.palco,e=this.entrada,em=(t,f)=>e.after(t,f),vez=this.vez=(this.vez||0)+1;
    const mundo=v=>this.palco.theme?.tone==='light'?Math.max(.86,v):v;
    this.queue=[];this.playing=true;state.phase='idle';state.resting=false;rig.reveal=1;
    if(this.palco.state.motion==='reduced'){holo.become('nucleo',{seconds:.6});holo.assembly=holo.assemblyTarget=1;rig.targetX=rig.targetY=0;rig.targetScale=1;rig.worldTarget=mundo(1);this.playing=false;acabou();return;}
    const escala=.72,c=await this.rosto(pessoa);if(vez!==this.vez)return;
    rig.targetX=rig.targetY=0;rig.targetScale=rig.scale=escala;rig.worldTarget=mundo(.5);rig.dollyTarget=0;rig.dolly=.4;rig.dollySpeed=1.6;
    // A foto aparece por um instante, depois se dissolve em particulas e o nucleo se monta delas.
    holo.form='';holo.become('foto',{seconds:.05,photo:this.luz(c),burst:false});holo.morph=1;holo.assembly=holo.assemblyTarget=0;som.tocar('curta').catch(()=>{});
    em(.55,()=>{holo.become('nucleo',{seconds:1.35,burst:true});holo.assembly=0;holo.assemblyTarget=.7;holo.assemblySpeed=1.5;this.palco.pulse(1.8);rig.flash=.14;});
    em(1.25,()=>{rig.targetScale=1;rig.worldTarget=mundo(1);holo.assemblyTarget=1;holo.assemblySpeed=1.6;rig.dollyTarget=0;});
    em(2.0,()=>{this.playing=false;acabou();});
  }
  // A sessao terminou: o nucleo se recolhe num ponto e volta pequeno, de espera, enquanto o login sobe.
  despedir(){
    const {rig,holo,state}=this.palco;this.queue=[];this.playing=false;state.phase='idle';state.resting=false;
    const mundo=v=>this.palco.theme?.tone==='light'?Math.max(.86,v):v;
    if(this.palco.state.motion==='reduced'){holo.become('nucleo',{seconds:.4});rig.targetScale=.86;rig.worldTarget=mundo(.3);return;}
    holo.become('ponto',{seconds:.9,burst:false});holo.assemblyTarget=0;holo.assemblySpeed=3;this.palco.pulse(2.2);rig.flash=.18;rig.targetScale=.5;rig.dollyTarget=.6;rig.dollySpeed=2.2;rig.worldTarget=mundo(.12);
    this.entrada.after(1.05,()=>{holo.become('nucleo',{seconds:1.1});holo.assembly=.1;holo.assemblyTarget=.5;holo.assemblySpeed=1.6;rig.dollyTarget=0;rig.targetScale=.86;rig.worldTarget=mundo(.3);this.palco.pulse(1.2);});
  }
  limpar(){this.vez=(this.vez||0)+1;this.show.limpar();delete this.root.dataset.on;this.root.dataset.fase='';const {holo}=this.palco;if(holo){holo.root.visible=true;holo.life.cena=null;holo.espiaAlvo=0;}}
  pular(){som.parar(.9);this.limpar();}
}

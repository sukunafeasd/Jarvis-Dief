// Graficos, fluxogramas e desenhos em SVG, com as letras e a luz do tema.
const ns='http://www.w3.org/2000/svg',svg=(tag,a={},...f)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(a))n.setAttribute(k,v);n.append(...f);return n;},txt=(x,y,t,a={})=>svg('text',{x,y,...a},document.createTextNode(t));
const curto=v=>{const a=Math.abs(v),f=(n,s)=>String(Math.round(n*10)/10).replace('.',',')+s;return a>=1e9?f(v/1e9,' bi'):a>=1e6?f(v/1e6,' mi'):a>=1e4?f(v/1e3,' mil'):String(Math.round(v*100)/100).replace('.',',');};
const cortar=(t,n)=>t.length>n?t.slice(0,n-1)+'…':t;
export function desenhar({forma,pontos}){return forma==='pizza'&&pontos.length>1&&pontos.every(p=>p[1]>=0)?rosca(pontos):forma==='linhas'&&pontos.length>1?linha(pontos):pontos.length>8||pontos.some(p=>p[0].length>11)?deitadas(pontos):colunas(pontos);}
const quadro=(w,h,classe)=>{const s=svg('svg',{viewBox:`0 0 ${w} ${h}`,class:'g '+classe});s.style.setProperty('--w',w/16+'em');return s;};
function colunas(p){
  const n=p.length,passo=Math.max(58,Math.min(96,420/n)),w=Math.max(260,passo*n+24),h=250,s=quadro(w,h,'g-colunas'),max=Math.max(0,...p.map(x=>x[1])),min=Math.min(0,...p.map(x=>x[1])),y=v=>34+(max-v)/((max-min)||1)*(h-74),zero=y(0),x0=(w-passo*n)/2;
  p.forEach(([nome,v,dito],i)=>{const cx=x0+passo*(i+.5),larg=24,a=Math.min(y(v),zero),alt=Math.max(2,Math.abs(y(v)-zero)),r=Math.min(4,alt);s.append(svg('path',{class:'marca',d:v>=0?`M${cx-larg/2} ${zero}V${a+r}q0 ${-r} ${r} ${-r}h${larg-2*r}q${r} 0 ${r} ${r}V${zero}z`:`M${cx-larg/2} ${zero}V${a+alt-r}q0 ${r} ${r} ${r}h${larg-2*r}q${r} 0 ${r} ${-r}V${zero}z`,style:`--i:${i};transform-origin:${cx}px ${zero}px`}),txt(cx,v>=0?a-10:a+alt+20,cortar(/[^\d.,\s-]/.test(dito)?dito:curto(v),11),{class:'valor','text-anchor':'middle'}),txt(cx,h-12,cortar(nome,Math.floor(passo/8.2)),{class:'nome','text-anchor':'middle'}));});
  s.append(svg('line',{class:'eixo',x1:8,x2:w-8,y1:zero,y2:zero}));return s;
}
function deitadas(p){
  const passo=Math.max(24,Math.min(36,420/p.length)),rot=Math.min(190,Math.max(...p.map(x=>Math.min(24,x[0].length)))*8.2+14),w=520,h=passo*p.length+10,s=quadro(w,h,'g-deitadas'),max=Math.max(1e-9,...p.map(x=>Math.abs(x[1]))),cabe=w-rot-86,grossa=Math.min(20,passo*.58);
  p.forEach(([nome,v,dito],i)=>{const cy=5+passo*(i+.5),l=Math.max(2,Math.abs(v)/max*cabe),r=Math.min(4,l);s.append(txt(rot-10,cy,cortar(nome,24),{class:'nome','text-anchor':'end','dominant-baseline':'central'}),svg('path',{class:'marca deitada',d:`M${rot} ${cy-grossa/2}h${l-r}q${r} 0 ${r} ${r}v${grossa-2*r}q0 ${r} ${-r} ${r}h${r-l}z`,style:`--i:${i};transform-origin:${rot}px ${cy}px`}),txt(rot+l+9,cy,cortar(/[^\d.,\s-]/.test(dito)?dito:curto(v),12),{class:'valor','dominant-baseline':'central'}));});
  s.append(svg('line',{class:'eixo',x1:rot,x2:rot,y1:2,y2:h-2}));return s;
}
function linha(p){
  const w=560,h=260,e=54,d=66,t=26,b=40,s=quadro(w,h,'g-linha'),vs=p.map(x=>x[1]);let max=Math.max(...vs),min=Math.min(...vs);const passo=degrau((max-min)||Math.abs(max)||1);min=Math.floor(Math.min(min,max>0&&min>0&&min<max*.4?0:min)/passo)*passo;max=Math.ceil(max/passo)*passo;if(max===min)max+=passo;
  const x=i=>e+(w-e-d)*i/(p.length-1),y=v=>t+(max-v)/(max-min)*(h-t-b);for(let v=min;v<=max+passo*.01;v+=passo)s.append(svg('line',{class:'grade',x1:e,x2:w-d,y1:y(v),y2:y(v)}),txt(e-9,y(v),curto(Math.round(v/passo)*passo),{class:'nome','text-anchor':'end','dominant-baseline':'central'}));
  const cada=Math.ceil(p.length*52/(w-e-d));p.forEach((q,i)=>{if(i%cada===0&&(i===0||i===p.length-1||p.length-1-i>=cada*.7)||i===p.length-1)s.append(txt(x(i),h-12,cortar(q[0],9),{class:'nome','text-anchor':'middle'}));});
  const d2=p.map((q,i)=>`${i?'L':'M'}${x(i).toFixed(1)} ${y(q[1]).toFixed(1)}`).join('');s.append(svg('path',{class:'area',d:d2+`L${x(p.length-1)} ${y(min)}L${x(0)} ${y(min)}Z`}),svg('path',{class:'traco',d:d2,pathLength:100}));
  const fim=p.length-1,topo=vs.indexOf(Math.max(...vs));for(const i of new Set([topo,fim])){s.append(svg('circle',{class:'ponta',cx:x(i),cy:y(vs[i]),r:5}));s.append(txt(i===fim?x(i)+11:x(i),i===fim?y(vs[i]):y(vs[i])-13,cortar(/[^\d.,\s-]/.test(p[i][2])?p[i][2]:curto(vs[i]),9),{class:'valor',...(i===fim?{'dominant-baseline':'central'}:{'text-anchor':'middle'})}));}return s;
}
const degrau=v=>{const b=10**Math.floor(Math.log10(v/4)),r=v/4/b;return b*(r<1.5?1:r<3.5?2:r<7.5?5:10);};
// Rosca: ate cinco partes na ordem fixa de cores; o resto vira "Outros". Os nomes ficam ao lado.
function rosca(p){
  let q=[...p].sort((a,b)=>b[1]-a[1]);if(q.length>6)q=[...q.slice(0,5),['Outros',q.slice(5).reduce((a,x)=>a+x[1],0),'']];const total=q.reduce((a,x)=>a+x[1],0)||1,w=430,h=Math.max(190,q.length*30+14),s=quadro(w,h,'g-rosca'),cy=h/2,cx=94,R=82,r=52;let a=-Math.PI/2;
  q.forEach(([nome,v],i)=>{const f=v/total,b=a+f*Math.PI*2,g=q.length>1?1.2/R:0,ponto=(ang,rr)=>`${(cx+Math.cos(ang)*rr).toFixed(2)} ${(cy+Math.sin(ang)*rr).toFixed(2)}`,g2=1.2/r,grande=b-a>Math.PI?1:0;if(b-a>g*2.5)s.append(svg('path',{class:'fatia s'+(nome==='Outros'&&i===5?0:i+1),style:`--i:${i}`,d:`M${ponto(a+g,R)}A${R} ${R} 0 ${grande} 1 ${ponto(b-g,R)}L${ponto(b-g2,r)}A${r} ${r} 0 ${grande} 0 ${ponto(a+g2,r)}Z`}));a=b;
    const y=cy+(i-(q.length-1)/2)*30;s.append(svg('circle',{class:'fatia s'+(nome==='Outros'&&i===5?0:i+1),cx:206,cy:y,r:6,style:`--i:${i}`}),txt(222,y,cortar(nome,17),{class:'nome claro','dominant-baseline':'central'}),txt(w-4,y,Math.round(f*1000)/10+'%',{class:'valor','text-anchor':'end','dominant-baseline':'central'}));});
  s.querySelectorAll('.valor').forEach(n=>{n.textContent=n.textContent.replace('.',',');});return s;
}
export function fluxo({caixas,ligacoes}){
  const niveis=[];for(const c of caixas)(niveis[c.nivel]||=[]).push(c);const cols=niveis.filter(Boolean),quebra=t=>{const out=[''];for(const p of t.split(' ')){if((out.at(-1)+' '+p).trim().length>17&&out.at(-1))out.push(p);else out[out.length-1]=(out.at(-1)+' '+p).trim();}return out.slice(0,3);};
  const deitado=cols.length<=3,cw=158,ch=58,gx=deitado?70:26,gy=deitado?22:46,maior=Math.max(...cols.map(c=>c.length)),w=deitado?cols.length*(cw+gx)-gx:maior*(cw+gx)-gx,h=deitado?maior*(ch+gy)-gy:cols.length*(ch+gy)-gy,s=quadro(w+16,h+16,'g-fluxo'),lugar=new Map(),id='p'+Math.random().toString(36).slice(2,7);
  s.append(svg('defs',{},svg('marker',{id,viewBox:'0 0 10 10',refX:8.5,refY:5,markerWidth:7,markerHeight:7,orient:'auto-start-reverse'},svg('path',{d:'M0 0L10 5L0 10z',class:'ponta-seta'}))));
  cols.forEach((c,n)=>{const vao=(deitado?h-c.length*ch-(c.length-1)*gy:w-c.length*cw-(c.length-1)*gx)/2;c.forEach((x,i)=>lugar.set(x.nome,deitado?[8+n*(cw+gx),8+vao+i*(ch+gy)]:[8+vao+i*(cw+gx),8+n*(ch+gy)]));});
  const fios=svg('g'),nomes=svg('g');for(const [a,b,rot] of ligacoes){const [ax,ay]=lugar.get(a),[bx,by]=lugar.get(b),volta=deitado?bx<=ax:by<=ay;let d,mx,my;
    if(volta){const f=deitado?Math.max(ay,by)+ch+16:Math.max(ax,bx)+cw+14;d=deitado?`M${ax+cw/2} ${ay+ch}V${f}H${bx+cw/2}V${by+ch+3}`:`M${ax+cw} ${ay+ch/2}H${f}V${by+ch/2}H${bx+cw+3}`;mx=deitado?(ax+bx+cw)/2:f;my=deitado?f:(ay+by+ch)/2;}
    else if(deitado){const x1=ax+cw,y1=ay+ch/2,x2=bx-3,y2=by+ch/2,m=(x1+x2)/2;d=`M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`;mx=m;my=(y1+y2)/2;}else{const x1=ax+cw/2,y1=ay+ch,x2=bx+cw/2,y2=by-3,m=(y1+y2)/2;d=`M${x1} ${y1}C${x1} ${m} ${x2} ${m} ${x2} ${y2}`;mx=(x1+x2)/2;my=m;}
    fios.append(svg('path',{class:'fio',d,'marker-end':`url(#${id})`}),svg('path',{class:'fio corre',d,pathLength:100}));if(rot)nomes.append(txt(mx,my-7,rot,{class:'nome','text-anchor':'middle'}));}
  s.append(fios);caixas.forEach((c,i)=>{const [x,y]=lugar.get(c.nome),l=quebra(c.nome),g=svg('g',{class:'caixa',style:`--i:${i}`},svg('rect',{x,y,width:cw,height:ch,rx:10}));l.forEach((t,k)=>g.append(txt(x+cw/2,y+ch/2+(k-(l.length-1)/2)*17,t,{'text-anchor':'middle','dominant-baseline':'central'})));s.append(g);});s.append(nomes);return s;
}
export function desenho(pecas){
  const s=svg('svg',{viewBox:'-3 -3 106 106',class:'g g-desenho'});s.style.setProperty('--w','19em');const id='s'+Math.random().toString(36).slice(2,7);
  pecas.forEach((p,i)=>{const n=p.n,a={style:`--i:${i}`+(p.cor?`;--k:${p.cor}`:''),class:'peca'+(p.cheio?' cheio':''),pathLength:100};let e;
    if(p.tipo==='circulo')e=svg('circle',{...a,cx:n[0],cy:n[1],r:Math.max(.3,n[2])});else if(p.tipo==='ponto')e=svg('circle',{...a,class:'peca cheio',cx:n[0],cy:n[1],r:1.4});else if(p.tipo==='elipse')e=svg('ellipse',{...a,cx:n[0],cy:n[1],rx:Math.max(.3,n[2]),ry:Math.max(.3,n[3])});else if(p.tipo==='retangulo')e=svg('rect',{...a,x:n[0],y:n[1],width:Math.max(.3,n[2]),height:Math.max(.3,n[3]),rx:1});
    else if(p.tipo==='linha')e=svg('path',{...a,d:`M${n[0]} ${n[1]}L${n[2]} ${n[3]}`});else if(p.tipo==='seta'){const g=Math.atan2(n[3]-n[1],n[2]-n[0]),c=(k)=>`${n[2]-Math.cos(g+k)*6} ${n[3]-Math.sin(g+k)*6}`;e=svg('path',{...a,d:`M${n[0]} ${n[1]}L${n[2]} ${n[3]}M${c(.5)}L${n[2]} ${n[3]}L${c(-.5)}`});}
    else if(p.tipo==='poligono')e=svg('path',{...a,d:pares(n).map((q,k)=>`${k?'L':'M'}${q}`).join('')+'Z'});else if(p.tipo==='curva')e=svg('path',{...a,d:macia(pares(n))});
    else if(p.tipo==='arco'){const [x,y,r,g1,g2]=n,q=g=>`${x+Math.cos(g*Math.PI/180)*r} ${y+Math.sin(g*Math.PI/180)*r}`;e=svg('path',{...a,d:`M${q(g1)}A${r} ${r} 0 ${Math.abs(g2-g1)>180?1:0} ${g2>g1?1:0} ${q(g2)}`});}
    else e=txt(n[0],n[1],p.texto||'',{style:a.style,class:'peca escrito','text-anchor':'middle','dominant-baseline':'central'});s.append(e);});return s;
}
const pares=n=>Array.from({length:n.length>>1},(_,i)=>[n[i*2],n[i*2+1]]);
const macia=q=>{let d=`M${q[0]}`;for(let i=0;i<q.length-1;i++){const a=q[i-1]||q[i],b=q[i],c=q[i+1],e=q[i+2]||c;d+=`C${b[0]+(c[0]-a[0])/6} ${b[1]+(c[1]-a[1])/6} ${c[0]-(e[0]-b[0])/6} ${c[1]-(e[1]-b[1])/6} ${c}`;}return d;};

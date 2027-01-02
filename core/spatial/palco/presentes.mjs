// O que esta mesmo na tela, perguntado a propria cena, e a vassoura para o que ninguem mais quer.
// Quem decide e core/zelador.py: aqui so se conta e se tira.
const texto=n=>(n?.textContent||'').replace(/\s+/g,' ').trim().slice(0,90);

export const presentes=palco=>()=>{
  const out=[],por=(onde,id,titulo,extra={})=>out.push({onde,id,titulo,idade:0,vida:0,saindo:false,...extra});
  for(const [id,i] of palco.icons?.items||[])por('icone',id,texto(i.label?.children?.[0]),{idade:+(i.age||0).toFixed(1),vida:i.life||0,saindo:Boolean(i.leaving),estado:i.state||''});
  for(const [id,i] of palco.quadro?.itens||[])por('quadro',id,i.item?.titulo||texto(i.node),{idade:+(((performance.now()-(i.nasceu??=performance.now()))/1000).toFixed(1)),saindo:Boolean(i.saindo),tipo:i.item?.tipo||''});
  // No solto: um pedaco de pagina que perdeu o dono.
  for(const n of document.querySelectorAll('.quadro>.q'))if(palco.quadro&&![...palco.quadro.itens.values()].some(i=>i.node===n))por('solto',n.dataset.id||'',texto(n),{idade:9});
  if(palco.app?.cartao)por('cartao','cartao',texto(document.querySelector('.placas .placa strong')));
  if(palco.shelf?.items?.size)for(const i of palco.shelf.items.values())if(!i.leaving)por('prateleira',i.id,texto(i.node));
  const l=document.querySelector('.legenda');if(l?.dataset.on==='sim')por('legenda','legenda',texto(l),{vida:1});
  return JSON.stringify(out);
};
export const varrer=palco=>(lista=null)=>{
  const quero=(onde,id)=>!lista||lista.some(x=>x.onde===onde&&(x.id===id||x.id==='*'));
  for(const id of [...(palco.icons?.items.keys()||[])])if(quero('icone',id)){palco.icons.hide(id);setTimeout(()=>{if(palco.icons.items.get(id)?.leaving)palco.icons.sumir?.(id);},1500);}
  for(const id of [...(palco.quadro?.itens.keys()||[])])if(quero('quadro',id)){palco.quadro.sair(id);setTimeout(()=>{if(palco.quadro.itens.get(id)?.saindo)palco.quadro.limpar(id);},900);}
  for(const n of document.querySelectorAll('.quadro>.q'))if(palco.quadro&&![...palco.quadro.itens.values()].some(i=>i.node===n))n.remove();
  if(quero('cartao','cartao'))palco.card?.(null);
  if(!lista||lista.some(x=>x.onde==='prateleira'))palco.guardados?.();
  if(quero('legenda','legenda'))palco.caption?.('');
};

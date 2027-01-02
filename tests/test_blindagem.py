"""Nenhuma conta invalida chega a tela: era a listra verde e preta em volta do holograma.

A placa daqui aceita potencia de numero negativo; a da pessoa devolve um pixel preto. O teste
marca cada ponto em que isso aconteceria, com a suavizacao ligada como nas placas boas.
"""
import functools
import http.server
import json
import sys
import threading
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
MARCA='''(()=>{const o=WebGL2RenderingContext.prototype.shaderSource;WebGL2RenderingContext.prototype.shaderSource=function(sh,src){
 if(/gl_FragColor/.test(src)&&/pow\\(/.test(src)&&this.getShaderParameter(sh,this.SHADER_TYPE)===this.FRAGMENT_SHADER&&!/uWorld,uHolo/.test(src)){
  const fns='\\nfloat ruim_=0.;float pwT(float x,float y){if(x<0.&&fract(y)!=0.)ruim_=1.;return pow(abs(x),y);}vec2 pwT(vec2 x,vec2 y){return vec2(pwT(x.x,y.x),pwT(x.y,y.y));}vec3 pwT(vec3 x,vec3 y){return vec3(pwT(x.x,y.x),pwT(x.y,y.y),pwT(x.z,y.z));}\\n';
  const i=src.indexOf('precision highp int;');if(i>0){src=src.slice(0,i+20)+fns+src.slice(i+20).replace(/\\bpow\\(/g,'pwT(').replace(/void main\\(\\)\\s*\\{/,'void mainT(){')+'\\nvoid main(){mainT();if(ruim_>0.)gl_FragColor=vec4(900.,0.,900.,1.);}';window.trocados=(window.trocados||0)+1;}}
 return o.call(this,sh,src);};})()'''
CONTA='''()=>{const r=palco.light.renderer,gl=r.getContext(),out={trocados:window.trocados,samples:palco.light.holo.samples};for(const k of ['holo','world']){const t=palco.light[k],B=new Float32Array(t.width*t.height*4);r.setRenderTarget(t);
 gl.bindFramebuffer(gl.FRAMEBUFFER,r.properties.get(t).__webglFramebuffer);gl.readPixels(0,0,t.width,t.height,gl.RGBA,gl.FLOAT,B);r.setRenderTarget(null);let ruins=0,aceso=0;for(let i=0;i<B.length;i++){const v=B[i];if(i%4===3)continue;if(v!==v||!isFinite(v)||v>150)ruins++;if(v>.2)aceso++;}out[k]={ruins,aceso};}return out;}'''


class Silencioso(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript'}
    def log_message(self,*_):pass


class Blindagem(unittest.TestCase):
    def test_every_piece_stays_clean_with_smoothing_on(self):
        from playwright.sync_api import sync_playwright
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Silencioso,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start();self.addCleanup(server.shutdown)
        with sync_playwright() as play:
            browser=play.chromium.launch(args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);page=browser.new_page(viewport={'width':640,'height':360});errors=[];page.on('pageerror',lambda error:errors.append(str(error)));page.add_init_script(MARCA)
            page.goto(f'http://127.0.0.1:{server.server_port}/core/spatial/palco.html?manual=1&q=3&tema=prime');page.wait_for_function('document.body.dataset.ready||document.body.dataset.error',timeout=60000)
            cenas={'holograma':'1','fixados':"palco.fixos.set([{id:'a',forma:'clima',caixa:[.02,.6,.2,.3],titulo:'Recife',dados:{}},{id:'b',forma:'lua',caixa:[.75,.6,.2,.3]}])",'abertura':"palco.entry.awaken({name:'D',pessoa:{nome:'D'}});await new Promise(r=>setTimeout(r,700));for(let i=0;i<60;i++)quadro(.05)",'palavra':"for(let i=0;i<132;i++)quadro(.05)",'nascer':"for(let i=0;i<70;i++)quadro(.05)",'sobrecarga':"enterForgeTransition()",'explosao':'quadro(.9)','obra':"palco.forja.estado({state:'running',project:'x',activities:[{title:'a',status:'running'}]});palco.forja.p=.6;palco.forja.lag=.58",'volta':"exitForgeTransition({reduced:true})",'escudo':"palco.holo.become('escudo',{seconds:.2})"}
            for name,code in cenas.items():
                with self.subTest(cena=name):
                    page.evaluate(f'async()=>{{{code};await new Promise(r=>setTimeout(r,250));}}')
                    for _ in range(5):page.evaluate('()=>quadro(.2)')
                    found=page.evaluate(CONTA);self.assertEqual(found['samples'],4);self.assertGreater(found['trocados'],10);self.assertGreater(found['holo']['aceso'],200)
                    self.assertEqual((found['holo']['ruins'],found['world']['ruins']),(0,0),json.dumps(found))
            self.assertEqual(errors,[]);browser.close()


if __name__=='__main__':unittest.main()

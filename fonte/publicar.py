"""Gera os binders e copia-os para a raiz do repositório com o aviso de nova versão.
Uso: python3 fonte/publicar.py ; depois git add, commit e push para main."""
import os,time,sys,shutil
build=str(int(time.time()))
snip='''<script>
/* Aviso de nova versão */
(function(){
  var BUILD_ID="__B__";
  if(location.protocol==="file:")return;
  var visto=false;
  function ver(){
    if(visto)return;
    fetch(location.pathname+"?v="+Date.now(),{cache:"no-store"}).then(function(r){return r.text()}).then(function(t){
      var m=t.match(/BUILD_ID="(\\d+)"/);
      if(m&&m[1]!==BUILD_ID){
        visto=true;
        var d=document.createElement("div");
        d.setAttribute("role","status");
        d.style.cssText="position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:9999;background:#f2c14e;color:#111;padding:10px 14px;border-radius:12px;font:600 14px system-ui,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.5);display:flex;gap:12px;align-items:center";
        var s=document.createElement("span");s.textContent="Nova versão disponível";
        var b=document.createElement("button");b.type="button";b.textContent="Atualizar";
        b.style.cssText="font:inherit;padding:6px 12px;border-radius:8px;border:0;background:#111;color:#fff;cursor:pointer";
        b.onclick=function(){location.replace(location.pathname+"?v="+m[1]+location.hash)};
        d.appendChild(s);d.appendChild(b);document.body.appendChild(d);
      }
    }).catch(function(){});
  }
  setTimeout(ver,1500);
  document.addEventListener("visibilitychange",function(){if(!document.hidden)ver()});
})();
</script>
</body>'''.replace("__B__",build)
import subprocess, pathlib
AQUI=pathlib.Path(__file__).resolve().parent
RAIZ=AQUI.parent
BINDERS=(("pokedex/make_binder.py","pokedex/binder_pokedex.html","pokedex.html"),
         ("pokedex30/make_binder_30.py","pokedex30/binder_30_aniversario.html","30-aniversario.html"),
         ("toploaders/make_binder_toploaders.py","toploaders/binder_toploaders.html","toploaders.html"),
         ("bulk2/make_binder_bulk2.py","bulk2/binder_bulk2.html","bulk-2.html"))
for gerador,src,dst in BINDERS:
    # Sem o catálogo, o Bulk 2.0 fica de fora e os outros binders publicam-se na mesma.
    if dst=="bulk-2.html" and not (os.environ.get("BULK2_DADOS") or all((AQUI/"bulk2"/(n+"_bulk2.json")).is_file() for n in ("cards","tenho","paginas"))):
        print("aviso: bulk-2.html não gerado, faltam dados em fonte/bulk2")
        continue
    subprocess.run([sys.executable,str(AQUI/gerador)],check=True,stdout=subprocess.DEVNULL)
    s=open(AQUI/src,encoding="utf-8").read()
    assert s.count("</body>")==1, src
    open(RAIZ/dst,"w",encoding="utf-8").write(s.replace("</body>",snip))
print("build",build)

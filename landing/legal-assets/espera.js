// Lista de espera. Paso 1: el correo se guarda de una vez con join_waitlist().
// Paso 2: ventana con datos opcionales del perfil, que guarda complete_waitlist().
// Un enlace con data-interes="plus" deja marcado el plan que le interesó a la persona.
(function(){
  var RPC="https://zsnxudrexkvakkhsjicx.supabase.co/rest/v1/rpc/",KEY="sb_publishable_4Mf6w8HUX5wQpqJTfuYndg_dIT7MVU9",interes="gratis",dlg,token;
  var PAISES=[["CO","Colombia","57"],["MX","México","52"],["PE","Perú","51"],["CL","Chile","56"],["EC","Ecuador","593"],["AR","Argentina","54"],["PA","Panamá","507"],["CR","Costa Rica","506"],["GT","Guatemala","502"],["DO","República Dominicana","1"],["ES","España","34"],["VE","Venezuela","58"],["US","Estados Unidos","1"],["CA","Canadá","1"],["NI","Nicaragua","505"],["ZZ","Otro país",""]];
  function rpc(fn,datos){
    return fetch(RPC+fn,{method:"POST",headers:{"apikey":KEY,"Content-Type":"application/json"},body:JSON.stringify(datos)}).then(function(r){
      return r.text().then(function(t){var j=null;try{j=t?JSON.parse(t):null;}catch(e){}if(!r.ok)throw new Error(j&&j.message||"");return j;});});
  }
  function pais(){
    var s=document.getElementById("pais"),c=s&&s.value;
    if(!c)try{c=localStorage.getItem("af-pais");}catch(e){}
    if(!c)c=((navigator.language||"").split("-")[1]||"").toUpperCase();
    return PAISES.some(function(p){return p[0]===c;})?c:"CO";
  }
  function radios(nombre,ops){return '<div class="ops">'+ops.map(function(o){return '<label><input type="radio" name="'+nombre+'" value="'+o[0]+'"><span>'+o[1]+"</span></label>";}).join("")+"</div>";}
  function ventana(){
    if(dlg)return dlg;
    dlg=document.createElement("dialog");dlg.className="perfil";dlg.setAttribute("aria-labelledby","perfil-t");
    dlg.innerHTML='<form novalidate><button type="button" class="cerrar" aria-label="Cerrar">×</button>'+
      '<h2 id="perfil-t">¡Ya estás en la lista!</h2><p class="sub">Cuéntanos un poco de ti para que AlgoFalta te sirva más. Todo es opcional.</p>'+
      '<label class="campo">Nombre<input name="nombre" maxlength="80" autocomplete="given-name"></label>'+
      '<label class="campo">País<select name="pais">'+PAISES.map(function(p){return '<option value="'+p[0]+'">'+p[1]+"</option>";}).join("")+"</select></label>"+
      '<label class="campo">WhatsApp<span class="tel"><span class="ind"></span><input name="tel" type="tel" inputmode="tel" maxlength="20" autocomplete="tel-national"></span></label>'+
      '<label class="acepta" hidden><input type="checkbox" name="acepta"><span>Acepto que AlgoFalta me escriba por WhatsApp sobre el lanzamiento.</span></label>'+
      "<fieldset><legend>Tu edad</legend>"+radios("edad",[["18-24","18 a 24"],["25-34","25 a 34"],["35-44","35 a 44"],["45-59","45 a 59"],["60+","60 o más"]])+"</fieldset>"+
      "<fieldset><legend>¿Para quién haces mercado?</legend>"+radios("hogar",[["solo","Solo para mí"],["pareja","Mi pareja y yo"],["hijos","Familia con hijos"],["familiares","Padres u otros familiares"],["roommates","Roommates"],["negocio","Oficina o negocio"]])+"</fieldset>"+
      '<p class="msg" role="alert"></p><div class="acc"><button type="submit">Guardar</button><button type="button" class="luego">Ahora no</button></div>'+
      '<p class="nota">Usamos estos datos para avisarte y para conocer a nuestros usuarios. <a href="/privacidad" target="_blank" rel="noopener">Política de privacidad</a>.</p></form>';
    document.body.appendChild(dlg);
    var f=dlg.querySelector("form"),e=f.elements,msg=f.querySelector(".msg"),ac=f.querySelector(".acepta"),btn=f.querySelector("[type=submit]");
    function ind(){var p=PAISES.filter(function(x){return x[0]===e.pais.value;})[0];f.querySelector(".ind").textContent=p[2]?"+"+p[2]:"";e.tel.placeholder=p[2]?"":"+ código y número";}
    e.pais.value=pais();ind();
    e.pais.addEventListener("change",ind);
    e.tel.addEventListener("input",function(){ac.hidden=!e.tel.value.trim();});
    f.querySelector(".cerrar").onclick=f.querySelector(".luego").onclick=function(){dlg.close();};
    f.addEventListener("submit",function(ev){
      ev.preventDefault();msg.textContent="";
      var t=e.tel.value.trim(),n=t.replace(/\D/g,""),cod=f.querySelector(".ind").textContent;
      var tel=!t?null:(t[0]==="+"||!cod?"+"+n:cod+n);
      if(tel&&!/^\+\d{7,15}$/.test(tel)){msg.textContent="Revisa el número de WhatsApp.";e.tel.focus();return;}
      if(tel&&!e.acepta.checked){msg.textContent="Para dejar tu WhatsApp, marca la casilla de autorización.";e.acepta.focus();return;}
      btn.disabled=true;
      rpc("complete_waitlist",{p_token:token,p_name:e.nombre.value,p_whatsapp:tel,p_whatsapp_ok:!!tel,p_country:e.pais.value,p_age:e.edad.value||null,p_household:e.hogar.value||null})
      .then(function(){f.innerHTML='<h2 id="perfil-t">¡Gracias!</h2><p class="sub">Te escribiremos cuando AlgoFalta esté disponible.</p><div class="acc"><button type="button">Cerrar</button></div>';var b=f.querySelector("button");b.onclick=function(){dlg.close();};b.focus();})
      .catch(function(){btn.disabled=false;msg.textContent="No pudimos guardarlo. Tu correo sí quedó inscrito; intenta de nuevo.";});
    });
    return dlg;
  }
  document.querySelectorAll("[data-interes]").forEach(function(a){a.addEventListener("click",function(){interes=a.dataset.interes;});});
  document.querySelectorAll('a[href="#espera"]').forEach(function(a){a.addEventListener("click",function(){
    var i=document.querySelector("#espera input[type=email]");if(i)setTimeout(function(){i.focus({preventScroll:true});},400);});});
  document.querySelectorAll("form.espera").forEach(function(f){
    var msg=f.querySelector(".msg"),btn=f.querySelector("button");
    f.addEventListener("submit",function(ev){
      ev.preventDefault();
      if(f.elements.web.value)return;
      btn.disabled=true;msg.textContent="";
      rpc("join_waitlist",{p_email:f.elements.email.value,p_source:location.pathname,p_interest:interes})
      .then(function(t){f.classList.add("ok");msg.textContent="¡Listo! Te escribiremos cuando AlgoFalta esté disponible.";
        if(typeof t==="string"&&window.HTMLDialogElement){token=t;ventana().showModal();}})
      .catch(function(e){btn.disabled=false;msg.textContent=/correo_invalido/.test(e.message)?"Revisa el correo: parece que le falta algo.":"No pudimos guardarlo. Intenta de nuevo en un minuto.";});
    });
  });
})();

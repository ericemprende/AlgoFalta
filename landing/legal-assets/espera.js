// Lista de espera: envía los formularios .espera a join_waitlist() en Supabase.
// Un enlace con data-interes="plus" deja marcado el plan que le interesó a la persona.
(function(){
  var URL_RPC="https://zsnxudrexkvakkhsjicx.supabase.co/rest/v1/rpc/join_waitlist",KEY="sb_publishable_4Mf6w8HUX5wQpqJTfuYndg_dIT7MVU9",interes="gratis";
  document.querySelectorAll("[data-interes]").forEach(function(a){a.addEventListener("click",function(){interes=a.dataset.interes;});});
  document.querySelectorAll('a[href="#espera"]').forEach(function(a){a.addEventListener("click",function(){
    var i=document.querySelector("#espera input[type=email]");if(i)setTimeout(function(){i.focus({preventScroll:true});},400);});});
  document.querySelectorAll("form.espera").forEach(function(f){
    var msg=f.querySelector(".msg"),btn=f.querySelector("button");
    f.addEventListener("submit",function(ev){
      ev.preventDefault();
      if(f.elements.web.value)return;
      btn.disabled=true;msg.textContent="";
      fetch(URL_RPC,{method:"POST",headers:{"apikey":KEY,"Content-Type":"application/json"},
        body:JSON.stringify({p_email:f.elements.email.value,p_source:location.pathname,p_interest:interes})})
      .then(function(r){if(r.ok)return;return r.json().then(function(j){throw new Error(j.message||"");});})
      .then(function(){f.classList.add("ok");msg.textContent="¡Listo! Te escribiremos cuando AlgoFalta esté disponible.";})
      .catch(function(e){btn.disabled=false;msg.textContent=/correo_invalido/.test(e.message)?"Revisa el correo: parece que le falta algo.":"No pudimos guardarlo. Intenta de nuevo en un minuto.";});
    });
  });
})();

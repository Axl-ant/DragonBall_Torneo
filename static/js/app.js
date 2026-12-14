/* Validación y comodidad del lado del cliente (el servidor valida siempre de nuevo). */
document.addEventListener("DOMContentLoaded", function () {
  // 1) En el formulario de duelos, impedir elegir al mismo peleador en los dos selectores.
  var p1 = document.getElementById("id_peleador_1");
  var p2 = document.getElementById("id_peleador_2");
  if (p1 && p2) {
    var sincronizar = function () {
      [[p1, p2], [p2, p1]].forEach(function (par) {
        Array.prototype.forEach.call(par[1].options, function (op) {
          op.disabled = op.value !== "" && op.value === par[0].value;
        });
      });
      p2.setCustomValidity(p1.value && p1.value === p2.value ? "Elige dos peleadores distintos." : "");
    };
    p1.addEventListener("change", sincronizar);
    p2.addEventListener("change", sincronizar);
    sincronizar();
  }

  // 2) Fecha mínima: hoy (solo orienta; el servidor lo comprueba de verdad).
  var fecha = document.getElementById("id_fecha");
  var estado = document.getElementById("id_estado");
  if (fecha && estado && !fecha.value) {
    var hoy = new Date();
    fecha.min = hoy.getFullYear() + "-" + String(hoy.getMonth() + 1).padStart(2, "0") + "-" + String(hoy.getDate()).padStart(2, "0");
  }

  // 3) Los mensajes de éxito desaparecen solos tras unos segundos.
  document.querySelectorAll(".alerta-success, .alerta-info").forEach(function (el) {
    setTimeout(function () { el.style.display = "none"; }, 6000);
  });
});

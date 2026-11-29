"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const pad = (n) => String(n).padStart(2, "0");
  const hoje = new Date();
  let ano = hoje.getFullYear(), mes = hoje.getMonth(), editando = null, primeira = true;
  const form = () => $("form-apresentacao");

  function calendario() {
    if (primeira && apresentacoes.length) {
      const d = apresentacoes.map((a) => a.inicio).sort()[0];
      ano = +d.slice(0, 4); mes = +d.slice(5, 7) - 1; primeira = false;
    }
    const ini = new Date(ano, mes, 1), dias = new Date(ano, mes + 1, 0).getDate();
    let h = `<div class="cal-topo"><button type="button" class="sec" data-cal="-1" aria-label="Mês anterior">‹</button>
      <strong>${ini.toLocaleDateString("pt-BR", { month: "long", year: "numeric" })}</strong>
      <button type="button" class="sec" data-cal="0">Hoje</button><button type="button" class="sec" data-cal="1" aria-label="Próximo mês">›</button></div><div class="cal-grade">`;
    h += ["D", "S", "T", "Q", "Q", "S", "S"].map((d) => `<span class="cal-sem">${d}</span>`).join("");
    h += '<span></span>'.repeat(ini.getDay());
    for (let d = 1; d <= dias; d++) {
      const iso = `${ano}-${pad(mes + 1)}-${pad(d)}`;
      const shows = apresentacoes.filter((a) => a.inicio.startsWith(iso) && a.situacao !== "cancelada");
      const eh = hoje.getFullYear() === ano && hoje.getMonth() === mes && hoje.getDate() === d;
      h += `<div class="cal-dia${eh ? " hoje" : ""}" data-dia="${iso}" title="Clique para cadastrar neste dia"><b>${d}</b>`
        + shows.slice(0, 2).map((a) => `<i class="chip ${a.situacao}" data-ed="${a.id}" title="${esc(a.local)}">${a.inicio.slice(11, 16)} ${esc(a.local)}</i>`).join("")
        + (shows.length > 2 ? `<em>+${shows.length - 2} shows</em>` : "") + "</div>";
    }
    $("calendario").innerHTML = h + "</div>";
  }
  window.aposCarregar = calendario;

  function editar(id) {
    const a = apresentacoes.find((x) => x.id === id);
    if (!a) return;
    editando = id;
    const e = form().elements;
    e.local.value = a.local; e.inicio.value = a.inicio.slice(0, 16); e.fim.value = a.fim.slice(0, 16);
    e.cache.value = formatarMoedaBR(a.cache); e.situacao.value = a.situacao === "cancelada" ? "pendente" : a.situacao;
    $("b-cad").innerHTML = ico("check") + "Salvar alterações";
    $("b-canc-ed").hidden = false;
    form().scrollIntoView({ behavior: "smooth", block: "center" });
    e.local.focus();
    avisar(`Editando "${a.local}". Altere os campos e salve.`);
  }
  function sairEdicao() {
    editando = null; form().reset();
    $("b-cad").innerHTML = ico("plus") + "Cadastrar apresentação";
    $("b-canc-ed").hidden = true;
  }
  $("b-cad").insertAdjacentHTML("afterend", '<button type="button" class="sec" id="b-canc-ed" hidden>Cancelar edição</button>');
  $("b-canc-ed").addEventListener("click", sairEdicao);

  document.addEventListener("submit", async (ev) => {
    if (ev.target !== form() || editando === null) return;
    ev.preventDefault(); ev.stopPropagation();
    const e = form().elements;
    const cacheEditado = lerMoedaBR(e.cache.value);
    if (!Number.isFinite(cacheEditado) || cacheEditado < 0) {
      avisar("Informe um cachê válido. Ex.: 1.000,00.", "erro");
      e.cache.focus();
      return;
    }
    const r = await executar(api("PUT", `/apresentacoes/${editando}`,
      { local: e.local.value, inicio: e.inicio.value, fim: e.fim.value, cache: cacheEditado.toFixed(2), situacao: e.situacao.value }), "Apresentação atualizada.");
    if (r.ok) sairEdicao();
  }, true);

  document.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-ed],[data-ex],[data-cal],[data-dia]");
    if (!b) return;
    const d = b.dataset;
    if (d.ed) return editar(+d.ed);
    if (d.ex) {
      if (!b.classList.contains("armado")) {
        b.classList.add("armado"); b.innerHTML = "Confirmar?";
        return void setTimeout(() => { b.classList.remove("armado"); b.innerHTML = ico("trash"); }, 4000);
      }
      return void executar(api("DELETE", `/apresentacoes/${d.ex}`), "Apresentação excluída.");
    }
    if (d.cal !== undefined) {
      if (d.cal === "0") { ano = hoje.getFullYear(); mes = hoje.getMonth(); }
      else { mes += +d.cal; if (mes < 0) { mes = 11; ano--; } if (mes > 11) { mes = 0; ano++; } }
      return calendario();
    }
    const e = form().elements;
    e.inicio.value = d.dia + "T" + (e.inicio.value.slice(11) || "20:00");
    e.fim.value = d.dia + "T" + (e.fim.value.slice(11) || "22:00");
    e.local.focus();
    avisar(`Dia ${d.dia.split("-").reverse().join("/")} selecionado. Preencha o local e o cachê.`);
  });

  function login() {
    if ($("login")) return;
    document.body.insertAdjacentHTML("beforeend", `<div id="login" role="dialog" aria-modal="true" aria-labelledby="lg-t"><form id="form-login">
      <h2 id="lg-t">Faça seu login</h2><p class="sub">Acesso exclusivo para a banda <strong>6 do Samba</strong>.</p>
      <label>Usuário<input name="usuario" autocomplete="username" required></label>
      <label>Senha<input name="senha" type="password" autocomplete="current-password" required></label>
      <p id="lg-erro" role="alert"></p><button type="submit">Entrar</button>
      </form></div>`);
    $("form-login").elements.usuario.focus();
    $("form-login").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const f = ev.target.elements;
      const r = await api("POST", "/login", { usuario: f.usuario.value, senha: f.senha.value });
      if (!r.ok) { $("lg-erro").textContent = r.dados.erro || "Não foi possível entrar."; return; }
      $("login").remove(); botaoSair(r.dados.usuario);
      avisar(`Bem-vindo, ${r.dados.usuario}.`, "ok", 5000);
      carregar();
    });
  }
  window.pedirLogin = login;
  function botaoSair(nome) {
    if ($("b-sair")) return;
    document.querySelector(".marca").insertAdjacentHTML("beforeend", `<button type="button" class="sair" id="b-sair">Sair (${esc(nome)})</button>`);
    $("b-sair").addEventListener("click", async () => { await api("POST", "/logout"); location.reload(); });
  }
  fetch("/sessao").then((r) => r.json()).then((s) => {
    if (s.login_ativo && !s.autenticado) login();
    else if (s.login_ativo && s.usuario) botaoSair(s.usuario);
  });
  calendario();
})();

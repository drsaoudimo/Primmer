// Scientific states are explicit: an algebraic PASS never implies RH.
export function criterionPanel(c, state) {
  const { s, math, ico, btn, badge, err, loading, esc, busy } = c;
  const r = state.criterion;
  const d = state.defect;
  return `<section class="card padded rh-criterion-card">
    <div class="section-title">${ico("ShieldCheck")}<h2>${s.criterionTitle}</h2>${badge("CONDITIONAL", "amber")}</div>
    <p class="muted small research-intro">${s.criterionNote}</p>
    <div class="formula-block">${math(String.raw`F(\lambda)=\frac{\xi'(\frac12+\sqrt\lambda)}{2\sqrt\lambda\,\xi(\frac12+\sqrt\lambda)}`, true)}${math(String.raw`S(\lambda)=\sum_{\operatorname{Im}\rho>0}\frac{1}{(\operatorname{Im}\rho)^2+\lambda}`, true)}</div>
    <div class="formula-block">${math(String.raw`\Delta_{\delta,\gamma}(\lambda)=\frac{2\delta^2(\lambda-3\gamma^2-\delta^2)}{(\lambda+\gamma^2)[(\lambda-\delta^2+\gamma^2)^2+4\delta^2\gamma^2]}`, true)}</div>
    <div class="conditional-note"><p>${s.criterionTheorem}</p></div>
    ${btn(s.criterionRun, "criterion", "ShieldCheck", "primary", busy.has("rh-criterion"))}${err("rh-criterion")}${loading("rh-criterion")}
    ${
      r
        ? `<div class="criterion-checks" aria-live="polite">
      <p class="verified-check">${ico(r.identity_verified ? "CheckCircle2" : "X")}${s.identityPass}<code>${esc(r.identity_residual)}</code></p>
      <p class="verified-check">${ico(r.gram_positive_definite && r.uniform_sign_bound_verified ? "CheckCircle2" : "X")}${s.boundPass}</p>
      <div class="bound-equation mono" dir="ltr">3 × ${r.cutoff}² = ${r.three_cutoff_squared} &gt; tr(G) = ${r.trace_bound}<br>margin = ${r.bound_margin}</div>
      <p class="unproved-check">${ico("CircleHelp")}${s.lowZeroMissing}</p>
      <p class="unproved-check">${ico("CircleHelp")}${s.equalityMissing}</p>
      <p class="warning-label">${s.notRhProof}</p></div>`
        : ""
    }
    <hr class="panel-rule"><h3>${s.defectTitle}</h3><p class="muted small">${s.defectNote}</p>
    <form id="defect-form"><fieldset class="defect-fields" ${busy.has("rh-defect") ? "disabled" : ""}>
      ${[
        ["defectLambda", "λ", state.defectLambda],
        ["defectGamma", "γ", state.defectGamma],
        ["defectDelta", "δ", state.defectDelta],
      ]
        .map(
          ([key, label, value]) =>
            `<div><label for="${key}">${label}</label><input id="${key}" data-research-input="${key}" class="text-input mono" dir="ltr" inputmode="decimal" maxlength="24" value="${esc(value)}" required></div>`,
        )
        .join("")}
    </fieldset>${btn(s.defectRun, "defect", "Play", "secondary", busy.has("rh-defect"))}</form>${err("rh-defect")}
    ${
      d
        ? `<div class="defect-output" aria-live="polite">${badge(`${s.exactSign}: ${d.sign < 0 ? s.negative : d.sign > 0 ? s.positiveSign : s.zeroSign}`, d.sign < 0 ? "green" : "neutral")}
      <p class="mono defect-decimal" dir="ltr">Δ ≈ ${esc(d.difference_decimal)}</p>
      <details><summary>Δ · exact</summary><code dir="ltr">${esc(d.difference_exact)}</code></details>
      <p class="small muted">${s.notRhProof}</p></div>`
        : ""
    }
    </section>`;
}

export function liPanel(c, state) {
  const { s, math, ico, btn, err, loading, busy, esc } = c;
  const r = state.liStudy;
  return `<section class="card padded li-study-card"><div class="section-title">${ico("Microscope")}<h2>${s.liTitle}</h2></div>
    <p class="muted small research-intro">${s.liNote}</p>
    <div class="formula-block">${math(String.raw`\lambda_n^{\mathrm{Li}}=\left.\frac{1}{(n-1)!}\frac{d^n}{ds^n}\big[s^{n-1}\log\xi(s)\big]\right|_{s=1}`, true)}</div>
    ${btn(s.liRun, "li-study", "Play", "secondary", busy.has("rh-study"))}${err("rh-study")}${loading("rh-study")}
    ${r ? `<div class="li-coefficients" dir="ltr">${r.coefficients.map((v, i) => `<div><small>λ${i + 1}ᴸⁱ ≈</small><code>${esc(v)}</code><details><summary>Arb · [L, U]</summary><code>${esc(r.intervals[i].ball)}</code><p class="small mono">L = ${esc(r.intervals[i].lower.numerator)} / ${esc(r.intervals[i].lower.denominator)}</p><p class="small mono">U = ${esc(r.intervals[i].upper.numerator)} / ${esc(r.intervals[i].upper.denominator)}</p></details></div>`).join("")}</div><p class="muted small">${r.precision_bits} ${s.liAgreement}</p>` : ""}
    </section>`;
}

export function dynamicPanel(c, state) {
  const { s, math, ico, btn, err, loading, busy, esc } = c;
  const r = state.dynamicMap;
  return `<section class="card padded dynamic-map-card"><div class="section-title">${ico("Network")}<h2>${s.dynamicTitle}</h2></div>
    <p class="muted small research-intro">${s.dynamicNote}</p>
    <div class="formula-block">${math(String.raw`r_i(N)=\operatorname{center}(N\bmod\ell_i),\quad z=A_1^Tr,\quad w=Gz`, true)}</div>
    <form id="map-form"><label for="dynamic-n">${s.mapLabel}</label><div class="map-input-row"><input id="dynamic-n" data-research-input="dynamicN" class="text-input mono" dir="ltr" maxlength="310" value="${esc(state.dynamicN)}" ${busy.has("a1-map") ? "disabled" : ""} required>${btn(s.mapAction, "a1-map", "ArrowUpRight", "primary", busy.has("a1-map"))}</div></form>
    ${err("a1-map")}${loading("a1-map")}
    ${
      r
        ? `<div class="dynamic-output" aria-live="polite"><div class="map-vectors">${[
            ["residues", s.mapResidues],
            ["coordinates", s.mapCoordinates],
            ["gram_coordinates", s.mapGram],
          ]
            .map(
              ([key, label]) =>
                `<div><h3>${label}</h3><p class="mono vector-value" dir="ltr">[${r[key].map(esc).join(", ")}]</p></div>`,
            )
            .join("")}</div>
    <h3>${s.mapParams}</h3><div class="parameter-list" dir="ltr">${r.parameters.map((p) => `<div><span>#${p.attempt}</span><code>y = ${esc(p.start)}<br>c = ${esc(p.constant)}</code></div>`).join("")}</div><p class="warning-label">${s.noConclusion}</p></div>`
        : ""
    }
    </section>`;
}

export function ecmSearchPanel(c, state) {
  const { s, ico, btn, err, loading, busy, esc } = c;
  const r = state.ecmCompare;
  return `<section class="card padded ecm-search-card"><div class="section-title">${ico("Network")}<h2>${s.ecmSearchTitle}</h2></div>
    <p class="muted small">${s.ecmSearchNote}</p>
    <form id="ecm-search-form"><label for="ecm-search-n">N</label><div class="map-input-row"><input id="ecm-search-n" data-research-input="ecmN" class="text-input mono" dir="ltr" maxlength="310" value="${esc(state.ecmN)}" ${busy.has("ecm-compare") ? "disabled" : ""} required>${btn(s.ecmSearchRun, "ecm-compare", "Play", "primary", busy.has("ecm-compare"))}</div></form>
    ${err("ecm-compare")}${loading("ecm-compare")}
    ${r ? `<div class="ecm-search-output">${[r.guided, r.baseline].map((v) => `<h3>${esc(v.schedule)}</h3><p>${v.found ? s.ecmSplit : s.ecmUnresolved}</p>${v.found ? `<p class="mono vector-value" dir="ltr">${esc(v.n)} = ${esc(v.factor)} × ${esc(v.cofactor)} ✓</p>` : ""}<p class="small muted">${v.curves_attempted}/${v.curves_limit} ${s.ecmCurveLabel} · ${v.steps} units · ${v.gcd_calls} GCD · ${v.elapsed_ms} ms</p>`).join("")}<p class="warning-label">${s.noConclusion}</p></div>` : ""}</section>`;
}
